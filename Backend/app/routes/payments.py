import hashlib
import json
import os
import re
import secrets
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import OrderDetail, Payment, PaymentOrder, PaymentTransaction, Producto, Servicio
from ..validation import validate_email, validate_name, validate_phone
from .auth import current_user, optional_current_user


router = APIRouter(prefix="/payments", tags=["pagos"])
REFERENCE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{20,80}$")
TRANSACTION_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,100}$")
IDEMPOTENCY_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_-]{16,64}$")
FINAL_STATUSES = {"aprobada", "rechazada", "cancelada"}
PAYU_STATE_MAP = {
    "4": "aprobada",
    "6": "rechazada",
    "5": "cancelada",
    "7": "pendiente",
    "12": "cancelada",
}


class PaymentItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_type: Literal["product", "service"]
    item_id: int = Field(ge=1)
    quantity: int = Field(default=1, ge=1, le=50)

    @model_validator(mode="after")
    def services_are_single_items(self):
        if self.item_type == "service" and self.quantity != 1:
            raise ValueError("Cada servicio se puede agregar una sola vez por pedido.")
        return self


class PaymentCheckoutRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=3, max_length=150)
    phone: str = Field(min_length=7, max_length=30)
    address: str | None = Field(default=None, max_length=200)
    city: str | None = Field(default=None, max_length=80)
    department: str | None = Field(default=None, max_length=80)
    request_key: str = Field(min_length=16, max_length=64)
    items: list[PaymentItem] = Field(min_length=1, max_length=50)

    @field_validator("request_key")
    @classmethod
    def validate_request_key(cls, value: str) -> str:
        if not IDEMPOTENCY_KEY_PATTERN.fullmatch(value):
            raise ValueError("La clave del intento de pago no tiene un formato válido.")
        return value

    @field_validator("full_name")
    @classmethod
    def validate_customer_name(cls, value: str) -> str:
        return validate_name(value)

    @field_validator("email")
    @classmethod
    def validate_customer_email(cls, value: str) -> str:
        return validate_email(value)

    @field_validator("phone")
    @classmethod
    def validate_customer_phone(cls, value: str) -> str:
        return validate_phone(value)

    @field_validator("address", "city", "department")
    @classmethod
    def normalize_delivery_details(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if any(ord(character) < 32 for character in normalized):
            raise ValueError("Los datos de ubicación contienen caracteres no permitidos.")
        return normalized or None

    @model_validator(mode="after")
    def validate_payload(self):
        identifiers = [(item.item_type, item.item_id) for item in self.items]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("El pedido contiene elementos duplicados.")
        if self.address and (not self.city or not self.department):
            raise ValueError("La dirección de entrega requiere ciudad y departamento.")
        return self


@dataclass(frozen=True)
class PayUSettings:
    environment: str
    merchant_id: str
    account_id: str
    api_key: str
    frontend_base_url: str
    gateway_url: str
    api_login: str = ""


def simulator_enabled() -> bool:
    value = os.getenv("PAYMENT_SIMULATOR", "false").strip().casefold()
    environment = os.getenv("ENVIRONMENT", "development").strip().casefold()
    return value in {"1", "true", "yes"} and environment != "production"


def load_payu_settings(*, require: set[str]) -> PayUSettings:
    if simulator_enabled():
        frontend = os.getenv("FRONTEND_BASE_URL", "http://localhost:5173").strip().rstrip("/")
        return PayUSettings(
            environment="test",
            merchant_id="SIMULADOR",
            account_id="SIMULADOR",
            api_key="SIMULADOR",
            api_login="",
            frontend_base_url=frontend,
            gateway_url=f"{frontend}/pago/simular",
        )
    environment = os.getenv("PAYU_ENVIRONMENT", "test").strip().casefold()
    environment = {"sandbox": "test", "prod": "production", "production": "production"}.get(environment, environment)
    if environment not in {"test", "production"}:
        raise HTTPException(status_code=503, detail="El ambiente de PayU no está configurado correctamente.")

    frontend = os.getenv("FRONTEND_BASE_URL", "http://localhost:5173").strip().rstrip("/")
    if frontend and not frontend.startswith(("http://", "https://")):
        frontend = f"https://{frontend}"
    settings = PayUSettings(
        environment=environment,
        merchant_id=os.getenv("PAYU_MERCHANT_ID", "").strip(),
        account_id=os.getenv("PAYU_ACCOUNT_ID", "").strip(),
        api_key=os.getenv("PAYU_API_KEY", "").strip(),
        api_login=os.getenv("PAYU_API_LOGIN", "").strip(),
        frontend_base_url=frontend,
        gateway_url=(
            "https://sandbox.checkout.payulatam.com/ppp-web-gateway"
            if environment == "test"
            else "https://checkout.payulatam.com/ppp-web-gateway"
        ),
    )
    for name in require:
        if not getattr(settings, name):
            raise HTTPException(status_code=503, detail="La pasarela PayU no está configurada. Define las variables privadas del backend.")
    if not frontend.startswith(("https://", "http://localhost", "http://127.0.0.1")):
        raise HTTPException(status_code=503, detail="La URL del frontend para retornar del pago no es válida.")
    if environment == "production" and not frontend.startswith("https://"):
        raise HTTPException(status_code=503, detail="El frontend debe usar HTTPS para recibir retornos de pagos en producción.")
    return settings


def cents_to_payu_amount(amount_in_cents: int) -> str:
    return f"{amount_in_cents / 100:.2f}"


def payu_signature(api_key: str, merchant_id: str, reference: str, amount: str, currency: str, state: str) -> str:
    return hashlib.md5(
        f"{api_key}~{merchant_id}~{reference}~{amount}~{currency}~{state}".encode("utf-8")
    ).hexdigest()


def verify_payu_integrity(settings: PayUSettings, reference: str, amount: str, currency: str, state: str, signature: str) -> bool:
    if not all((reference, amount, currency, state, signature)):
        return False
    expected = payu_signature(settings.api_key, settings.merchant_id, reference, amount, currency, state)
    return secrets.compare_digest(expected, signature.lower())


def build_payu_checkout(
    settings: PayUSettings,
    reference: str,
    amount_in_cents: int,
    email: str,
    full_name: str,
    phone: str,
) -> dict[str, Any]:
    amount = cents_to_payu_amount(amount_in_cents)
    checkout_signature = hashlib.md5(
        f"{settings.api_key}~{settings.merchant_id}~{reference}~{amount}~COP".encode("utf-8")
    ).hexdigest()
    result_url = f"{settings.frontend_base_url}/pago/resultado?reference={reference}"
    confirmation_url = os.getenv("PAYU_CONFIRMATION_URL", "").strip()
    fields = {
        "merchantId": settings.merchant_id,
        "accountId": settings.account_id,
        "description": f"Compra CloudWare {reference}",
        "referenceCode": reference,
        "amount": amount,
        "tax": "0.00",
        "taxReturnBase": "0.00",
        "currency": "COP",
        "signature": checkout_signature,
        "test": "1" if settings.environment == "test" else "0",
        "buyerEmail": email,
        "buyerFullName": full_name,
        "telephone": re.sub(r"\D", "", phone)[-10:] or phone,
        "responseUrl": result_url,
        "extra1": reference,
    }
    if confirmation_url:
        fields["confirmationUrl"] = confirmation_url
    return {"checkout_url": settings.gateway_url, "checkout_fields": fields}


def price_to_cents(price: Decimal) -> int:
    cents = price * Decimal("100")
    if cents != cents.to_integral_value():
        raise HTTPException(status_code=409, detail="El precio del catálogo no puede representarse en centavos.")
    return int(cents)


def _priced_items(db: Session, items: list[PaymentItem]) -> tuple[list[dict[str, Any]], int]:
    order_items: list[dict[str, Any]] = []
    total = 0
    for item in items:
        if item.item_type == "product":
            catalog = db.query(Producto).filter(Producto.id_producto == item.item_id, Producto.estado == "activo").first()
            if catalog is None:
                raise HTTPException(status_code=404, detail="Uno de los productos del pedido ya no está disponible.")
            if catalog.existencias < item.quantity:
                raise HTTPException(status_code=409, detail=f"No hay existencias suficientes de {catalog.nombre}.")
            unit_price = Decimal(catalog.precio)
            currency = catalog.moneda
        else:
            catalog = db.query(Servicio).filter(Servicio.id_servicio == item.item_id, Servicio.estado == "activo").first()
            if catalog is None:
                raise HTTPException(status_code=404, detail="Uno de los servicios del pedido ya no está disponible.")
            if catalog.precio_base is None:
                raise HTTPException(status_code=409, detail=f"El precio de {catalog.nombre} requiere cotización.")
            unit_price = Decimal(catalog.precio_base)
            currency = catalog.moneda
        if currency != "COP":
            raise HTTPException(status_code=409, detail="PayU Colombia solo permite cobrar pedidos en COP.")
        unit_price_cents = price_to_cents(unit_price)
        line_total = unit_price_cents * item.quantity
        if line_total <= 0:
            raise HTTPException(status_code=409, detail=f"El precio de {catalog.nombre} debe ser mayor que cero.")
        total += line_total
        order_items.append({
            "item_type": item.item_type,
            "item_id": item.item_id,
            "code": catalog.codigo,
            "name": catalog.nombre,
            "quantity": item.quantity,
            "unit_price_in_cents": unit_price_cents,
        })
    return order_items, total


def serialize_checkout_order(order: PaymentOrder, settings: PayUSettings) -> dict[str, Any]:
    if simulator_enabled():
        return {
            "reference": order.reference,
            "amount_in_cents": order.amount_in_cents,
            "currency": order.currency,
            "status": order.status,
            "checkout_url": f"{settings.frontend_base_url}/pago/simular?reference={quote(order.reference, safe='')}",
        }
    checkout = build_payu_checkout(
        settings, order.reference, order.amount_in_cents,
        order.customer_email, order.customer_name, order.customer_phone,
    )
    return {
        "reference": order.reference,
        "amount_in_cents": order.amount_in_cents,
        "currency": order.currency,
        "status": order.status,
        **checkout,
    }


def create_payment_checkout(payload: PaymentCheckoutRequest, db: Session, customer_user_id: int | None = None) -> dict[str, Any]:
    settings = load_payu_settings(require={"merchant_id", "account_id", "api_key"})
    fingerprint_payload = {
        "id_usuario": customer_user_id,
        "full_name": payload.full_name,
        "email": payload.email,
        "phone": payload.phone,
        "address": payload.address,
        "city": payload.city,
        "department": payload.department,
        "items": [item.model_dump() for item in payload.items],
    }
    fingerprint = hashlib.sha256(json.dumps(fingerprint_payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    existing = db.query(PaymentOrder).filter(PaymentOrder.idempotency_key == payload.request_key).first()
    if existing:
        if existing.request_fingerprint != fingerprint or existing.environment != settings.environment:
            raise HTTPException(status_code=409, detail="La clave ya fue utilizada para otro pedido.")
        if existing.status != "pendiente":
            raise HTTPException(status_code=409, detail="Este intento de pago ya fue procesado.")
        return serialize_checkout_order(existing, settings)

    order_items, amount = _priced_items(db, payload.items)
    reference = f"cw_{secrets.token_urlsafe(24)}"
    order = PaymentOrder(
        reference=reference, id_usuario=customer_user_id, idempotency_key=payload.request_key,
        request_fingerprint=fingerprint, amount_in_cents=amount, currency="COP", status="pendiente",
        customer_name=payload.full_name, customer_email=payload.email, customer_phone=payload.phone,
        direccion_entrega=payload.address, ciudad_entrega=payload.city, departamento_entrega=payload.department,
        items_json=json.dumps(order_items, ensure_ascii=False), environment=settings.environment,
    )
    order.detalles = [OrderDetail(
        item_type=i["item_type"], item_id_snapshot=i["item_id"],
        id_producto=i["item_id"] if i["item_type"] == "product" else None,
        id_servicio=i["item_id"] if i["item_type"] == "service" else None,
        item_code=i["code"], item_name=i["name"], quantity=i["quantity"],
        unit_price_in_cents=i["unit_price_in_cents"],
        line_total_in_cents=i["unit_price_in_cents"] * i["quantity"],
    ) for i in order_items]
    provider = "simulator" if simulator_enabled() else "payu"
    order.pagos = [Payment(provider=provider, idempotency_key=payload.request_key, amount_in_cents=amount,
                           currency="COP", status="pendiente")]
    db.add(order)
    try:
        db.commit()
        db.refresh(order)
    except IntegrityError as error:
        db.rollback()
        existing = db.query(PaymentOrder).filter(PaymentOrder.idempotency_key == payload.request_key).first()
        if existing and existing.request_fingerprint == fingerprint and existing.environment == settings.environment:
            return serialize_checkout_order(existing, settings)
        raise HTTPException(status_code=409, detail="No fue posible reservar una referencia de pago única.") from error
    return serialize_checkout_order(order, settings)


def serialize_payment_order(order: PaymentOrder) -> dict[str, Any]:
    return {
        "reference": order.reference, "amount_in_cents": order.amount_in_cents,
        "currency": order.currency, "status": order.status,
        "inventory_issue": order.inventory_issue,
        "created_at": order.fecha_creacion.isoformat() if order.fecha_creacion else None,
    }


def serialize_payment_details(order: PaymentOrder) -> dict[str, Any]:
    if order.detalles:
        items = [{
            "item_type": detail.item_type,
            "item_id": detail.item_id_snapshot,
            "code": detail.item_code,
            "name": detail.item_name,
            "quantity": detail.quantity,
            "unit_price_in_cents": detail.unit_price_in_cents,
        } for detail in order.detalles]
    else:
        items = json.loads(order.items_json)
    return {
        **serialize_payment_order(order),
        "order_status": order.order_status,
        "items": [{
            **item,
            "line_total_in_cents": item["unit_price_in_cents"] * item["quantity"],
        } for item in items],
    }


def _adjust_order_inventory(db: Session, order: PaymentOrder, *, decrement: bool) -> bool:
    items = order.detalles
    order_items = [{
        "item_type": d.item_type, "item_id": d.item_id_snapshot, "quantity": d.quantity
    } for d in items] if items else json.loads(order.items_json)
    try:
        with db.begin_nested():
            for item in order_items:
                if item["item_type"] != "product":
                    continue
                quantity = int(item["quantity"])
                stmt = update(Producto).where(Producto.id_producto == item["item_id"])
                if decrement:
                    stmt = stmt.where(Producto.existencias >= quantity).values(existencias=Producto.existencias - quantity)
                else:
                    stmt = stmt.values(existencias=Producto.existencias + quantity)
                if db.execute(stmt).rowcount != 1:
                    return False
    except Exception:
        return False
    return True


def apply_transaction_update(db: Session, order: PaymentOrder, transaction: dict[str, Any]) -> PaymentOrder:
    if transaction.get("reference") != order.reference:
        raise HTTPException(status_code=409, detail="La transacción no corresponde a esta referencia de pago.")
    if transaction.get("amount_in_cents") != order.amount_in_cents:
        raise HTTPException(status_code=409, detail="El monto confirmado por PayU no coincide con el pedido.")
    if transaction.get("currency") != order.currency:
        raise HTTPException(status_code=409, detail="La moneda confirmada por PayU no coincide con el pedido.")
    transaction_id = transaction.get("id")
    if not isinstance(transaction_id, str) or not TRANSACTION_ID_PATTERN.fullmatch(transaction_id):
        raise HTTPException(status_code=422, detail="PayU devolvió una identificación de pago inválida.")
    if order.provider_transaction_id and order.provider_transaction_id != transaction_id:
        raise HTTPException(status_code=409, detail="La referencia ya está asociada con otra transacción.")

    payu_status = transaction.get("status")
    if payu_status not in PAYU_STATE_MAP:
        return order
    next_status = PAYU_STATE_MAP[payu_status]
    previous = order.status
    if previous in FINAL_STATUSES and (next_status == "pendiente" or
        (previous != "aprobada" and next_status != previous) or
        (previous == "aprobada" and next_status not in {"aprobada", "cancelada"})):
        return order
    if next_status == "aprobada" and previous != "aprobada" and not order.inventory_applied:
        if _adjust_order_inventory(db, order, decrement=True):
            order.inventory_applied = True
            order.inventory_issue = False
        else:
            order.inventory_issue = True
    elif previous == "aprobada" and next_status != "aprobada" and order.inventory_applied:
        if _adjust_order_inventory(db, order, decrement=False):
            order.inventory_applied = False

    order.status = next_status
    order.provider_transaction_id = transaction_id
    payment = db.query(Payment).filter(Payment.id_payment_order == order.id_payment_order).order_by(Payment.id_payment).first()
    if payment is None:
        payment = Payment(id_payment_order=order.id_payment_order, provider="payu", idempotency_key=order.idempotency_key,
                          amount_in_cents=order.amount_in_cents, currency="COP", status=next_status)
        db.add(payment)
        db.flush()
    else:
        payment.status = next_status
    pt = db.query(PaymentTransaction).filter(PaymentTransaction.provider_transaction_id == transaction_id).first()
    if pt is None:
        db.add(PaymentTransaction(id_payment=payment.id_payment, provider_transaction_id=transaction_id,
                                   status=next_status, amount_in_cents=order.amount_in_cents, currency="COP"))
    elif pt.id_payment != payment.id_payment:
        raise HTTPException(status_code=409, detail="La transacción ya está asociada con otro pago.")
    else:
        pt.status = next_status
    try:
        db.commit()
        db.refresh(order)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="La transacción ya está asociada con otro pedido.") from error
    return order


@router.post("/checkout", status_code=201)
def create_checkout(payload: PaymentCheckoutRequest, db: Session = Depends(get_db),
                   actor: dict[str, Any] | None = Depends(optional_current_user)):
    customer_id = None
    if actor:
        if payload.email.casefold() != str(actor["email"]).casefold():
            raise HTTPException(status_code=403, detail="Para asociar este pedido a tu cuenta, usa el correo de tu sesión.")
        customer_id = int(actor["id_usuario"])
    return create_payment_checkout(payload, db, customer_id)


@router.get("/my-orders")
def customer_order_history(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
                           db: Session = Depends(get_db), actor: dict[str, Any] = Depends(current_user)):
    query = db.query(PaymentOrder).filter(PaymentOrder.id_usuario == int(actor["id_usuario"]))
    total = query.count()
    orders = query.order_by(PaymentOrder.fecha_creacion.desc(), PaymentOrder.id_payment_order.desc()).offset(offset).limit(limit).all()
    return {"items": [serialize_payment_details(order) for order in orders], "total": total, "limit": limit, "offset": offset}


@router.get("/my-orders/{reference}")
def get_customer_order(reference: str, db: Session = Depends(get_db),
                       actor: dict[str, Any] = Depends(current_user)):
    order = db.query(PaymentOrder).filter(
        PaymentOrder.reference == reference,
        PaymentOrder.id_usuario == int(actor["id_usuario"]),
    ).first()
    if order is None:
        raise HTTPException(status_code=404, detail="No se encontró el pedido asociado a tu cuenta.")
    return serialize_payment_details(order)


@router.post("/simulator/{reference}", status_code=200)
def apply_simulated_payment(
    reference: str,
    status_result: Literal["aprobada", "rechazada", "cancelada", "pendiente"],
    db: Session = Depends(get_db),
):
    if not simulator_enabled():
        raise HTTPException(status_code=404, detail="El simulador no está habilitado.")
    if not REFERENCE_PATTERN.fullmatch(reference):
        raise HTTPException(status_code=422, detail="La referencia de pago no es válida.")
    order = db.query(PaymentOrder).filter(PaymentOrder.reference == reference).first()
    if order is None:
        raise HTTPException(status_code=404, detail="No se encontró el pedido de pago.")

    state = {
        "aprobada": "4",
        "rechazada": "6",
        "cancelada": "5",
        "pendiente": "7",
    }[status_result]
    updated = apply_transaction_update(db, order, {
        "id": f"sim-{reference}-{status_result}",
        "reference": reference,
        "amount_in_cents": order.amount_in_cents,
        "currency": order.currency,
        "status": state,
    })
    return {"received": True, "matched": True, "payment": serialize_payment_order(updated)}


@router.get("/{reference}")
def get_payment_status(
    reference: str,
    transaction_id: str | None = Query(default=None, max_length=100),
    amount: str | None = Query(default=None, alias="TX_VALUE"),
    currency: str | None = Query(default=None, alias="currency"),
    state: str | None = Query(default=None, alias="transactionState"),
    signature: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    if not REFERENCE_PATTERN.fullmatch(reference):
        raise HTTPException(status_code=422, detail="La referencia de pago no tiene un formato válido.")
    order = db.query(PaymentOrder).filter(PaymentOrder.reference == reference).first()
    if order is None:
        raise HTTPException(status_code=404, detail="No se encontró el pedido de pago.")
    if transaction_id:
        if not TRANSACTION_ID_PATTERN.fullmatch(transaction_id):
            raise HTTPException(status_code=422, detail="La identificación de transacción no tiene un formato válido.")
        settings = load_payu_settings(require={"merchant_id", "api_key"})
        if order.environment != settings.environment:
            raise HTTPException(status_code=409, detail="El pedido fue creado en otro ambiente de PayU.")
        if not all((amount, currency, state, signature)):
            raise HTTPException(status_code=422, detail="La respuesta de PayU está incompleta.")
        try:
            returned_cents = int(Decimal(amount) * Decimal("100"))
        except Exception as error:
            raise HTTPException(status_code=422, detail="El monto retornado por PayU no es válido.") from error
        if not verify_payu_integrity(settings, reference, amount, currency, state, signature):
            raise HTTPException(status_code=401, detail="La firma de la respuesta de PayU no es válida.")
        if currency != order.currency or returned_cents != order.amount_in_cents:
            raise HTTPException(status_code=409, detail="La respuesta de PayU no coincide con el pedido.")
        order = apply_transaction_update(db, order, {
            "id": transaction_id, "reference": reference,
            "amount_in_cents": returned_cents, "currency": currency, "status": state,
        })
    return serialize_payment_order(order)


@router.post("/webhook", status_code=200)
async def payu_webhook(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    data = {key: str(value) for key, value in form.multi_items()}
    reference = data.get("reference_sale") or data.get("referenceCode")
    if not reference:
        raise HTTPException(status_code=422, detail="El evento PayU no contiene una referencia válida.")
    if not REFERENCE_PATTERN.fullmatch(reference):
        raise HTTPException(status_code=422, detail="El evento PayU no contiene una referencia válida.")
    order = db.query(PaymentOrder).filter(PaymentOrder.reference == reference).first()
    if order is None:
        return {"received": True, "matched": False}

    settings = load_payu_settings(require={"merchant_id", "api_key"})
    if order.environment != settings.environment:
        raise HTTPException(status_code=409, detail="El pedido pertenece a otro ambiente de PayU.")
    merchant_id = data.get("merchant_id") or settings.merchant_id
    amount = data.get("value")
    currency = data.get("currency")
    state = data.get("state_pol")
    signature = data.get("sign")
    if merchant_id != settings.merchant_id:
        raise HTTPException(status_code=401, detail="La confirmación PayU no corresponde a este comercio.")
    if not verify_payu_integrity(settings, reference, amount or "", currency or "", state or "", signature or ""):
        raise HTTPException(status_code=401, detail="La firma de la confirmación PayU no es válida.")
    try:
        amount_cents = int(Decimal(amount) * Decimal("100"))
    except Exception as error:
        raise HTTPException(status_code=422, detail="La confirmación PayU contiene un monto inválido.") from error
    transaction_id = data.get("transaction_id") or data.get("transactionId") or f"payu-{reference}-{state}"
    if not TRANSACTION_ID_PATTERN.fullmatch(transaction_id):
        raise HTTPException(status_code=422, detail="La confirmación PayU contiene una identificación inválida.")
    updated = apply_transaction_update(db, order, {
        "id": transaction_id, "reference": reference,
        "amount_in_cents": amount_cents, "currency": currency, "status": state,
    })
    return {"received": True, "matched": True, "payment": serialize_payment_order(updated)}
