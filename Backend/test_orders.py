import json
import unittest
from datetime import date, datetime

from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.database import Base
from app.dependencies import require_permission
from app.models import PaymentOrder, Permiso, Rol, RolPermiso, Usuario
from app.routes.orders import (
    OrderStatusUpdate,
    list_admin_orders,
    sales_report,
    update_admin_order,
)
from app.routes.payments import customer_order_history, get_customer_order


class OrderManagementTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _record):
            connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        self.role = Rol(nombre="cliente", estado="activo")
        self.session.add(self.role)
        self.session.flush()
        self.user = self.create_user("ana@example.com", "123456789")
        self.other_user = self.create_user("otro@example.com", "987654321")
        self.session.commit()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def create_user(self, email, document):
        user = Usuario(
            id_rol=self.role.id_rol,
            nombres="Ana",
            apellidos="Prueba",
            tipo_documento="CC",
            numero_documento=document,
            email=email,
            password="hashed-password",
            estado="activo",
        )
        self.session.add(user)
        self.session.flush()
        return user

    def create_order(
        self,
        reference,
        *,
        user_id=None,
        payment_status="pendiente",
        order_status="recibido",
        created_at=None,
        amount=125000,
        email="ana@example.com",
    ):
        order = PaymentOrder(
            reference=reference,
            id_usuario=user_id,
            idempotency_key=f"idempotency-{reference}",
            request_fingerprint=f"fingerprint-{reference}",
            amount_in_cents=amount,
            currency="COP",
            status=payment_status,
            order_status=order_status,
            customer_name="Ana Prueba",
            customer_email=email,
            customer_phone="3001234567",
            items_json=json.dumps(
                [
                    {
                        "item_type": "product",
                        "item_id": 1,
                        "name": "Licencia",
                        "quantity": 1,
                        "unit_price_in_cents": amount,
                    }
                ]
            ),
            environment="test",
            fecha_creacion=created_at or datetime(2026, 1, 15, 12, 0),
        )
        self.session.add(order)
        self.session.commit()
        return order

    def test_customer_history_only_returns_orders_owned_by_authenticated_user(self):
        self.create_order("ORDER-MINE", user_id=self.user.id_usuario)
        self.create_order("ORDER-OTHER", user_id=self.other_user.id_usuario)
        self.create_order("ORDER-GUEST")

        result = customer_order_history(
            offset=0,
            limit=20,
            db=self.session,
            actor={"id_usuario": self.user.id_usuario},
        )

        self.assertEqual(result["total"], 1)
        self.assertEqual([item["reference"] for item in result["items"]], ["ORDER-MINE"])

    def test_customer_order_detail_is_limited_to_its_owner(self):
        own_order = self.create_order("ORDER-MINE", user_id=self.user.id_usuario)
        self.create_order("ORDER-OTHER", user_id=self.other_user.id_usuario)
        actor = {"id_usuario": self.user.id_usuario}

        result = get_customer_order(own_order.reference, self.session, actor)
        self.assertEqual(result["reference"], own_order.reference)

        with self.assertRaises(HTTPException) as denied:
            get_customer_order("ORDER-OTHER", self.session, actor)
        self.assertEqual(denied.exception.status_code, 404)

    def test_admin_search_and_status_filters_return_matching_orders(self):
        self.create_order("ORDER-ANA", email="ana@example.com", payment_status="aprobada")
        self.create_order("ORDER-OTHER", email="other@example.com", payment_status="pendiente")
        actor = {"id_usuario": 1, "id_rol": self.role.id_rol, "rol": "administrador"}
        self.add_admin_permissions(actor)

        result = list_admin_orders(
            search="ana@example.com",
            from_date=date(2026, 1, 1),
            to_date=date(2026, 1, 31),
            order_status=None,
            payment_status="aprobada",
            offset=0,
            limit=20,
            db=self.session,
            _=actor,
        )

        self.assertEqual(result["total"], 1)
        self.assertEqual(result["items"][0]["reference"], "ORDER-ANA")

    def test_order_status_requires_approved_payment_and_valid_transition(self):
        pending = self.create_order("ORDER-PENDING")
        actor = {"id_usuario": 1, "id_rol": self.role.id_rol, "rol": "administrador"}
        with self.assertRaises(HTTPException) as pending_error:
            update_admin_order(
                pending.reference,
                OrderStatusUpdate(order_status="en_proceso"),
                db=self.session,
                _=actor,
            )
        self.assertEqual(pending_error.exception.status_code, 409)

        approved = self.create_order(
            "ORDER-APPROVED",
            payment_status="aprobada",
        )
        updated = update_admin_order(
            approved.reference,
            OrderStatusUpdate(order_status="en_proceso"),
            db=self.session,
            _=actor,
        )
        self.assertEqual(updated["order_status"], "en_proceso")

        with self.assertRaises(HTTPException) as cancel_error:
            update_admin_order(
                approved.reference,
                OrderStatusUpdate(order_status="cancelado"),
                db=self.session,
                _=actor,
            )
        self.assertEqual(cancel_error.exception.status_code, 409)

    def test_sales_report_only_counts_approved_payments_as_revenue(self):
        self.create_order("ORDER-PAID", payment_status="aprobada", amount=250000)
        self.create_order("ORDER-PENDING", payment_status="pendiente", amount=90000)
        actor = {"id_usuario": 1, "id_rol": self.role.id_rol, "rol": "administrador"}

        report = sales_report(
            from_date=date(2026, 1, 1),
            to_date=date(2026, 1, 31),
            db=self.session,
            _=actor,
        )

        self.assertEqual(report["total_orders"], 2)
        self.assertEqual(report["payment_status_counts"]["aprobada"], 1)
        self.assertEqual(report["approved_revenue_by_currency"], {"COP": 250000})
        self.assertEqual(report["daily_approved_sales"][0]["amount_in_cents"], 250000)

    def test_order_permissions_are_enforced_by_backend_dependency(self):
        employee = Rol(nombre="empleado", estado="activo")
        self.session.add_all(
            [
                employee,
                Permiso(codigo="orders:read", descripcion="Consultar pedidos"),
            ]
        )
        self.session.flush()
        self.session.add(RolPermiso(id_rol=employee.id_rol, permiso="orders:read"))
        self.session.commit()
        actor = {"id_usuario": 1, "id_rol": employee.id_rol, "rol": "empleado"}

        self.assertEqual(
            require_permission("orders:read")(user=actor, db=self.session),
            actor,
        )
        with self.assertRaises(HTTPException) as denied:
            require_permission("orders:update")(user=actor, db=self.session)
        self.assertEqual(denied.exception.status_code, 403)

    def add_admin_permissions(self, actor):
        role = self.session.query(Rol).filter(Rol.nombre == "administrador").first()
        if role is None:
            role = Rol(nombre="administrador", estado="activo")
            self.session.add(role)
            self.session.flush()
        actor["id_rol"] = role.id_rol
        self.session.commit()


if __name__ == "__main__":
    unittest.main()
