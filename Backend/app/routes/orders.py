from datetime import date, datetime, time, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import require_permission
from ..models import PaymentOrder
from .payments import serialize_payment_details


router = APIRouter(prefix="/admin", tags=["pedidos y ventas"])
OrderStatus = Literal["recibido", "en_proceso", "completado", "cancelado"]
PaymentStatus = Literal["pendiente", "aprobada", "rechazada", "cancelada"]
ORDER_TRANSITIONS = {
    "recibido": {"en_proceso", "cancelado"},
    "en_proceso": {"completado", "cancelado"},
    "completado": set(),
    "cancelado": set(),
}


class OrderStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_status: OrderStatus


def build_order_query(
    db: Session,
    *,
    search: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    order_status: str | None = None,
    payment_status: str | None = None,
):
    query = db.query(PaymentOrder)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                PaymentOrder.reference.ilike(term),
                PaymentOrder.customer_name.ilike(term),
                PaymentOrder.customer_email.ilike(term),
            )
        )
    if from_date:
        query = query.filter(
            PaymentOrder.fecha_creacion >= datetime.combine(from_date, time.min)
        )
    if to_date:
        query = query.filter(
            PaymentOrder.fecha_creacion < datetime.combine(to_date + timedelta(days=1), time.min)
        )
    if order_status:
        query = query.filter(PaymentOrder.order_status == order_status)
    if payment_status:
        query = query.filter(PaymentOrder.status == payment_status)
    return query


def serialize_admin_order(order: PaymentOrder) -> dict[str, Any]:
    return {
        **serialize_payment_details(order),
        "customer": {
            "user_id": order.id_usuario,
            "name": order.customer_name,
            "email": order.customer_email,
            "phone": order.customer_phone,
        },
        "delivery": {
            "address": order.direccion_entrega,
            "city": order.ciudad_entrega,
            "department": order.departamento_entrega,
        },
        "transaction_id": order.provider_transaction_id,
        "environment": order.environment,
    }


@router.get("/orders")
def list_admin_orders(
    search: str | None = Query(default=None, max_length=150),
    from_date: date | None = None,
    to_date: date | None = None,
    order_status: OrderStatus | None = None,
    payment_status: PaymentStatus | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("orders:read")),
):
    if from_date and to_date and from_date > to_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La fecha inicial debe ser anterior o igual a la fecha final.",
        )
    query = build_order_query(
        db,
        search=search,
        from_date=from_date,
        to_date=to_date,
        order_status=order_status,
        payment_status=payment_status,
    )
    total = query.count()
    orders = (
        query.order_by(PaymentOrder.fecha_creacion.desc(), PaymentOrder.id_payment_order.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return {
        "items": [serialize_admin_order(order) for order in orders],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/orders/{reference}")
def get_admin_order(
    reference: str,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("orders:read")),
):
    order = db.query(PaymentOrder).filter(PaymentOrder.reference == reference).first()
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró el pedido.",
        )
    return serialize_admin_order(order)


@router.patch("/orders/{reference}")
def update_admin_order(
    reference: str,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("orders:update")),
):
    order = db.query(PaymentOrder).filter(PaymentOrder.reference == reference).first()
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró el pedido.",
        )
    next_status = payload.order_status
    if next_status == order.order_status:
        return serialize_admin_order(order)
    if next_status not in ORDER_TRANSITIONS[order.order_status]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El pedido no puede cambiar a ese estado desde su estado actual.",
        )
    if next_status in {"en_proceso", "completado"} and order.status != "aprobada":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solo se pueden procesar pedidos con el pago aprobado.",
        )
    if next_status == "cancelado" and order.status == "aprobada":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se puede cancelar un pago aprobado sin un proceso de reembolso.",
        )

    order.order_status = next_status
    db.commit()
    db.refresh(order)
    return serialize_admin_order(order)


@router.get("/reports/sales")
def sales_report(
    from_date: date | None = None,
    to_date: date | None = None,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("reports:read")),
):
    today = date.today()
    report_from = from_date or (today - timedelta(days=29))
    report_to = to_date or today
    if report_from > report_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La fecha inicial debe ser anterior o igual a la fecha final.",
        )
    if (report_to - report_from).days > 365:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El reporte puede abarcar como máximo 366 días.",
        )

    start = datetime.combine(report_from, time.min)
    end = datetime.combine(report_to + timedelta(days=1), time.min)
    date_filter = (
        PaymentOrder.fecha_creacion >= start,
        PaymentOrder.fecha_creacion < end,
    )
    payment_counts = dict(
        db.query(PaymentOrder.status, func.count(PaymentOrder.id_payment_order))
        .filter(*date_filter)
        .group_by(PaymentOrder.status)
        .all()
    )
    order_counts = dict(
        db.query(PaymentOrder.order_status, func.count(PaymentOrder.id_payment_order))
        .filter(*date_filter)
        .group_by(PaymentOrder.order_status)
        .all()
    )
    revenue_rows = (
        db.query(PaymentOrder.currency, func.sum(PaymentOrder.amount_in_cents))
        .filter(*date_filter, PaymentOrder.status == "aprobada")
        .group_by(PaymentOrder.currency)
        .all()
    )
    daily_rows = (
        db.query(
            func.date(PaymentOrder.fecha_creacion).label("day"),
            func.count(PaymentOrder.id_payment_order),
            func.sum(PaymentOrder.amount_in_cents),
        )
        .filter(*date_filter, PaymentOrder.status == "aprobada")
        .group_by(func.date(PaymentOrder.fecha_creacion))
        .order_by(func.date(PaymentOrder.fecha_creacion))
        .all()
    )
    return {
        "from_date": report_from.isoformat(),
        "to_date": report_to.isoformat(),
        "total_orders": sum(payment_counts.values()),
        "payment_status_counts": {
            key: payment_counts.get(key, 0)
            for key in ("pendiente", "aprobada", "rechazada", "cancelada")
        },
        "order_status_counts": {
            key: order_counts.get(key, 0)
            for key in ("recibido", "en_proceso", "completado", "cancelado")
        },
        "approved_revenue_by_currency": {
            currency: int(amount or 0) for currency, amount in revenue_rows
        },
        "daily_approved_sales": [
            {
                "date": str(day),
                "orders": count,
                "amount_in_cents": int(amount or 0),
            }
            for day, count, amount in daily_rows
        ],
    }
