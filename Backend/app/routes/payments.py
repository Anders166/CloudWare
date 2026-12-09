import hashlib
import hmac
import json
import os
import re
import secrets
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Literal
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (
    OrderDetail,
    Payment,
    PaymentOrder,
    PaymentTransaction,
    Producto,
    Servicio,
)
from .auth import current_user, optional_current_user
from ..validation import validate_email, validate_name, validate_phone


router = APIRouter(prefix="/payments", tags=["pagos"])
REFERENCE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{20,80}$")
TRANSACTION_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,100}$")
IDEMPOTENCY_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_-]{16,64}$")
FINAL_STATUSES = {"aprobada", "rechazada", "cancelada"}
WOMPI_STATUSES = {
    "PENDING": "pendiente",
    "APPROVED": "aprobada",
    "DECLINED": "rechazada",
    "ERROR": "rechazada",
    "VOIDED": "cancelada",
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
    def reject_duplicate_items(self):
        identifiers = [(item.item_type, item.item_id) for item in self.items]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("El pedido contiene elementos duplicados.")
        if self.address and (not self.city or not self.department):
            raise ValueError("La dirección de entrega requiere ciudad y departamento.")
        return self


@dataclass(frozen=True)
class WompiSettings:
    environment: str
    public_key: str
    private_key: str
    integrity_secret: str
    events_secret: str
    frontend_base_url: str

    @property
    def api_base_url(self) -> str:
        if self.environment == "test":
            return "https://sandbox.wompi.co/v1"
        return "https://production.wompi.co/v1"

    @property
    def checkout_url(self) -> str:
        return "https://checkout.wompi.co/p/"


def load_wompi_settings(*, require: set[str]) -> WompiSettings:
    environment = os.getenv("WOMPI_ENVIRONMENT", "test").strip().casefold()
    environment = {"sandbox": "test", "prod": "production"}.get(environment, environment)
    if environment not in {"test", "production"}:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El ambiente de pagos Wompi no está configurado correctamente.",
        )

    frontend_base_url = os.getenv(
        "FRONTEND_BASE_URL",
        "http://localhost:5173",
    ).strip().rstrip("/")
    if frontend_base_url and not frontend_base_url.startswith(("http://", "https://")):
        frontend_base_url = f"https://{frontend_base_url}"

    settings = WompiSettings(
        environment=environment,
        public_key=os.getenv("WOMPI_PUBLIC_KEY", "").strip(),
        private_key=os.getenv("WOMPI_PRIVATE_KEY", "").strip(),
        integrity_secret=os.getenv("WOMPI_INTEGRITY_SECRET", "").strip(),
        events_secret=os.getenv("WOMPI_EVENTS_SECRET", "").strip(),
        frontend_base_url=frontend_base_url,
    )
    prefixes = {
        "test": {
            "public_key": "pub_test_",
            "private_key": "prv_test_",
            "integrity_secret": "test_integrity_",
            "events_secret": "test_events_",
        },
        "production": {
            "public_key": "pub_prod_",
            "private_key": "prv_prod_",
            "integrity_secret": "prod_integrity_",
            "events_secret": "prod_events_",
        },
    }[environment]

    for setting_name in require:
        value = getattr(settings, setting_name)
        if not value:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="La pasarela Wompi no está configurada. Define sus credenciales en el entorno del backend.",
            )
        if not value.startswith(prefixes[setting_name]):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Las credenciales Wompi no corresponden al ambiente seleccionado.",
            )

    if not settings.frontend_base_url.startswith(("https://", "http://localhost", "http://127.0.0.1")):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="La URL del frontend para retornar del pago no es válida.",
        )
    if environment == "production" and not settings.frontend_base_url.startswith("https://"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El frontend debe usar HTTPS para recibir retornos de pagos en producción.",
        )
    return settings


def generate_integrity_signature(
    reference: str,
    amount_in_cents: int,
    currency: str,
    integrity_secret: str,
) -> str:
    concatenated = f"{reference}{amount_in_cents}{currency}{integrity_secret}"
    return hashlib.sha256(concatenated.encode("utf-8")).hexdigest()


