import hashlib
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.auth import hash_password, verify_password
from app.database import Base
from app.email_service import (
    EmailConfigurationError,
    SMTPSettings,
    get_smtp_settings,
)
from app.models import PasswordResetToken, Rol, Usuario
from app.routes.auth import (
    PasswordRecoveryRequest,
    PasswordResetRequest,
    recover_password,
    reset_password,
)


class PasswordRecoveryTests(unittest.TestCase):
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
            password=hash_password("Clave!Inicial2026"),
            estado="activo",
        )
        self.session.add(self.user)
        self.session.commit()
        self.smtp_settings = SMTPSettings(
            host="smtp.example.com",
            port=587,
            from_email="support@example.com",
            username="smtp-user",
            password="smtp-password",
            use_tls=True,
        )
        self.frontend_base_url = patch(
            "app.routes.auth.get_frontend_base_url",
            return_value="https://cloudware.example.com",
        )
        self.frontend_base_url.start()
        self.addCleanup(self.frontend_base_url.stop)
        self.recovery_mode = patch.dict(
            os.environ,
            {"PASSWORD_RECOVERY_SIMULATOR": "false"},
            clear=False,
        )
        self.recovery_mode.start()
        self.addCleanup(self.recovery_mode.stop)

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_smtp_port_accepts_numeric_gmail_configuration(self):
        with patch.dict(
            os.environ,
            {
                "SMTP_HOST": "smtp.gmail.com",
                "SMTP_PORT": "587",
                "SMTP_FROM_EMAIL": "cloudware@example.com",
                "SMTP_USERNAME": "cloudware@example.com",
                "SMTP_PASSWORD": "test-password",
                "SMTP_USE_TLS": "true",
                "ENVIRONMENT": "production",
            },
            clear=False,
        ):
            settings = get_smtp_settings()

        self.assertEqual(settings.port, 587)
        self.assertTrue(settings.use_tls)

    @patch("app.routes.auth.get_smtp_settings")
    def test_recovery_logs_configuration_cause_without_exposing_it_to_user(
        self,
        get_smtp_settings,
    ):
        configuration_error = "SMTP_PORT debe ser un puerto válido."
        get_smtp_settings.side_effect = EmailConfigurationError(configuration_error)

        with self.assertLogs("app.routes.auth", level="WARNING") as captured_logs:
            with self.assertRaises(HTTPException) as error:
                recover_password(
                    PasswordRecoveryRequest(email=self.user.email),
                    self.session,
                )

        self.assertEqual(error.exception.status_code, 503)
        self.assertEqual(
            error.exception.detail,
            "El servicio de recuperación no está configurado.",
        )
        self.assertIn(configuration_error, captured_logs.output[0])

    @patch("app.routes.auth.send_password_recovery_email")
    @patch("app.routes.auth.get_smtp_settings")
    def test_recovery_sends_link_and_stores_only_token_hash(
        self,
        get_smtp_settings,
        send_password_recovery_email,
    ):
        get_smtp_settings.return_value = self.smtp_settings

        result = recover_password(
            PasswordRecoveryRequest(email=self.user.email),
            self.session,
        )

        self.assertIn("Si el correo corresponde", result["message"])
        send_password_recovery_email.assert_called_once()
        recipient, reset_link = send_password_recovery_email.call_args.args[1:]
        self.assertEqual(recipient, self.user.email)
        raw_token = parse_qs(urlparse(reset_link).fragment)["token"][0]
        stored_token = self.session.query(PasswordResetToken).one()
        self.assertEqual(
            stored_token.token_hash,
            hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
        )
        self.assertNotEqual(stored_token.token_hash, raw_token)
        self.assertTrue(reset_link.startswith("https://cloudware.example.com/"))

    @patch("app.routes.auth.get_smtp_settings")
    def test_recovery_simulator_returns_reset_link_without_smtp(
        self,
        get_smtp_settings,
    ):
        with patch.dict(
            os.environ,
            {"PASSWORD_RECOVERY_SIMULATOR": "true"},
            clear=False,
        ):
            result = recover_password(
                PasswordRecoveryRequest(email=self.user.email),
                self.session,
            )

        self.assertTrue(result["simulated"])
        self.assertIn("/restablecer-contrasena#token=", result["reset_link"])
        get_smtp_settings.assert_not_called()
        stored_token = self.session.query(PasswordResetToken).one()
        self.assertIsNone(stored_token.used_at)

    @patch("app.routes.auth.send_password_recovery_email")
    @patch("app.routes.auth.get_smtp_settings")
    def test_recovery_requests_are_throttled_for_one_minute(
        self,
        get_smtp_settings,
        send_password_recovery_email,
    ):
        get_smtp_settings.return_value = self.smtp_settings
        request = PasswordRecoveryRequest(email=self.user.email)

        recover_password(request, self.session)
        recover_password(request, self.session)

        send_password_recovery_email.assert_called_once()
        self.assertEqual(self.session.query(PasswordResetToken).count(), 1)

    @patch("app.routes.auth.send_password_recovery_email")
    @patch("app.routes.auth.get_smtp_settings")
    def test_unknown_email_returns_same_response_without_sending(
        self,
        get_smtp_settings,
        send_password_recovery_email,
    ):
        get_smtp_settings.return_value = self.smtp_settings

        result = recover_password(
            PasswordRecoveryRequest(email="unknown@example.com"),
            self.session,
        )

        self.assertIn("Si el correo corresponde", result["message"])
        send_password_recovery_email.assert_not_called()
        self.assertEqual(self.session.query(PasswordResetToken).count(), 0)

    @patch("app.routes.auth.send_password_recovery_email")
    @patch("app.routes.auth.get_smtp_settings")
    def test_reset_changes_password_and_token_can_only_be_used_once(
        self,
        get_smtp_settings,
        send_password_recovery_email,
    ):
        get_smtp_settings.return_value = self.smtp_settings
        recover_password(
            PasswordRecoveryRequest(email=self.user.email),
            self.session,
        )
        reset_link = send_password_recovery_email.call_args.args[2]
        raw_token = parse_qs(urlparse(reset_link).fragment)["token"][0]
        request = PasswordResetRequest(
            token=raw_token,
            password="Nueva!Clave2026",
        )

        result = reset_password(request, self.session)

        self.assertEqual(result["message"], "La contraseña se actualizó correctamente.")
        self.assertTrue(verify_password("Nueva!Clave2026", self.user.password))
        with self.assertRaises(HTTPException) as error:
            reset_password(request, self.session)
        self.assertEqual(error.exception.status_code, 400)

    def test_expired_reset_token_is_rejected(self):
        raw_token = "a" * 43
        self.session.add(
            PasswordResetToken(
                id_usuario=self.user.id_usuario,
                token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
                expires_at=(
                    datetime.now(timezone.utc).replace(tzinfo=None)
                    - timedelta(minutes=1)
                ),
            )
        )
        self.session.commit()

        with self.assertRaises(HTTPException) as error:
            reset_password(
                PasswordResetRequest(
                    token=raw_token,
                    password="Nueva!Clave2026",
                ),
                self.session,
            )
        self.assertEqual(error.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()
