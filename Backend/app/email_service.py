import os
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr


class EmailConfigurationError(RuntimeError):
    pass


@dataclass(frozen=True)
class SMTPSettings:
    host: str
    port: int
    from_email: str
    username: str
    password: str
    use_tls: bool


def get_frontend_base_url() -> str:
    environment = os.getenv("ENVIRONMENT", "development").strip().casefold()
    frontend_base_url = os.getenv("FRONTEND_BASE_URL", "").strip().rstrip("/")
    if not frontend_base_url and environment != "production":
        frontend_base_url = "http://localhost:5173"
    if not frontend_base_url.startswith(("http://", "https://")):
        raise EmailConfigurationError(
            "FRONTEND_BASE_URL debe ser una URL HTTP o HTTPS válida."
        )
    if environment == "production" and not frontend_base_url.startswith("https://"):
        raise EmailConfigurationError(
            "FRONTEND_BASE_URL debe usar HTTPS en producción."
        )
    return frontend_base_url


def get_smtp_settings() -> SMTPSettings:
    host = os.getenv("SMTP_HOST", "").strip()
    from_email = os.getenv("SMTP_FROM_EMAIL", "").strip()
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    tls_value = os.getenv("SMTP_USE_TLS", "true").strip().casefold()

    if not host or not from_email:
        raise EmailConfigurationError(
            "SMTP_HOST y SMTP_FROM_EMAIL deben configurarse para recuperar contraseñas."
        )
    if bool(username) != bool(password):
        raise EmailConfigurationError(
            "SMTP_USERNAME y SMTP_PASSWORD deben configurarse juntos."
        )
    if tls_value not in {"true", "false", "1", "0", "yes", "no"}:
        raise EmailConfigurationError("SMTP_USE_TLS debe ser true o false.")
    use_tls = tls_value in {"true", "1", "yes"}
    if os.getenv("ENVIRONMENT", "development").strip().casefold() == "production" and not use_tls:
        raise EmailConfigurationError("SMTP_USE_TLS debe estar habilitado en producción.")

    try:
        port = int(os.getenv("SMTP_PORT", "587").strip())
    except ValueError as error:
        raise EmailConfigurationError("SMTP_PORT debe ser un puerto válido.") from error
    if not 1 <= port <= 65535:
        raise EmailConfigurationError("SMTP_PORT debe ser un puerto válido.")

    return SMTPSettings(
        host=host,
        port=port,
        from_email=from_email,
        username=username,
        password=password,
        use_tls=use_tls,
    )


def send_password_recovery_email(
    settings: SMTPSettings,
    recipient: str,
    reset_link: str,
) -> None:
    message = EmailMessage()
    message["Subject"] = "Recupera tu contraseña de CloudWare"
    message["From"] = formataddr(("CloudWare", settings.from_email))
    message["To"] = recipient
    message.set_content(
        "Recibimos una solicitud para cambiar la contraseña de tu cuenta CloudWare.\n\n"
        f"Usa este enlace en los próximos 30 minutos:\n{reset_link}\n\n"
        "Si no solicitaste este cambio, puedes ignorar este mensaje."
    )
    message.add_alternative(
        f"""<!doctype html>
<html lang="es">
  <body style="font-family:Arial,sans-serif;color:#182230">
    <h2>Recupera tu contraseña</h2>
    <p>Recibimos una solicitud para cambiar la contraseña de tu cuenta CloudWare.</p>
    <p><a href="{reset_link}" style="display:inline-block;padding:12px 18px;background:#1d4ed8;color:#fff;text-decoration:none;border-radius:8px">Crear nueva contraseña</a></p>
    <p>Este enlace vence en 30 minutos.</p>
    <p>Si no solicitaste este cambio, puedes ignorar este mensaje.</p>
  </body>
</html>
""",
        subtype="html",
    )

    with smtplib.SMTP(settings.host, settings.port, timeout=15) as server:
        if settings.use_tls:
            server.starttls(context=ssl.create_default_context())
        if settings.username:
            server.login(settings.username, settings.password)
        server.send_message(message)