def build_checkout_url(
    *,
    settings: WompiSettings,
    reference: str,
    amount_in_cents: int,
    email: str,
    full_name: str,
    phone: str,
) -> str:
    signature = generate_integrity_signature(
        reference,
        amount_in_cents,
        "COP",
        settings.integrity_secret,
    )
    redirect_url = (
        f"{settings.frontend_base_url}/pago/resultado"
        f"?reference={quote(reference, safe='')}"
    )
    phone_digits = re.sub(r"\D", "", phone)
    parameters = {
        "public-key": settings.public_key,
        "currency": "COP",
        "amount-in-cents": str(amount_in_cents),
        "reference": reference,
        "signature:integrity": signature,
        "redirect-url": redirect_url,
        "customer-data:email": email,
        "customer-data:full-name": full_name,
    }
    if phone_digits.startswith("57") and len(phone_digits) == 12:
        parameters["customer-data:phone-number"] = phone_digits[2:]
        parameters["customer-data:phone-number-prefix"] = "+57"
    elif len(phone_digits) == 10:
        parameters["customer-data:phone-number"] = phone_digits
        parameters["customer-data:phone-number-prefix"] = "+57"
    return f"{settings.checkout_url}?{urlencode(parameters)}"


def price_to_cents(price: Decimal) -> int:
    cents = price * Decimal("100")
    if cents != cents.to_integral_value():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El precio del catálogo no puede representarse en centavos.",
        )
    return int(cents)


def _priced_items(
    db: Session,
    items: list[PaymentItem],
) -> tuple[list[dict[str, Any]], int]:
    order_items: list[dict[str, Any]] = []
    total_in_cents = 0

    for item in items:
        if item.item_type == "product":
            catalog_item = (
                db.query(Producto)
                .filter(
                    Producto.id_producto == item.item_id,
                    Producto.estado == "activo",
                )
                .first()
            )
            if catalog_item is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Uno de los productos del pedido ya no está disponible.",
                )
            if catalog_item.existencias < item.quantity:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"No hay existencias suficientes de {catalog_item.nombre}.",
                )
            unit_price = Decimal(catalog_item.precio)
            currency = catalog_item.moneda
        else:
            catalog_item = (
                db.query(Servicio)
                .filter(
                    Servicio.id_servicio == item.item_id,
                    Servicio.estado == "activo",
                )
                .first()
            )
            if catalog_item is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Uno de los servicios del pedido ya no está disponible.",
                )
            if catalog_item.precio_base is None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"El precio de {catalog_item.nombre} requiere cotización.",
                )
            unit_price = Decimal(catalog_item.precio_base)
            currency = catalog_item.moneda

        if currency != "COP":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Wompi Colombia solo permite cobrar pedidos en COP.",
            )
        unit_price_in_cents = price_to_cents(unit_price)
        line_total = unit_price_in_cents * item.quantity
        if line_total <= 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El precio de {catalog_item.nombre} debe ser mayor que cero para pagarlo en línea.",
            )
        total_in_cents += line_total
        order_items.append(
            {
                "item_type": item.item_type,
                "item_id": item.item_id,
                "code": catalog_item.codigo,
                "name": catalog_item.nombre,
                "quantity": item.quantity,
                "unit_price_in_cents": unit_price_in_cents,
            }
        )

    return order_items, total_in_cents


def create_payment_checkout(
    payload: PaymentCheckoutRequest,
    db: Session,
    customer_user_id: int | None = None,
) -> dict[str, Any]:
    settings = load_wompi_settings(require={"public_key", "integrity_secret"})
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
    request_fingerprint = hashlib.sha256(
        json.dumps(
            fingerprint_payload,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()

    existing_order = (
        db.query(PaymentOrder)
        .filter(PaymentOrder.idempotency_key == payload.request_key)
        .first()
    )
    if existing_order is not None:
        if (
            existing_order.request_fingerprint != request_fingerprint
            or existing_order.environment != settings.environment
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="La clave ya fue utilizada para otro pedido.",
            )
        if existing_order.status != "pendiente":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Este intento de pago ya fue procesado.",
            )
        return serialize_checkout_order(existing_order, settings)

    order_items, amount_in_cents = _priced_items(db, payload.items)
    reference = f"cw_{secrets.token_urlsafe(24)}"
    order = PaymentOrder(
        reference=reference,
        id_usuario=customer_user_id,
        idempotency_key=payload.request_key,
        request_fingerprint=request_fingerprint,
        amount_in_cents=amount_in_cents,
        currency="COP",
        status="pendiente",
        customer_name=payload.full_name,
        customer_email=payload.email,
        customer_phone=payload.phone,
        direccion_entrega=payload.address,
        ciudad_entrega=payload.city,
        departamento_entrega=payload.department,
        items_json=json.dumps(order_items, ensure_ascii=False),
        environment=settings.environment,
    )
    order.detalles = [
        OrderDetail(
            item_type=item["item_type"],
            item_id_snapshot=item["item_id"],
            id_producto=item["item_id"] if item["item_type"] == "product" else None,
            id_servicio=item["item_id"] if item["item_type"] == "service" else None,
            item_code=item["code"],
            item_name=item["name"],
            quantity=item["quantity"],
            unit_price_in_cents=item["unit_price_in_cents"],
            line_total_in_cents=item["unit_price_in_cents"] * item["quantity"],
        )
        for item in order_items
    ]
    order.pagos = [
        Payment(
            provider="wompi",
            idempotency_key=payload.request_key,
            amount_in_cents=amount_in_cents,
            currency="COP",
            status="pendiente",
        )
    ]
    db.add(order)
    try:
        db.commit()
        db.refresh(order)
    except IntegrityError as error:
        db.rollback()
        existing_order = (
            db.query(PaymentOrder)
            .filter(PaymentOrder.idempotency_key == payload.request_key)
            .first()
        )
        if (
            existing_order is not None
            and existing_order.request_fingerprint == request_fingerprint
            and existing_order.environment == settings.environment
            and existing_order.status == "pendiente"
        ):
            return serialize_checkout_order(existing_order, settings)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No fue posible reservar una referencia de pago única. Inténtalo nuevamente.",
        ) from error

    return serialize_checkout_order(order, settings)


