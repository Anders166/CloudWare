import { useState } from "react";
import { Link } from "react-router-dom";
import AuthLayout from "../components/auth/AuthLayout";
import FormField from "../components/auth/FormField";
import { requestPasswordRecovery } from "../services/authService";
import { validateEmail } from "../utils/authValidation";

const RecoverPassword = () => {
  const [email, setEmail] = useState("");
  const [touched, setTouched] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(null);
  const emailError = validateEmail(email);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setTouched(true);
    if (emailError) return;

    setSubmitting(true);
    setFeedback(null);
    try {
      const result = await requestPasswordRecovery(email.trim());
      setFeedback({
        type: "success",
        message: result.message || "Si el correo corresponde a una cuenta, recibirás instrucciones para recuperar tu contraseña.",
        resetLink: result.reset_link || "",
      });
    } catch (error) {
      setFeedback({ type: "error", message: error.message });
    } finally {
      setSubmitting(false);
    }
  };

  const handleEmailChange = (event) => {
    setEmail(event.target.value);
    setTouched(true);
    setFeedback(null);
  };

  return (
    <AuthLayout
      eyebrow="Recuperación de cuenta"
      title="Recuperar contraseña"
      description="Ingresa el correo asociado a tu cuenta para solicitar instrucciones de recuperación."
      footer={(
        <p className="mt-6 text-center text-sm text-slate-600">
          ¿Ya recordaste tu contraseña?{" "}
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
          {feedback.resetLink && (
            <a
              className="mt-3 block font-bold underline"
              href={feedback.resetLink}
            >
              Abrir enlace de recuperación de prueba
            </a>
          )}
        </div>
      )}

      <form className="space-y-5" onSubmit={handleSubmit} noValidate>
        <FormField
          id="recovery-email"
          name="email"
          label="Correo electrónico"
          type="email"
          autoComplete="email"
          minLength={3}
          maxLength={150}
          placeholder="nombre@ejemplo.com"
          value={email}
          onChange={handleEmailChange}
          onBlur={() => setTouched(true)}
          error={touched ? emailError : ""}
          valid={touched && !emailError}
          required
        />
        <button
          type="submit"
          disabled={submitting}
          className="flex w-full items-center justify-center rounded-xl bg-brand-700 px-5 py-3.5 text-sm font-bold text-white shadow-sm transition hover:bg-brand-900 disabled:cursor-wait disabled:opacity-60"
        >
          {submitting ? "Enviando solicitud..." : "Recuperar contraseña"}
        </button>
      </form>
    </AuthLayout>
  );
};

export default RecoverPassword;
