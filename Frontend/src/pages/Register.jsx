import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AuthLayout from "../components/auth/AuthLayout";
import FormField from "../components/auth/FormField";
import PasswordField from "../components/auth/PasswordField";
import { registerAccount } from "../services/authService";
import {
  getRegistrationPasswordChecks,
  validateAddress,
  validateDocumentNumber,
  validateEmail,
  validatePersonName,
  validatePhoneNumber,
  validateRegistrationPassword,
} from "../utils/authValidation";

const initialValues = {
  nombres: "",
  apellidos: "",
  tipo_documento: "",
  numero_documento: "",
  email: "",
  telefono: "",
  direccion: "",
  password: "",
  confirmPassword: "",
  acepta_tratamiento_datos: false,
};

const Register = ({ embedded = false, onSuccess }) => {
  const [values, setValues] = useState(initialValues);
  const [touched, setTouched] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState("");
  const navigate = useNavigate();

  const errors = {
    nombres: validatePersonName(values.nombres, "Los nombres"),
    apellidos: validatePersonName(values.apellidos, "Los apellidos"),
    tipo_documento: ["CC", "CE", "TI", "PASAPORTE", "NIT"].includes(values.tipo_documento)
      ? ""
      : "Selecciona un tipo de documento.",
    numero_documento: validateDocumentNumber(values.numero_documento),
    email: validateEmail(values.email),
    telefono: validatePhoneNumber(values.telefono),
    direccion: validateAddress(values.direccion),
    password: validateRegistrationPassword(values.password, values.nombres, values.apellidos),
    confirmPassword: !values.confirmPassword
      ? "Confirma tu contraseña."
      : values.confirmPassword !== values.password
        ? "Las contraseñas no coinciden."
        : "",
    acepta_tratamiento_datos: values.acepta_tratamiento_datos
      ? ""
      : "Debes aceptar el tratamiento de tus datos personales.",
  };

  const updateValue = (event) => {
    const { name, value, checked, type } = event.target;
    setValues((current) => ({
      ...current,
      [name]: type === "checkbox" ? checked : value,
    }));
    setTouched((current) => ({ ...current, [name]: true }));
    setFormError("");
  };

  const handleBlur = (event) => {
    setTouched((current) => ({ ...current, [event.target.name]: true }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setTouched(Object.keys(initialValues).reduce((fields, field) => ({ ...fields, [field]: true }), {}));
    if (Object.values(errors).some(Boolean)) return;

    setSubmitting(true);
    setFormError("");
    try {
      await registerAccount({
        nombres: values.nombres.trim(),
        apellidos: values.apellidos.trim(),
        tipo_documento: values.tipo_documento,
        numero_documento: values.numero_documento.trim(),
        email: values.email.trim(),
        telefono: values.telefono.trim(),
        direccion: values.direccion.trim(),
        password: values.password,
        acepta_tratamiento_datos: values.acepta_tratamiento_datos,
      });
      if (onSuccess) {
        onSuccess();
      } else {
        navigate("/login", { replace: true, state: { registered: true } });
      }
    } catch (error) {
      setFormError(error.message);
    } finally {
      setSubmitting(false);
    }
  };

  const fieldProps = (name) => ({
    name,
    value: values[name],
    onChange: updateValue,
    onBlur: handleBlur,
    error: touched[name] ? errors[name] : "",
    valid: touched[name] && !errors[name] && Boolean(values[name]),
  });
  const fieldId = (name) => (embedded ? `register-${name}` : name);
  const passwordChecks = getRegistrationPasswordChecks(
    values.password,
    values.nombres,
    values.apellidos,
  );

  const formContent = (
    <>
      {formError && (
        <div className="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">
          {formError}
        </div>
      )}
      <form className="space-y-4" onSubmit={handleSubmit} noValidate>
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField id={fieldId("nombres")} label="Nombres" autoComplete="given-name" minLength={2} maxLength={100} placeholder="Tus nombres" {...fieldProps("nombres")} required />
          <FormField id={fieldId("apellidos")} label="Apellidos" autoComplete="family-name" minLength={2} maxLength={100} placeholder="Tus apellidos" {...fieldProps("apellidos")} required />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField id={fieldId("tipo_documento")} as="select" label="Tipo de documento" {...fieldProps("tipo_documento")} required>
            <option value="">Selecciona una opción</option>
            <option value="CC">Cédula de ciudadanía</option>
            <option value="CE">Cédula de extranjería</option>
            <option value="TI">Tarjeta de identidad</option>
            <option value="PASAPORTE">Pasaporte</option>
            <option value="NIT">NIT</option>
          </FormField>
          <FormField id={fieldId("numero_documento")} label="Número de documento" autoComplete="off" minLength={5} maxLength={30} placeholder="Número de documento" {...fieldProps("numero_documento")} required />
        </div>
        <FormField id={fieldId("email")} label="Correo electrónico" type="email" autoComplete="email" minLength={3} maxLength={150} placeholder="nombre@ejemplo.com" {...fieldProps("email")} required />
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField id={fieldId("telefono")} label="Teléfono" type="tel" autoComplete="tel" maxLength={30} placeholder="+57" {...fieldProps("telefono")} required />
          <FormField id={fieldId("direccion")} label="Dirección" autoComplete="street-address" minLength={1} maxLength={200} placeholder="Tu dirección" {...fieldProps("direccion")} required />
        </div>
        <PasswordField
          id={fieldId("password")}
          label="Contraseña"
          autoComplete="new-password"
          placeholder="Crea una contraseña segura"
          {...fieldProps("password")}
          minLength={10}
          maxLength={72}
          required
        />
        <ul className="grid gap-1.5 rounded-xl bg-slate-50 p-4 text-xs sm:grid-cols-2" aria-label="Requisitos de contraseña">
          {passwordChecks.map(({ label, valid }) => (
            <li className={`flex items-center gap-2 ${valid ? "font-medium text-emerald-700" : "text-slate-500"}`} key={label}>
              <span className="font-bold" aria-hidden="true">{valid ? "✓" : "○"}</span>
              {label}
            </li>
          ))}
        </ul>
        <PasswordField
          id={fieldId("confirmPassword")}
          name="confirmPassword"
          label="Confirmar contraseña"
          autoComplete="new-password"
          placeholder="Escribe la contraseña nuevamente"
          {...fieldProps("confirmPassword")}
          minLength={10}
          maxLength={72}
          required
        />
        <div>
          <label htmlFor={fieldId("acepta_tratamiento_datos")} className="flex cursor-pointer items-start gap-3 text-sm leading-6 text-slate-600">
            <input
              id={fieldId("acepta_tratamiento_datos")}
              name="acepta_tratamiento_datos"
              type="checkbox"
              checked={values.acepta_tratamiento_datos}
              onChange={updateValue}
              onBlur={handleBlur}
              aria-invalid={Boolean(touched.acepta_tratamiento_datos && errors.acepta_tratamiento_datos)}
              aria-describedby={touched.acepta_tratamiento_datos && errors.acepta_tratamiento_datos ? `${fieldId("acepta_tratamiento_datos")}-error` : undefined}
              className="mt-1 h-4 w-4 shrink-0 rounded border-slate-300 accent-brand-700"
              required
            />
            <span>
              Acepto la Política de Tratamiento de Datos Personales y autorizo el uso de mis datos para crear y administrar mi cuenta.
            </span>
          </label>
          {touched.acepta_tratamiento_datos && errors.acepta_tratamiento_datos && (
            <p id={`${fieldId("acepta_tratamiento_datos")}-error`} className="mt-1.5 text-xs font-medium text-red-600" role="alert">
              {errors.acepta_tratamiento_datos}
            </p>
          )}
        </div>
        <button
          type="submit"
          disabled={submitting}
          className="mt-2 flex w-full items-center justify-center rounded-xl bg-brand-700 px-5 py-3.5 text-sm font-bold text-white shadow-sm transition hover:bg-brand-900 disabled:cursor-wait disabled:opacity-60"
        >
          {submitting ? "Creando cuenta..." : "Crear cuenta"}
        </button>
      </form>
    </>
  );

  if (embedded) return <div>{formContent}</div>;

  return (
    <AuthLayout
      eyebrow="Únete a CloudWare"
      title="Crear una cuenta"
      description="Regístrate para acceder a los servicios de la aplicación."
      footer={(
        <p className="mt-6 text-center text-sm text-slate-600">
          ¿Ya tienes cuenta?{" "}
          <Link to="/login" className="font-bold text-brand-700 hover:text-brand-950">Iniciar sesión</Link>
        </p>
      )}
    >
      {formContent}
    </AuthLayout>
  );
};

export default Register;