def serialize_checkout_order(
    order: PaymentOrder,
    settings: WompiSettings,
) -> dict[str, Any]:
    return {
        "reference": order.reference,
        "amount_in_cents": order.amount_in_cents,
        "currency": order.currency,
        "status": order.status,
        "checkout_url": build_checkout_url(
            settings=settings,
            reference=order.reference,
            amount_in_cents=order.amount_in_cents,
            email=order.customer_email,
            full_name=order.customer_name,
            phone=order.customer_phone,
        ),
    }


def serialize_payment_order(order: PaymentOrder) -> dict[str, Any]:
    return {
        "reference": order.reference,
        "amount_in_cents": order.amount_in_cents,
        "currency": order.currency,
        "status": order.status,
        "inventory_issue": order.inventory_issue,
        "created_at": order.fecha_creacion.isoformat() if order.fecha_creacion else None,
    }


def serialize_payment_details(order: PaymentOrder) -> dict[str, Any]:
    if order.detalles:
        items = [
            {
                "item_type": detail.item_type,
                "item_id": detail.item_id_snapshot,
                "code": detail.item_code,
                "name": detail.item_name,
                "quantity": detail.quantity,
                "unit_price_in_cents": detail.unit_price_in_cents,
            }
            for detail in order.detalles
        ]
    else:
        try:
            items = json.loads(order.items_json)
        except json.JSONDecodeError as error:
            raise RuntimeError("El detalle guardado del pedido no tiene un formato válido.") from error

    return {
        **serialize_payment_order(order),
        "order_status": order.order_status,
        "items": [
            {
                **item,
                "line_total_in_cents": item["unit_price_in_cents"] * item["quantity"],
            }
            for item in items
        ],
    }


class InventoryUnavailable(Exception):
    pass


def _adjust_order_inventory(db: Session, order: PaymentOrder, *, decrement: bool) -> bool:
    if order.detalles:
        order_items = [
            {
                "item_type": detail.item_type,
                "item_id": detail.item_id_snapshot,
                "quantity": detail.quantity,
            }
            for detail in order.detalles
        ]
    else:
        try:
            order_items = json.loads(order.items_json)
        except json.JSONDecodeError as error:
            raise RuntimeError("El pedido de pago guardado tiene un detalle inválido.") from error

    try:
        with db.begin_nested():
            for item in order_items:
                if item["item_type"] != "product":
                    continue
                quantity = int(item["quantity"])
                stock_update = update(Producto).where(
                    Producto.id_producto == item["item_id"],
                )
                if decrement:
                    stock_update = stock_update.where(Producto.existencias >= quantity).values(
                        existencias=Producto.existencias - quantity,
                    )
                else:
                    stock_update = stock_update.values(
                        existencias=Producto.existencias + quantity,
                    )
                result = db.execute(stock_update)
                if result.rowcount != 1:
                    raise InventoryUnavailable
    except InventoryUnavailable:
        return False
    return True


