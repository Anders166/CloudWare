import { useState } from "react";
import FormField from "../auth/FormField";
import PasswordField from "../auth/PasswordField";
import {
  validateAddress,
  validateDocumentNumber,
  validateEmail,
  validatePersonName,
  validatePhoneNumber,
  validateRegistrationPassword,
} from "../../utils/authValidation";

const emptyValues = {
  nombres: "",
  apellidos: "",
  tipo_documento: "",
  numero_documento: "",
  direccion: "",
  telefono: "",
  email: "",
  id_rol: "",
  estado: "activo",
  password: "",
  confirmPassword: "",
};

const AdminUserForm = ({ user, roles, saving, currentUserId, canAssignRole, onSubmit, onCancel }) => {
  const isEditing = Boolean(user);
  const isCurrentUser = user?.id_usuario === currentUserId;
  const defaultRole = roles.find((role) => ["cliente", "usuario"].includes(role.nombre.toLocaleLowerCase())) || roles[0];
  const [values, setValues] = useState(() => (
    user
      ? {
        ...emptyValues,
        nombres: user.nombres || "",
        apellidos: user.apellidos || "",
        tipo_documento: user.tipo_documento || "",
        numero_documento: user.numero_documento || "",
        direccion: user.direccion || "",
        telefono: user.telefono || "",
        email: user.email || "",
        id_rol: String(user.id_rol),
        estado: user.estado || "activo",
      }
      : { ...emptyValues, id_rol: defaultRole ? String(defaultRole.id_rol) : "" }
  ));
  const [touched, setTouched] = useState({});
  const [formError, setFormError] = useState("");

  const passwordError = isEditing && !values.password
    ? ""
    : validateRegistrationPassword(values.password, values.nombres, values.apellidos);
  const errors = {
    nombres: validatePersonName(values.nombres, "Los nombres"),
    apellidos: validatePersonName(values.apellidos, "Los apellidos"),
    tipo_documento: values.tipo_documento ? "" : "Selecciona un tipo de documento.",
    numero_documento: validateDocumentNumber(values.numero_documento),
    direccion: validateAddress(values.direccion),
    telefono: validatePhoneNumber(values.telefono),
    email: validateEmail(values.email),
    id_rol: values.id_rol ? "" : "Selecciona un rol.",
    password: passwordError,
    confirmPassword: values.password
      ? values.confirmPassword !== values.password ? "Las contraseñas no coinciden." : ""
      : !isEditing ? "Confirma la contraseña." : "",
  };

  const updateValue = (event) => {
    const { name, value } = event.target;
    setValues((current) => ({ ...current, [name]: value }));
    setTouched((current) => ({ ...current, [name]: true }));
    setFormError("");
  };

  const fieldProps = (name) => ({
    name,
    value: values[name],
    onChange: updateValue,
    onBlur: () => setTouched((current) => ({ ...current, [name]: true })),
    error: touched[name] ? errors[name] : "",
    valid: touched[name] && !errors[name] && Boolean(values[name]),
  });

  const handleSubmit = async (event) => {
    event.preventDefault();
    setTouched(Object.keys(errors).reduce((next, key) => ({ ...next, [key]: true }), {}));
    if (Object.values(errors).some(Boolean)) return;

    const payload = {
      nombres: values.nombres.trim(),
      apellidos: values.apellidos.trim(),
      tipo_documento: values.tipo_documento,
      numero_documento: values.numero_documento.trim(),
      direccion: values.direccion.trim(),
      telefono: values.telefono.trim(),
      email: values.email.trim(),
      id_rol: Number(values.id_rol),
      estado: values.estado,
    };

    if (!isEditing || values.password) payload.password = values.password;
    if (isEditing) {
      Object.keys(payload).forEach((key) => {
        const previousValue = key === "id_rol" ? Number(user[key]) : user[key];
        if (payload[key] === previousValue) delete payload[key];
      });
      if (!Object.keys(payload).length) {
        setFormError("No hay cambios para guardar.");
        return;
      }
    }

    try {
      await onSubmit(payload);
    } catch (error) {
      setFormError(error.message);
    }
  };

  const roleOptions = [...roles];
  if (user && !roleOptions.some((role) => role.id_rol === user.id_rol)) {
    roleOptions.unshift({ id_rol: user.id_rol, nombre: `${user.rol} (rol actual)` });
  }

  return (
    <form className="space-y-4" onSubmit={handleSubmit} noValidate>
      {formError && <p className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">{formError}</p>}
      <div className="grid gap-4 sm:grid-cols-2">
        <FormField id="admin-user-nombres" label="Nombres" autoComplete="given-name" minLength={2} maxLength={100} {...fieldProps("nombres")} required />
        <FormField id="admin-user-apellidos" label="Apellidos" autoComplete="family-name" minLength={2} maxLength={100} {...fieldProps("apellidos")} required />
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <FormField id="admin-user-tipo-documento" as="select" label="Tipo de documento" {...fieldProps("tipo_documento")} required>
          <option value="">Selecciona una opción</option>
          <option value="CC">Cédula de ciudadanía</option>
          <option value="CE">Cédula de extranjería</option>
          <option value="TI">Tarjeta de identidad</option>
          <option value="PASAPORTE">Pasaporte</option>
          <option value="NIT">NIT</option>
        </FormField>
        <FormField id="admin-user-numero-documento" label="Número de documento" minLength={5} maxLength={30} {...fieldProps("numero_documento")} required />
      </div>
      <FormField id="admin-user-email" label="Correo electrónico" type="email" autoComplete="email" minLength={3} maxLength={150} {...fieldProps("email")} required />
      <div className="grid gap-4 sm:grid-cols-2">
        <FormField id="admin-user-telefono" label="Teléfono" type="tel" maxLength={30} {...fieldProps("telefono")} required />
        <FormField id="admin-user-direccion" label="Dirección" maxLength={200} {...fieldProps("direccion")} required />
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <FormField id="admin-user-rol" as="select" label="Rol" {...fieldProps("id_rol")} disabled={!canAssignRole || isCurrentUser} required>
          <option value="">Selecciona un rol</option>
          {roleOptions.map((role) => <option key={role.id_rol} value={role.id_rol}>{role.nombre}</option>)}
        </FormField>
        <FormField
          id="admin-user-estado"
          as="select"
          label="Estado"
          name="estado"
          value={values.estado}
          onChange={updateValue}
          disabled={isCurrentUser}
        >
          <option value="activo">Activo</option>
          <option value="inactivo">Inactivo</option>
          <option value="bloqueado">Bloqueado</option>
        </FormField>
      </div>
      <PasswordField
        id="admin-user-password"
        name="password"
        label={isEditing ? "Nueva contraseña (opcional)" : "Contraseña inicial"}
        autoComplete="new-password"
        placeholder={isEditing ? "Déjala vacía para conservarla" : "Crea una contraseña segura"}
        value={values.password}
        onChange={updateValue}
        onBlur={() => setTouched((current) => ({ ...current, password: true }))}
        error={touched.password ? errors.password : ""}
        valid={touched.password && !errors.password && Boolean(values.password)}
        minLength={10}
        maxLength={72}
        required={!isEditing}
      />
      {values.password && (
        <PasswordField
          id="admin-user-confirm-password"
          name="confirmPassword"
          label="Confirmar contraseña"
          autoComplete="new-password"
          placeholder="Escribe la contraseña nuevamente"
          value={values.confirmPassword}
          onChange={updateValue}
          onBlur={() => setTouched((current) => ({ ...current, confirmPassword: true }))}
          error={touched.confirmPassword ? errors.confirmPassword : ""}
          valid={touched.confirmPassword && !errors.confirmPassword}
          minLength={10}
          maxLength={72}
          required
        />
      )}
      {!isEditing && values.password && (
        <p className="text-xs leading-5 text-slate-500">
          Requiere 10 caracteres, mayúscula, minúscula, número y símbolo; no debe incluir el nombre o apellido.
        </p>
      )}
      <div className="flex flex-col-reverse gap-3 pt-2 sm:flex-row sm:justify-end">
        <button type="button" onClick={onCancel} className="rounded-xl border border-slate-300 px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50">
          Cancelar
        </button>
        <button type="submit" disabled={saving || !roles.length} className="rounded-xl bg-brand-700 px-5 py-3 text-sm font-bold text-white hover:bg-brand-900 disabled:cursor-not-allowed disabled:opacity-60">
          {saving ? "Guardando..." : isEditing ? "Guardar cambios" : "Crear usuario"}
        </button>
      </div>
    </form>
  );
};

export default AdminUserForm;
