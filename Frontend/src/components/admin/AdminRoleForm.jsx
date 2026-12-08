import { useState } from "react";
import { ADMIN_PERMISSIONS } from "../../data/adminPermissions";

const AdminRoleForm = ({ role, saving, canManagePermissions, canUpdateRole, isAdministrator, onSubmit, onCancel }) => {
  const [values, setValues] = useState({
    nombre: role?.nombre || "",
    descripcion: role?.descripcion || "",
    estado: role?.estado || "activo",
    permisos: role?.permisos || [],
  });
  const [error, setError] = useState("");

  const updatePermission = (permission, checked) => {
    setValues((current) => ({
      ...current,
      permisos: checked
        ? [...current.permisos, permission]
        : current.permisos.filter((item) => item !== permission),
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    const name = values.nombre.trim();
    if (name.length < 2 || name.length > 50) {
      setError("El nombre del rol debe tener entre 2 y 50 caracteres.");
      return;
    }
    if (!/^[\p{L}\p{N}_ -]+$/u.test(name)) {
      setError("Usa letras, números, espacios o guiones en el nombre.");
      return;
    }
    if (["admin", "administrador"].includes(name.toLocaleLowerCase())) {
      setError("El nombre administrador está reservado.");
      return;
    }
    if (values.descripcion.length > 255) {
      setError("La descripción no puede superar 255 caracteres.");
      return;
    }

    setError("");
    try {
      await onSubmit({
        nombre: name,
        descripcion: values.descripcion.trim(),
        estado: values.estado,
        permisos: values.permisos,
      });
    } catch (submitError) {
      setError(submitError.message);
    }
  };

  return (
    <form className="space-y-5" onSubmit={handleSubmit} noValidate>
      {error && <p className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">{error}</p>}
      <div>
        <label htmlFor="admin-role-name" className="mb-1.5 block text-sm font-semibold text-slate-700">Nombre del rol</label>
        <input
          id="admin-role-name"
          value={values.nombre}
          onChange={(event) => setValues((current) => ({ ...current, nombre: event.target.value }))}
          disabled={role && !canUpdateRole}
          minLength={2}
          maxLength={50}
          required
          className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-brand-500 focus:ring-4 focus:ring-brand-100"
        />
      </div>
      <div>
        <label htmlFor="admin-role-description" className="mb-1.5 block text-sm font-semibold text-slate-700">Descripción</label>
        <textarea
          id="admin-role-description"
          rows={3}
          value={values.descripcion}
          onChange={(event) => setValues((current) => ({ ...current, descripcion: event.target.value }))}
          disabled={role && !canUpdateRole}
          maxLength={255}
          className="w-full resize-y rounded-xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-brand-500 focus:ring-4 focus:ring-brand-100"
        />
      </div>
      <div>
        <label htmlFor="admin-role-state" className="mb-1.5 block text-sm font-semibold text-slate-700">Estado</label>
        <select
          id="admin-role-state"
          value={values.estado}
          onChange={(event) => setValues((current) => ({ ...current, estado: event.target.value }))}
          disabled={role?.protegido || (role && !canUpdateRole)}
          className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-brand-500 focus:ring-4 focus:ring-brand-100 disabled:bg-slate-100"
        >
          <option value="activo">Activo</option>
          <option value="inactivo">Inactivo</option>
        </select>
      </div>

      {canManagePermissions && (
        <fieldset disabled={role?.protegido} className="rounded-2xl border border-slate-200 p-4 disabled:opacity-70">
          <legend className="px-2 text-sm font-bold text-brand-950">Permisos del rol</legend>
          {role?.protegido && (
            <p className="mb-4 text-xs leading-5 text-slate-500">El rol administrador conserva acceso completo a todos los módulos.</p>
          )}
          {["Panel", "Usuarios", "Roles"].map((group) => (
            <div key={group} className="mb-4 last:mb-0">
              <h3 className="mb-2 text-xs font-bold uppercase tracking-wide text-slate-500">{group}</h3>
              <div className="grid gap-2 sm:grid-cols-2">
                {ADMIN_PERMISSIONS.filter((permission) => permission.group === group).map((permission) => (
                  <label key={permission.key} className="flex items-start gap-2 text-sm text-slate-700">
                    <input
                      type="checkbox"
                      checked={values.permisos.includes(permission.key)}
                      disabled={!isAdministrator && permission.key === "permissions:manage"}
                      onChange={(event) => updatePermission(permission.key, event.target.checked)}
                      className="mt-0.5 h-4 w-4 rounded accent-brand-700"
                    />
                    <span>{permission.label}</span>
                  </label>
                ))}
              </div>
            </div>
          ))}
          {!isAdministrator && (
            <p className="mt-3 text-xs leading-5 text-slate-500">Solo un administrador puede asignar el permiso para gestionar permisos.</p>
          )}
        </fieldset>
      )}

      <div className="flex flex-col-reverse gap-3 pt-1 sm:flex-row sm:justify-end">
        <button type="button" onClick={onCancel} className="rounded-xl border border-slate-300 px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50">
          Cancelar
        </button>
        <button type="submit" disabled={saving} className="rounded-xl bg-brand-700 px-5 py-3 text-sm font-bold text-white hover:bg-brand-900 disabled:opacity-60">
          {saving ? "Guardando..." : role ? "Guardar cambios" : "Crear rol"}
        </button>
      </div>
    </form>
  );
};

export default AdminRoleForm;