def apply_transaction_update(
    db: Session,
    order: PaymentOrder,
    transaction: dict[str, Any],
) -> PaymentOrder:
    if transaction.get("reference") != order.reference:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La transacción no corresponde a esta referencia de pago.",
        )
    if transaction.get("amount_in_cents") != order.amount_in_cents:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El monto confirmado por Wompi no coincide con el pedido.",
        )
    if transaction.get("currency") != order.currency:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La moneda confirmada por Wompi no coincide con el pedido.",
        )

    transaction_id = transaction.get("id")
    if not isinstance(transaction_id, str) or not TRANSACTION_ID_PATTERN.fullmatch(transaction_id):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Wompi devolvió una identificación de transacción inválida.",
        )
    current_transaction_id = order.wompi_transaction_id
    if current_transaction_id and current_transaction_id != transaction_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La referencia ya está asociada con otra transacción.",
        )

    wompi_status = transaction.get("status")
    if wompi_status not in WOMPI_STATUSES:
        return order
    next_status = WOMPI_STATUSES[wompi_status]
    previous_status = order.status
    if previous_status in FINAL_STATUSES and (
        next_status == "pendiente"
        or (previous_status != "aprobada" and next_status != previous_status)
        or (previous_status == "aprobada" and next_status not in {"aprobada", "cancelada"})
    ):
        return order

    if next_status == "aprobada" and previous_status != "aprobada" and not order.inventory_applied:
        if _adjust_order_inventory(db, order, decrement=True):
            order.inventory_applied = True
            order.inventory_issue = False
        else:
            order.inventory_issue = True
    elif previous_status == "aprobada" and next_status != "aprobada" and order.inventory_applied:
        if _adjust_order_inventory(db, order, decrement=False):
            order.inventory_applied = False
        else:
            order.inventory_issue = True

    order.status = next_status
    order.wompi_transaction_id = transaction_id
    payment = (
        db.query(Payment)
        .filter(Payment.id_payment_order == order.id_payment_order)
        .order_by(Payment.id_payment)
        .first()
    )
    if payment is None:
        payment = Payment(
            id_payment_order=order.id_payment_order,
            provider="wompi",
            idempotency_key=order.idempotency_key,
            amount_in_cents=order.amount_in_cents,
            currency=order.currency,
            status=next_status,
        )
        db.add(payment)
        db.flush()
    else:
        payment.status = next_status

    payment_transaction = (
        db.query(PaymentTransaction)
        .filter(PaymentTransaction.provider_transaction_id == transaction_id)
        .first()
    )
    if payment_transaction is None:
        payment_transaction = PaymentTransaction(
            id_payment=payment.id_payment,
            provider_transaction_id=transaction_id,
            status=next_status,
            amount_in_cents=order.amount_in_cents,
            currency=order.currency,
        )
        db.add(payment_transaction)
    elif payment_transaction.id_payment != payment.id_payment:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La transacción ya está asociada con otro pago.",
        )
    else:
        payment_transaction.status = next_status
        payment_transaction.amount_in_cents = order.amount_in_cents
        payment_transaction.currency = order.currency
    try:
        db.commit()
        db.refresh(order)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La transacción ya está asociada con otro pedido.",
        ) from error
    return order


def fetch_wompi_transaction(
    transaction_id: str,
    *,
    private_key: str,
    api_base_url: str,
) -> dict[str, Any]:
    url = f"{api_base_url}/transactions/{quote(transaction_id, safe='')}"
    request = Request(
        url,
        headers={
            "Authorization": f"Bearer {private_key}",
            "Accept": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        if error.code == 404:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Wompi todavía no encuentra la transacción asociada.",
            ) from error
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Wompi no pudo verificar la transacción en este momento.",
        ) from error
    except (TimeoutError, URLError) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="No fue posible conectarse con Wompi para verificar el pago.",
        ) from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Wompi devolvió una respuesta de transacción inválida.",
        ) from error

    transaction = result.get("data") if isinstance(result, dict) else None
    if not isinstance(transaction, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Wompi devolvió una respuesta de transacción incompleta.",
        )
    return transaction


def _event_property(data: dict[str, Any], property_path: str) -> str:
    value: Any = data
    for segment in property_path.split("."):
        if not isinstance(value, dict) or segment not in value:
            raise ValueError("El evento Wompi no contiene una propiedad firmada.")
        value = value[segment]
    if value is None or isinstance(value, (dict, list)):
        raise ValueError("El evento Wompi contiene una propiedad firmada inválida.")
    return str(value)


