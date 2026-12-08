import re
from unicodedata import category


EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
PHONE_PATTERN = re.compile(r"^\+?[0-9][0-9\s().-]*[0-9]$")


def validate_name(value: str) -> str:
    normalized = value.strip()
    if not 2 <= len(normalized) <= 100:
        raise ValueError("El nombre debe tener entre 2 y 100 caracteres.")
    parts = re.split(r"[ '\u2019-]", normalized)
    if any(not part or not part.isalpha() for part in parts):
        raise ValueError("Usa solo letras, espacios, apóstrofos o guiones en los nombres.")
    return normalized


def validate_document_number(value: str) -> str:
    normalized = value.strip()
    if not 5 <= len(normalized) <= 30:
        raise ValueError("El documento debe tener entre 5 y 30 caracteres.")
    parts = re.split(r"[ .-]", normalized)
    if any(not part or not part.isalnum() for part in parts):
        raise ValueError("El número de documento contiene caracteres no permitidos.")
    return normalized


def validate_phone(value: str) -> str:
    normalized = value.strip()
    if len(normalized) > 30:
        raise ValueError("El teléfono no puede superar 30 caracteres.")
    if not PHONE_PATTERN.fullmatch(normalized):
        raise ValueError("Ingresa un número telefónico válido.")
    if normalized.count("(") != normalized.count(")"):
        raise ValueError("Verifica los paréntesis del número telefónico.")
    digits = re.sub(r"\D", "", normalized)
    if not 7 <= len(digits) <= 15:
        raise ValueError("El teléfono debe contener entre 7 y 15 dígitos.")
    return normalized


def validate_address(value: str) -> str:
    normalized = value.strip()
    if not 1 <= len(normalized) <= 200:
        raise ValueError("La dirección debe tener entre 1 y 200 caracteres.")
    if not all(character.isalnum() or character in " \t#.,'’°ºª/-" for character in normalized):
        raise ValueError("La dirección contiene caracteres no permitidos.")
    return normalized


def validate_email(value: str) -> str:
    normalized = value.strip().lower()
    if len(normalized) > 150:
        raise ValueError("El correo no puede superar 150 caracteres.")
    if not EMAIL_PATTERN.fullmatch(normalized):
        raise ValueError("Ingresa un correo electrónico válido.")
    return normalized


def validate_password(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("La contraseña no puede superar 72 bytes.")
    requirements = (
        (len(value) >= 10, "La contraseña debe tener al menos 10 caracteres."),
        (any(character.isupper() for character in value), "La contraseña debe incluir una mayúscula."),
        (any(character.islower() for character in value), "La contraseña debe incluir una minúscula."),
        (any(character in "0123456789" for character in value), "La contraseña debe incluir un número."),
        (
            any(category(character)[0] in {"P", "S"} for character in value),
            "La contraseña debe incluir un carácter especial.",
        ),
    )
    for passed, message in requirements:
        if not passed:
            raise ValueError(message)
    return value
