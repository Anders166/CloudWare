import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import AuthLayout from "../components/auth/AuthLayout";
import FormField from "../components/auth/FormField";
import PasswordField from "../components/auth/PasswordField";
import RegisterModal from "../components/auth/RegisterModal";
import useAuth from "../context/useAuth";
import { validateEmail, validatePassword } from "../utils/authValidation";

const Login = () => {
  const [isRegisterOpen, setIsRegisterOpen] = useState(false);
  const [values, setValues] = useState({ email: "", password: "", rememberMe: false });
  const [touched, setTouched] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const { login, sessionError } = useAuth();
  const [notice, setNotice] = useState(() => {
    if (location.state?.registered) {
      return { type: "success", text: "Tu cuenta fue creada. Inicia sesión para continuar." };
    }
    if (location.state?.sessionError) {
      return { type: "error", text: location.state.sessionError };
    }
    return null;
  });
  const visibleNotice = notice || (
    sessionError && !location.state?.registered
      ? { type: "error", text: sessionError }
      : null
  );

  const errors = {
    email: validateEmail(values.email),
    password: validatePassword(values.password),
  };

  const updateValue = (event) => {
    const { name, value, checked, type } = event.target;
    setValues((current) => ({ ...current, [name]: type === "checkbox" ? checked : value }));
    if (type !== "checkbox") {
      setTouched((current) => ({ ...current, [name]: true }));
    }
    setNotice(null);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setTouched({ email: true, password: true });
    if (errors.email || errors.password) return;

    setSubmitting(true);
    setNotice(null);
    try {
      await login({ email: values.email.trim(), password: values.password }, values.rememberMe);
      const returnTo = location.state?.from?.pathname || "/cuenta";
      navigate(returnTo, { replace: true });
    } catch (error) {
      setNotice({ type: "error", text: error.message });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout
      eyebrow="Bienvenido de nuevo"
      title="Iniciar sesión"
      description="Accede con tu correo y contraseña para continuar."
      footer={(
        <p className="mt-6 text-center text-sm text-slate-600">
          ¿Aún no tienes cuenta?{" "}
          <button
            type="button"
            onClick={() => setIsRegisterOpen(true)}
            className="font-bold text-brand-700 hover:text-brand-950"
          >
            Crear una cuenta
          </button>
        </p>
      )}
    >
      {visibleNotice && (
        <div className={`mb-5 rounded-xl border px-4 py-3 text-sm ${visibleNotice.type === "success" ? "border-emerald-200 bg-emerald-50 text-emerald-800" : "border-red-200 bg-red-50 text-red-700"}`} role={visibleNotice.type === "success" ? "status" : "alert"}>
          {visibleNotice.text}
        </div>
      )}
      <form className="space-y-5" onSubmit={handleSubmit} noValidate>
        <FormField
          id="email"
          name="email"
          label="Correo electrónico"
          type="email"
          autoComplete="email"
          minLength={3}
          maxLength={150}
          placeholder="nombre@ejemplo.com"
          value={values.email}
          onChange={updateValue}
          onBlur={() => setTouched((current) => ({ ...current, email: true }))}
          error={touched.email ? errors.email : ""}
          valid={touched.email && !errors.email}
          required
        />
        <PasswordField
          id="password"
          name="password"
          label="Contraseña"
          autoComplete="current-password"
          placeholder="Escribe tu contraseña"
          value={values.password}
          onChange={updateValue}
          onBlur={() => setTouched((current) => ({ ...current, password: true }))}
          error={touched.password ? errors.password : ""}
          valid={touched.password && !errors.password}
          minLength={8}
          maxLength={72}
          required
        />

        <div className="flex flex-col gap-3 text-sm sm:flex-row sm:items-center sm:justify-between">
          <label className="inline-flex cursor-pointer items-center gap-2 text-slate-600">
            <input
              type="checkbox"
              name="rememberMe"
              checked={values.rememberMe}
              onChange={updateValue}
              className="h-4 w-4 rounded border-slate-300 accent-brand-700"
            />
            No cerrar sesión
          </label>
          <Link to="/recuperar-contrasena" className="font-semibold text-brand-700 hover:text-brand-950">
            ¿Olvidaste tu contraseña?
          </Link>
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="flex w-full items-center justify-center rounded-xl bg-brand-700 px-5 py-3.5 text-sm font-bold text-white shadow-sm transition hover:bg-brand-900 disabled:cursor-wait disabled:opacity-60"
        >
          {submitting ? "Verificando..." : "Iniciar sesión"}
        </button>
      </form>
      <RegisterModal
        isOpen={isRegisterOpen}
        onClose={() => setIsRegisterOpen(false)}
        onRegistered={() => {
          setIsRegisterOpen(false);
          setNotice({ type: "success", text: "Tu cuenta fue creada. Inicia sesión para continuar." });
        }}
      />
    </AuthLayout>
  );
};

export default Login;
