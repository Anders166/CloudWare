const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function validateEmail(email) {
  const value = email.trim();
  if (!value) return "El correo electrónico es obligatorio.";
  if (value.length > 150) return "El correo no puede superar 150 caracteres.";
  if (!EMAIL_PATTERN.test(value)) return "Ingresa un correo electrónico válido.";
  return "";
}

export function validatePersonName(value, label) {
  const normalized = value.trim();
  if (!normalized) return `${label} son obligatorios.`;
  if (normalized.length < 2) return "Ingresa al menos 2 caracteres.";
  if (normalized.length > 100) return "No puede superar 100 caracteres.";
  if (!/^[\p{L}]+(?:[ '\u2019-][\p{L}]+)*$/u.test(normalized)) {
    return "Usa solo letras, espacios, apóstrofos o guiones.";
  }
  return "";
}

export function validateDocumentNumber(value) {
  const normalized = value.trim();
  if (!normalized) return "El número de documento es obligatorio.";
  if (normalized.length < 5) return "Ingresa al menos 5 caracteres.";
  if (normalized.length > 30) return "No puede superar 30 caracteres.";
  if (!/^[\p{L}\p{N}]+(?:[ .-][\p{L}\p{N}]+)*$/u.test(normalized)) {
    return "Usa solo letras, números, espacios, puntos o guiones.";
  }
  return "";
}

export function validatePhoneNumber(value) {
  const normalized = value.trim();
  if (!normalized) return "El teléfono es obligatorio.";
  if (normalized.length > 30) return "No puede superar 30 caracteres.";
  if (!/^\+?[0-9][0-9\s().-]*[0-9]$/.test(normalized)) {
    return "Ingresa un teléfono válido con números y separadores permitidos.";
  }
  if ((normalized.match(/\(/g) || []).length !== (normalized.match(/\)/g) || []).length) {
    return "Verifica los paréntesis del número telefónico.";
  }

  const digitCount = normalized.replace(/\D/g, "").length;
  if (digitCount < 7 || digitCount > 15) {
    return "El teléfono debe contener entre 7 y 15 dígitos.";
  }
  return "";
}

export function validateAddress(value) {
  const normalized = value.trim();
  if (!normalized) return "La dirección es obligatoria.";
  if (normalized.length > 200) return "No puede superar 200 caracteres.";
  if (!/^[\p{L}\p{N}\s#.,'’°ºª/-]+$/u.test(normalized)) {
    return "La dirección contiene caracteres no permitidos.";
  }
  return "";
}

export function validatePassword(password) {
  if (!password) return "La contraseña es obligatoria.";
  if (password.length < 8) return "Debe tener al menos 8 caracteres.";
  if (password.length > 72 || new TextEncoder().encode(password).length > 72) {
    return "No puede superar 72 bytes.";
  }
  return "";
}

export function getRegistrationPasswordChecks(password, nombres, apellidos) {
  const loweredPassword = password.toLocaleLowerCase();
  const personalTerms = `${nombres} ${apellidos}`
    .toLocaleLowerCase()
    .split(/[^\p{L}\p{N}]+/u)
    .filter((term) => term.length >= 2 && !["de", "la", "las", "los", "del"].includes(term));

  return [
    { label: "Al menos 10 caracteres", valid: Array.from(password).length >= 10 },
    { label: "Una letra mayúscula", valid: /\p{Lu}/u.test(password) },
    { label: "Una letra minúscula", valid: /\p{Ll}/u.test(password) },
    { label: "Un número", valid: /[0-9]/.test(password) },
    { label: "Un carácter especial", valid: /[\p{P}\p{S}]/u.test(password) },
    {
      label: "No contiene tu nombre ni apellido",
      valid: password.length > 0 && !personalTerms.some((term) => loweredPassword.includes(term)),
    },
    {
      label: "Máximo 72 bytes",
      valid: password.length > 0 && new TextEncoder().encode(password).length <= 72,
    },
  ];
}

export function validateRegistrationPassword(password, nombres, apellidos) {
  if (!password) return "La contraseña es obligatoria.";
  const failedCheck = getRegistrationPasswordChecks(password, nombres, apellidos).find((check) => !check.valid);
  if (!failedCheck) return "";
  if (failedCheck.label === "Máximo 72 bytes") return "La contraseña no puede superar 72 bytes.";

  const messages = {
    "Al menos 10 caracteres": "Debe tener al menos 10 caracteres.",
    "Una letra mayúscula": "Debe incluir una letra mayúscula.",
    "Una letra minúscula": "Debe incluir una letra minúscula.",
    "Un número": "Debe incluir un número.",
    "Un carácter especial": "Debe incluir un carácter especial.",
    "No contiene tu nombre ni apellido": "No debe incluir tu nombre ni apellido.",
  };
  return messages[failedCheck.label];
}
