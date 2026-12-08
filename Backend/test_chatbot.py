import json
import unittest
from decimal import Decimal

from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import PaymentOrder, Producto, Rol, Usuario
from app.routes.chatbot import ChatQuestion, answer_question, list_faqs


class ChatbotEndpointTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        role = Rol(nombre="cliente", estado="activo")
        self.session.add(role)
        self.session.flush()
        self.user = Usuario(
            id_rol=role.id_rol,
            nombres="Ana",
            apellidos="Prueba",
            tipo_documento="CC",
            numero_documento="12345678",
            email="ana@example.com",
            password="hashed-password",
            estado="activo",
        )
        self.session.add(self.user)
        self.session.add(
            Producto(
                codigo="LIC-01",
                nombre="Licencia Cloud",
                descripcion="Licencia de gestión en la nube",
                categoria="Software",
                precio=Decimal("25000"),
                moneda="COP",
                existencias=4,
                estado="activo",
            )
        )
        self.session.commit()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_question_uses_active_catalog_and_returns_detail_link(self):
        result = answer_question("¿Cuánto cuesta la Licencia Cloud?", self.session)

        self.assertIn("Licencia Cloud", result["text"])
        self.assertIn("$25,000 COP", result["text"])
        self.assertEqual(result["links"][0]["to"], "/productos/1")

    def test_order_query_requires_authentication_and_only_returns_own_orders(self):
        own_order = self.create_order("cw_customer_order_0001", self.user.id_usuario)
        self.create_order("cw_other_order_00001", None, email="guest@example.com")

        anonymous_result = answer_question(
            "Quiero consultar el estado de mi pedido", self.session
        )
        authenticated_result = answer_question(
            "Quiero consultar el estado de mi pedido",
            self.session,
            {"id_usuario": self.user.id_usuario},
        )

        self.assertIn("Inicia sesión", anonymous_result["text"])
        self.assertIn(own_order.reference, authenticated_result["text"])
        self.assertNotIn("cw_other_order_00001", authenticated_result["text"])

    def test_question_validation_rejects_empty_or_oversized_input(self):
        with self.assertRaises(ValidationError):
            ChatQuestion(question="  ")
        with self.assertRaises(ValidationError):
            ChatQuestion(question="x" * 501)

    def test_faq_endpoint_exposes_public_questions(self):
        result = list_faqs()

        self.assertGreaterEqual(len(result["items"]), 4)
        self.assertTrue(all(item["question"] and item["answer"] for item in result["items"]))

    def create_order(self, reference, user_id, email="ana@example.com"):
        order = PaymentOrder(
            reference=reference,
            id_usuario=user_id,
            idempotency_key=f"idempotency-{reference}",
            request_fingerprint="fingerprint",
            amount_in_cents=250000,
            currency="COP",
            status="pendiente",
            order_status="recibido",
            customer_name="Ana Prueba",
            customer_email=email,
            customer_phone="3001234567",
            items_json=json.dumps([]),
            environment="test",
        )
        self.session.add(order)
        self.session.commit()
        return order


if __name__ == "__main__":
    unittest.main()
