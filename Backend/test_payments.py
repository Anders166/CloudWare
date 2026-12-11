import hashlib
import json
import os
import unittest
from decimal import Decimal
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.database import Base
from app.models import (
    OrderDetail,
    Payment,
    PaymentOrder,
    PaymentTransaction,
    Producto,
    Servicio,
)
from app.routes.payments import (
    PaymentCheckoutRequest,
    apply_transaction_update,
    create_payment_checkout,
    payu_signature,
    verify_payu_integrity,
    load_payu_settings,
)


class PaymentIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _record):
            connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        self.environment = patch.dict(
            os.environ,
            {
                "PAYU_ENVIRONMENT": "test",
                "PAYU_MERCHANT_ID": "123456",
                "PAYU_ACCOUNT_ID": "654321",
                "PAYU_API_KEY": "test-api-key",
                "FRONTEND_BASE_URL": "http://localhost:5173",
                "PAYMENT_SIMULATOR": "false",
                "ENVIRONMENT": "development",
            },
        )
        self.environment.start()
        self.checkout_mock = patch(
            "app.routes.payments.build_payu_checkout",
            return_value={
                "checkout_url": "https://sandbox.checkout.payulatam.com/ppp-web-gateway",
                "checkout_fields": {"referenceCode": "test-reference"},
            },
        )
        self.checkout_mock.start()

    def tearDown(self):
        self.environment.stop()
        self.checkout_mock.stop()
        self.session.close()
        self.engine.dispose()

    def create_product(self, **overrides):
        values = {
            "codigo": "PRD-01",
            "nombre": "Licencia digital",
            "precio": Decimal("125000.00"),
            "moneda": "COP",
            "existencias": 5,
            "estado": "activo",
        }
        values.update(overrides)
        product = Producto(**values)
        self.session.add(product)
        self.session.commit()
        return product

    def create_payload(self, item_type, item_id, quantity=1):
        return PaymentCheckoutRequest.model_validate(
            {
                "full_name": "Ana Prueba",
                "email": "ana@example.com",
                "phone": "+573001234567",
                "request_key": "request_key_123456789",
                "items": [
                    {
                        "item_type": item_type,
                        "item_id": item_id,
                        "quantity": quantity,
                    }
                ],
            }
        )

    def test_checkout_uses_catalog_price_and_creates_sandbox_url(self):
        product = self.create_product()

        result = create_payment_checkout(
            self.create_payload("product", product.id_producto, quantity=2),
            self.session,
        )

        self.assertEqual(result["amount_in_cents"], 25000000)
        self.assertEqual(result["currency"], "COP")
        self.assertEqual(result["status"], "pendiente")
        self.assertEqual(result["checkout_url"], "https://sandbox.checkout.payulatam.com/ppp-web-gateway")
        self.assertEqual(self.session.query(PaymentOrder).count(), 1)
        detail = self.session.query(OrderDetail).one()
        payment = self.session.query(Payment).one()
        self.assertEqual(detail.item_name, "Licencia digital")
        self.assertEqual(detail.line_total_in_cents, 25000000)
        self.assertEqual(payment.status, "pendiente")

    def test_checkout_persists_delivery_location_snapshot(self):
        product = self.create_product()
        payload = PaymentCheckoutRequest.model_validate(
            {
                "full_name": "Ana Prueba",
                "email": "ana@example.com",
                "phone": "+573001234567",
                "address": "Calle 123",
                "city": "Medellín",
                "department": "Antioquia",
                "request_key": "request_key_123456789",
                "items": [{"item_type": "product", "item_id": product.id_producto}],
            }
        )

        create_payment_checkout(payload, self.session)
        order = self.session.query(PaymentOrder).one()

        self.assertEqual(order.direccion_entrega, "Calle 123")
        self.assertEqual(order.ciudad_entrega, "Medellín")
        self.assertEqual(order.departamento_entrega, "Antioquia")
        with self.assertRaises(ValidationError):
            PaymentCheckoutRequest.model_validate(
                {
                    "full_name": "Ana Prueba",
                    "email": "ana@example.com",
                    "phone": "+573001234567",
                    "address": "Calle 123",
                    "request_key": "request_key_987654321",
                    "items": [{"item_type": "product", "item_id": product.id_producto}],
                }
            )

    def test_repeated_checkout_request_returns_same_order(self):
        product = self.create_product()
        payload = self.create_payload("product", product.id_producto)

        first_result = create_payment_checkout(payload, self.session)
        repeated_result = create_payment_checkout(payload, self.session)

        self.assertEqual(repeated_result["reference"], first_result["reference"])
        self.assertEqual(self.session.query(PaymentOrder).count(), 1)

        changed_payload = PaymentCheckoutRequest.model_validate(
            {
                "full_name": "Ana Prueba",
                "email": "ana@example.com",
                "phone": "+573001234567",
                "request_key": "request_key_123456789",
                "items": [
                    {
                        "item_type": "product",
                        "item_id": product.id_producto,
                        "quantity": 2,
                    }
                ],
            }
        )
        with self.assertRaises(HTTPException) as changed_request:
            create_payment_checkout(changed_payload, self.session)
        self.assertEqual(changed_request.exception.status_code, 409)

    def test_order_detail_snapshot_survives_catalog_item_deletion(self):
        product = self.create_product()
        create_payment_checkout(
            self.create_payload("product", product.id_producto),
            self.session,
        )
        detail = self.session.query(OrderDetail).one()

        self.session.delete(product)
        self.session.commit()
        self.session.refresh(detail)

        self.assertIsNone(detail.id_producto)
        self.assertEqual(detail.item_name, "Licencia digital")
        self.assertEqual(detail.item_id_snapshot, product.id_producto)

    def test_client_cannot_supply_price_or_duplicate_catalog_items(self):
        with self.assertRaises(ValidationError):
            PaymentCheckoutRequest.model_validate(
                {
                    "full_name": "Ana Prueba",
                    "email": "ana@example.com",
                    "phone": "+573001234567",
                    "request_key": "request_key_123456789",
                    "items": [
                        {
                            "item_type": "product",
                            "item_id": 1,
                            "quantity": 1,
                            "unit_price_in_cents": 1,
                        }
                    ],
                }
            )

        with self.assertRaises(ValidationError):
            PaymentCheckoutRequest.model_validate(
                {
                    "full_name": "Ana Prueba",
                    "email": "ana@example.com",
                    "phone": "+573001234567",
                    "request_key": "request_key_123456789",
                    "items": [
                        {"item_type": "product", "item_id": 1},
                        {"item_type": "product", "item_id": 1},
                    ],
                }
            )

    def test_simulator_checkout_and_approved_payment(self):
        product = self.create_product()
        with patch.dict(
            os.environ,
            {"PAYMENT_SIMULATOR": "true", "ENVIRONMENT": "development", "FRONTEND_BASE_URL": "http://127.0.0.1:5173"},
        ):
            result = create_payment_checkout(
                self.create_payload("product", product.id_producto),
                self.session,
            )
            self.assertIn("/pago/simular?reference=", result["checkout_url"])
            order = self.session.query(PaymentOrder).one()
            payment = apply_transaction_update(
                self.session,
                order,
                {
                    "id": f"sim-{order.reference}-aprobada",
                    "reference": order.reference,
                    "amount_in_cents": order.amount_in_cents,
                    "currency": "COP",
                    "status": "4",
                },
            )
            self.session.refresh(product)
            self.assertEqual(payment.status, "aprobada")
            self.assertEqual(product.existencias, 4)

    def test_checkout_rejects_unavailable_unpriced_and_non_cop_items(self):
        product = self.create_product(existencias=0)
        with self.assertRaises(HTTPException) as unavailable:
            create_payment_checkout(
                self.create_payload("product", product.id_producto),
                self.session,
            )
        self.assertEqual(unavailable.exception.status_code, 409)

        service = Servicio(
            codigo="SVC-QUOTE",
            nombre="Asesoría",
            precio_base=None,
            moneda="COP",
            estado="activo",
        )
        self.session.add(service)
        self.session.commit()
        with self.assertRaises(HTTPException) as unpriced:
            create_payment_checkout(
                self.create_payload("service", service.id_servicio),
                self.session,
            )
        self.assertEqual(unpriced.exception.status_code, 409)

        available_product = self.create_product(
            codigo="PRD-USD",
            nombre="Producto USD",
            moneda="USD",
        )
        with self.assertRaises(HTTPException) as unsupported_currency:
            create_payment_checkout(
                self.create_payload("product", available_product.id_producto),
                self.session,
            )
        self.assertEqual(unsupported_currency.exception.status_code, 409)

    def test_valid_webhook_updates_payment_and_decrements_stock_once(self):
        product = self.create_product()
        order = PaymentOrder(
            reference="cw_012345678901234567890123456789",
            idempotency_key="order_key_123456789",
            request_fingerprint="a" * 64,
            amount_in_cents=12500000,
            currency="COP",
            status="pendiente",
            customer_name="Ana Prueba",
            customer_email="ana@example.com",
            customer_phone="+573001234567",
            items_json=json.dumps(
                [
                    {
                        "item_type": "product",
                        "item_id": product.id_producto,
                        "quantity": 2,
                    }
                ]
            ),
            environment="test",
        )
        self.session.add(order)
        self.session.commit()
        timestamp = 1765140000
        transaction = {
            "id": "test-transaction-123",
            "reference": order.reference,
            "status": "4",
            "amount_in_cents": order.amount_in_cents,
            "currency": order.currency,
        }
        updated_order = apply_transaction_update(self.session, order, transaction)
        self.session.refresh(product)
        self.session.refresh(order)
        self.assertEqual(order.status, "aprobada")
        self.assertEqual(updated_order.reference, order.reference)
        self.assertEqual(product.existencias, 3)
        self.assertTrue(order.inventory_applied)
        payment = self.session.query(Payment).one()
        transaction_record = self.session.query(PaymentTransaction).one()
        self.assertEqual(payment.status, "aprobada")
        self.assertEqual(transaction_record.provider_transaction_id, "test-transaction-123")
        self.assertEqual(transaction_record.status, "aprobada")

        apply_transaction_update(self.session, order, transaction)
        self.session.refresh(product)
        self.assertEqual(self.session.query(Payment).count(), 1)
        self.assertEqual(self.session.query(PaymentTransaction).count(), 1)
        self.assertEqual(product.existencias, 3)

    def test_payu_integrity_signature_is_verified(self):
        settings = load_payu_settings(require={"merchant_id", "api_key"})
        signature = payu_signature(
            "test-api-key", "123456", "cw_integrity_reference",
            "125000.00", "COP", "4",
        )
        self.assertTrue(
            verify_payu_integrity(
                settings, "cw_integrity_reference", "125000.00",
                "COP", "4", signature,
            )
        )
        self.assertFalse(
            verify_payu_integrity(
                settings, "cw_integrity_reference", "125001.00",
                "COP", "4", signature,
            )
        )

    def test_approved_payment_requires_matching_amount_and_reference(self):
        order = PaymentOrder(
            reference="cw_012345678901234567890123456789",
            idempotency_key="order_key_123456789",
            request_fingerprint="a" * 64,
            amount_in_cents=12500000,
            currency="COP",
            status="pendiente",
            customer_name="Ana Prueba",
            customer_email="ana@example.com",
            customer_phone="+573001234567",
            items_json="[]",
            environment="test",
        )
        self.session.add(order)
        self.session.commit()

        transaction = {
            "id": "test-transaction-123",
            "reference": order.reference,
            "status": "4",
            "amount_in_cents": 1,
            "currency": "COP",
        }
        with self.assertRaises(HTTPException) as amount_mismatch:
            apply_transaction_update(self.session, order, transaction)
        self.assertEqual(amount_mismatch.exception.status_code, 409)


if __name__ == "__main__":
    unittest.main()
