import { useState } from "react";
import { Link } from "react-router-dom";
import AuthLayout from "../components/auth/AuthLayout";
import FormField from "../components/auth/FormField";
import { resetPassword } from "../services/authService";
import { validateRegistrationPassword } from "../utils/authValidation";

const ResetPassword = () => {
  const token = new URLSearchParams(window.location.hash.slice(1)).get("token") || "";
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [touched, setTouched] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(null);
  const passwordError = validateRegistrationPassword(password, "", "");
  const confirmationError = confirmation && confirmation !== password
    ? "Las contraseñas no coinciden."
    : !confirmation && touched ? "Confirma la nueva contraseña." : "";

  const handleSubmit = async (event) => {
    event.preventDefault();
    setTouched(true);
    if (!token) {
      setFeedback({ type: "error", message: "El enlace de recuperación no es válido." });
      return;
    }
    if (passwordError || !confirmation || confirmation !== password) return;

    setSubmitting(true);
    setFeedback(null);
    try {
      const result = await resetPassword(token, password);
      setFeedback({ type: "success", message: result.message });
      setPassword("");
      setConfirmation("");
    } catch (error) {
      setFeedback({ type: "error", message: error.message });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout
      eyebrow="Seguridad de la cuenta"
      title="Crear nueva contraseña"
      description="Elige una contraseña segura para volver a acceder a tu cuenta."
      footer={(
        <p className="mt-6 text-center text-sm text-slate-600">
          <Link to="/login" className="font-bold text-brand-700 hover:text-brand-950">Volver a iniciar sesión</Link>
        </p>
      )}
    >
      {feedback && (
        <div
          className={`mb-5 rounded-xl border px-4 py-3 text-sm ${feedback.type === "success" ? "border-emerald-200 bg-emerald-50 text-emerald-800" : "border-red-200 bg-red-50 text-red-700"}`}
          role={feedback.type === "success" ? "status" : "alert"}
          aria-live="polite"
        >
          {feedback.message}
        </div>
      )}

      <form className="space-y-5" onSubmit={handleSubmit} noValidate>
        <FormField
          id="new-password"
          name="password"
          label="Nueva contraseña"
          type="password"
          autoComplete="new-password"
          minLength={10}
          maxLength={72}
          value={password}
          onChange={(event) => {
            setPassword(event.target.value);
            setTouched(true);
          }}
          onBlur={() => setTouched(true)}
          error={touched ? passwordError : ""}
          hint="Usa al menos 10 caracteres, mayúsculas, minúsculas, un número y un símbolo."
          required
        />
        <FormField
          id="confirm-password"
          name="confirmation"
          label="Confirmar contraseña"
          type="password"
          autoComplete="new-password"
          minLength={10}
          maxLength={72}
          value={confirmation}
          onChange={(event) => {
            setConfirmation(event.target.value);
            setTouched(true);
          }}
          onBlur={() => setTouched(true)}
          error={touched ? confirmationError : ""}
          required
        />
        <button
          type="submit"
          disabled={submitting || feedback?.type === "success"}
          className="flex w-full items-center justify-center rounded-xl bg-brand-700 px-5 py-3.5 text-sm font-bold text-white shadow-sm transition hover:bg-brand-900 disabled:cursor-wait disabled:opacity-60"
        >
          {submitting ? "Actualizando contraseña..." : "Guardar nueva contraseña"}
        </button>
      </form>
    </AuthLayout>
  );
};

export default ResetPassword;