def verify_wompi_event_signature(
    event_body: dict[str, Any],
    *,
    events_secret: str,
    header_checksum: str | None = None,
) -> bool:
    signature = event_body.get("signature")
    data = event_body.get("data")
    if not isinstance(signature, dict) or not isinstance(data, dict):
        return False
    properties = signature.get("properties")
    checksum = signature.get("checksum")
    timestamp = event_body.get("timestamp")
    if (
        not isinstance(properties, list)
        or not properties
        or not all(isinstance(item, str) for item in properties)
        or not isinstance(checksum, str)
        or not isinstance(timestamp, (str, int))
        or isinstance(timestamp, bool)
    ):
        return False
    try:
        signed_values = "".join(_event_property(data, property_path) for property_path in properties)
    except ValueError:
        return False
    calculated_checksum = hashlib.sha256(
        f"{signed_values}{timestamp}{events_secret}".encode("utf-8")
    ).hexdigest()
    if not hmac.compare_digest(calculated_checksum.casefold(), checksum.casefold()):
        return False
    if header_checksum and not hmac.compare_digest(
        calculated_checksum.casefold(),
        header_checksum.casefold(),
    ):
        return False
    return True


@router.post("/checkout", status_code=status.HTTP_201_CREATED)
def create_checkout(
    payload: PaymentCheckoutRequest,
    db: Session = Depends(get_db),
    actor: dict[str, Any] | None = Depends(optional_current_user),
):
    customer_user_id = None
    if actor is not None:
        if payload.email.casefold() != str(actor["email"]).casefold():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Para asociar este pedido a tu cuenta, usa el correo de tu sesión.",
            )
        customer_user_id = int(actor["id_usuario"])
    return create_payment_checkout(payload, db, customer_user_id)


@router.get("/my-orders")
def customer_order_history(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: dict[str, Any] = Depends(current_user),
):
    user_id = int(actor["id_usuario"])
    query = db.query(PaymentOrder).filter(PaymentOrder.id_usuario == user_id)
    total = query.count()
    orders = (
        query.order_by(PaymentOrder.fecha_creacion.desc(), PaymentOrder.id_payment_order.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return {
        "items": [serialize_payment_details(order) for order in orders],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/my-orders/{reference}")
def get_customer_order(
    reference: str,
    db: Session = Depends(get_db),
    actor: dict[str, Any] = Depends(current_user),
):
    order = (
        db.query(PaymentOrder)
        .filter(
            PaymentOrder.reference == reference,
            PaymentOrder.id_usuario == int(actor["id_usuario"]),
        )
        .first()
    )
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró el pedido asociado a tu cuenta.",
        )
    return serialize_payment_details(order)


@router.get("/{reference}")
def get_payment_status(
    reference: str,
    transaction_id: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
):
    if not REFERENCE_PATTERN.fullmatch(reference):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La referencia de pago no tiene un formato válido.",
        )
    order = db.query(PaymentOrder).filter(PaymentOrder.reference == reference).first()
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró el pedido de pago.",
        )
    if transaction_id:
        if not TRANSACTION_ID_PATTERN.fullmatch(transaction_id):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="La identificación de transacción no tiene un formato válido.",
            )
        settings = load_wompi_settings(require={"private_key"})
        if order.environment != settings.environment:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El pedido fue creado en otro ambiente de Wompi.",
            )
        transaction = fetch_wompi_transaction(
            transaction_id,
            private_key=settings.private_key,
            api_base_url=settings.api_base_url,
        )
        order = apply_transaction_update(db, order, transaction)
    return serialize_payment_order(order)


@router.post("/webhook", status_code=status.HTTP_200_OK)
def wompi_webhook(
    event_body: dict[str, Any],
    x_event_checksum: str | None = Header(default=None, alias="X-Event-Checksum"),
    db: Session = Depends(get_db),
):
    if event_body.get("event") != "transaction.updated":
        return {"received": True, "ignored": True}

    settings = load_wompi_settings(require={"events_secret"})
    expected_environment = "test" if settings.environment == "test" else "prod"
    if event_body.get("environment") != expected_environment:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El evento no corresponde al ambiente Wompi configurado.",
        )
    if not verify_wompi_event_signature(
        event_body,
        events_secret=settings.events_secret,
        header_checksum=x_event_checksum,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="La firma del evento Wompi no es válida.",
        )

    transaction = event_body.get("data", {}).get("transaction")
    if not isinstance(transaction, dict):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El evento Wompi no contiene una transacción válida.",
        )
    reference = transaction.get("reference")
    if not isinstance(reference, str) or not REFERENCE_PATTERN.fullmatch(reference):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El evento Wompi no contiene una referencia válida.",
        )
    order = db.query(PaymentOrder).filter(PaymentOrder.reference == reference).first()
    if order is None:
        return {"received": True, "matched": False}
    if order.environment != settings.environment:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El pedido pertenece a otro ambiente Wompi.",
        )

    updated_order = apply_transaction_update(db, order, transaction)
    return {
        "received": True,
        "matched": True,
        "payment": serialize_payment_order(updated_order),
    }
