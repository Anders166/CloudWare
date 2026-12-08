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
    generate_integrity_signature,
    verify_wompi_event_signature,
    wompi_webhook,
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
                "WOMPI_ENVIRONMENT": "test",
                "WOMPI_PUBLIC_KEY": "pub_test_example",
                "WOMPI_PRIVATE_KEY": "prv_test_example",
                "WOMPI_INTEGRITY_SECRET": "test_integrity_example",
                "WOMPI_EVENTS_SECRET": "test_events_example",
                "FRONTEND_BASE_URL": "http://localhost:5173",
            },
        )
        self.environment.start()

    def tearDown(self):
        self.environment.stop()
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

    def test_integrity_signature_uses_sha256_over_reference_amount_currency_and_secret(self):
        self.assertEqual(
            generate_integrity_signature(
                "sk8-438k4-xmxm392-sn2m",
                2490000,
                "COP",
                "test-integrity-fixture",
            ),
            "4c4ac323b4a428a62395489bda0ef107a9dfb2dd2afe640be6d8616f67e41b70",
        )

    def test_event_checksum_uses_signed_properties_timestamp_and_secret(self):
        event_body = {
            "data": {
                "transaction": {
                    "id": "1234-1610641025-49201",
                    "status": "APPROVED",
                    "amount_in_cents": 4490000,
                }
            },
            "signature": {
                "properties": [
                    "transaction.id",
                    "transaction.status",
                    "transaction.amount_in_cents",
                ],
                "checksum": "A440946EB6A833124BB609336B578FF9A12E40DA837D7182A71EB5284A98A0BF",
            },
            "timestamp": 1530291411,
        }

        self.assertTrue(
            verify_wompi_event_signature(
                event_body,
                events_secret="events-secret-fixture",
            )
        )

    def test_checkout_uses_catalog_price_and_creates_signed_sandbox_url(self):
        product = self.create_product()

        result = create_payment_checkout(
            self.create_payload("product", product.id_producto, quantity=2),
            self.session,
        )

        self.assertEqual(result["amount_in_cents"], 25000000)
        self.assertEqual(result["currency"], "COP")
        self.assertEqual(result["status"], "pendiente")
        query = parse_qs(urlparse(result["checkout_url"]).query)
        self.assertEqual(query["public-key"], ["pub_test_example"])
        self.assertEqual(query["amount-in-cents"], ["25000000"])
        self.assertEqual(query["currency"], ["COP"])
        self.assertEqual(query["customer-data:email"], ["ana@example.com"])
        self.assertEqual(query["customer-data:phone-number"], ["3001234567"])
        self.assertEqual(query["customer-data:phone-number-prefix"], ["+57"])
        self.assertIn("signature:integrity", query)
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
            "status": "APPROVED",
            "amount_in_cents": order.amount_in_cents,
            "currency": order.currency,
        }
        signed_values = (
            f"{transaction['id']}{transaction['status']}"
            f"{transaction['amount_in_cents']}"
        )
        checksum = hashlib.sha256(
            f"{signed_values}{timestamp}test_events_example".encode("utf-8")
        ).hexdigest()
        event_body = {
            "event": "transaction.updated",
            "data": {"transaction": transaction},
            "environment": "test",
            "signature": {
                "properties": [
                    "transaction.id",
                    "transaction.status",
                    "transaction.amount_in_cents",
                ],
                "checksum": checksum.upper(),
            },
            "timestamp": timestamp,
        }

        response = wompi_webhook(event_body, checksum.upper(), self.session)
        self.session.refresh(product)
        self.session.refresh(order)
        self.assertTrue(response["matched"])
        self.assertEqual(order.status, "aprobada")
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

    def test_invalid_webhook_checksum_is_rejected(self):
        timestamp = 1765140000
        event_body = {
            "event": "transaction.updated",
            "data": {
                "transaction": {
                    "id": "test-transaction-123",
                    "status": "APPROVED",
                    "amount_in_cents": 12500000,
                }
            },
            "environment": "test",
            "signature": {
                "properties": [
                    "transaction.id",
                    "transaction.status",
                    "transaction.amount_in_cents",
                ],
                "checksum": "0" * 64,
            },
            "timestamp": timestamp,
        }
        with self.assertRaises(HTTPException) as invalid_signature:
            wompi_webhook(event_body, None, self.session)
        self.assertEqual(invalid_signature.exception.status_code, 401)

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
            "status": "APPROVED",
            "amount_in_cents": 1,
            "currency": "COP",
        }
        with self.assertRaises(HTTPException) as amount_mismatch:
            apply_transaction_update(self.session, order, transaction)
        self.assertEqual(amount_mismatch.exception.status_code, 409)


if __name__ == "__main__":
    unittest.main()
