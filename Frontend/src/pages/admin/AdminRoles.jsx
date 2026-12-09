import { useCallback, useEffect, useState } from "react";
import AdminRoleForm from "../../components/admin/AdminRoleForm";
import { AdminDeleteModal, AdminModal, AdminNotice, AdminPageHeader, StatusBadge } from "../../components/admin/AdminUi";
import useAuth from "../../context/useAuth";
import {
  createAdminRole,
  deleteAdminRole,
  fetchAdminRoles,
  updateAdminRole,
  updateAdminRolePermissions,
} from "../../services/adminService";

const AdminRoles = () => {
  const { auth } = useAuth();
  const permissions = auth.user.permisos || [];
  const canCreate = permissions.includes("roles:create");
  const canUpdate = permissions.includes("roles:update");
  const canDelete = permissions.includes("roles:delete");
  const canManagePermissions = permissions.includes("permissions:manage");
  const [roles, setRoles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [notice, setNotice] = useState(null);
  const [modalRole, setModalRole] = useState(undefined);
  const [roleToDelete, setRoleToDelete] = useState(null);

  const refresh = useCallback(async () => {
    try {
      setRoles(await fetchAdminRoles(auth.token));
      setLoadError("");
    } catch (error) {
      setLoadError(error.message);
    } finally {
      setLoading(false);
    }
  }, [auth.token]);

  useEffect(() => {
    let active = true;
    fetchAdminRoles(auth.token)
      .then((result) => {
        if (!active) return;
        setRoles(result);
        setLoadError("");
      })
      .catch((error) => {
        if (active) setLoadError(error.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [auth.token]);

  const saveRole = async (formValues) => {
    setSaving(true);
    setNotice(null);
    try {
      if (!modalRole) {
        await createAdminRole(auth.token, {
          nombre: formValues.nombre,
          descripcion: formValues.descripcion,
          estado: formValues.estado,
          permisos: canManagePermissions ? formValues.permisos : [],
        });
        setNotice({ type: "success", message: "El rol se creó correctamente." });
      } else {
        const changes = {};
        ["nombre", "descripcion", "estado"].forEach((key) => {
          if (formValues[key] !== (modalRole[key] || "")) changes[key] = formValues[key];
        });
        const oldPermissions = [...modalRole.permisos].sort();
        const newPermissions = [...formValues.permisos].sort();
        const permissionsChanged = JSON.stringify(oldPermissions) !== JSON.stringify(newPermissions);

        if (Object.keys(changes).length && !canUpdate) {
          throw new Error("Tu rol no permite actualizar los datos generales del rol.");
        }
        if (permissionsChanged && !canManagePermissions) {
          throw new Error("Tu rol no permite modificar los permisos.");
        }
        if (!Object.keys(changes).length && !permissionsChanged) {
          setNotice({ type: "success", message: "No hay cambios pendientes." });
          setModalRole(undefined);
          return;
        }
        if (Object.keys(changes).length) {
          await updateAdminRole(auth.token, modalRole.id_rol, changes);
        }
        if (permissionsChanged) {
          await updateAdminRolePermissions(auth.token, modalRole.id_rol, formValues.permisos);
        }
        setNotice({ type: "success", message: "El rol se actualizó correctamente." });
      }
      setModalRole(undefined);
      await refresh();
    } catch (error) {
      setNotice({ type: "error", message: error.message });
      throw error;
    } finally {
      setSaving(false);
    }
  };

  const removeRole = async () => {
    if (!roleToDelete) return;
    const role = roleToDelete;
    setRoleToDelete(null);
    setDeletingId(role.id_rol);
    setNotice(null);
    try {
      const result = await deleteAdminRole(auth.token, role.id_rol);
      setNotice({ type: "success", message: result.message });
      await refresh();
    } catch (error) {
      setNotice({ type: "error", message: error.message });
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <>
      <AdminPageHeader
        eyebrow="Acceso y seguridad"
        title="Roles y permisos"
        description="Define los roles del sistema y selecciona qué módulos y operaciones puede utilizar cada uno."
        action={canCreate && (
          <button type="button" onClick={() => setModalRole(null)} className="rounded-xl bg-brand-700 px-4 py-3 text-sm font-bold text-white shadow-sm hover:bg-brand-900">
            Crear rol
          </button>
        )}
      />
      <div className="space-y-4">
        <AdminNotice notice={notice} />
        <AdminNotice notice={loadError ? { type: "error", message: loadError } : null} />
        <section className="grid gap-4 xl:grid-cols-2">
          {loading ? (
            <p className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-600" role="status">Cargando roles...</p>
          ) : loadError ? (
            <p className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-600">No se pudo cargar la lista.</p>
          ) : roles.length === 0 ? (
            <p className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-600">No hay roles configurados.</p>
          ) : roles.map((role) => (
            <article key={role.id_rol} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-lg font-bold capitalize text-brand-950">{role.nombre}</h2>
                    <StatusBadge status={role.estado} />
                    {role.protegido && <span className="rounded-full bg-brand-50 px-2.5 py-1 text-xs font-semibold text-brand-700">Acceso completo</span>}
                  </div>
                  <p className="mt-2 text-sm leading-6 text-slate-600">{role.descripcion || "Sin descripción."}</p>
                  <p className="mt-2 text-xs font-medium text-slate-500">{role.cantidad_usuarios} usuario(s) asignado(s)</p>
                </div>
                <div className="flex gap-2">
                  {(canUpdate || canManagePermissions) && !role.protegido && (
                    <button type="button" onClick={() => setModalRole(role)} className="rounded-lg border border-slate-300 px-3 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50">
                      Editar
                    </button>
                  )}
                  {canDelete && !role.protegido && (
                    <button
                      type="button"
                      disabled={deletingId === role.id_rol}
                      onClick={() => setRoleToDelete(role)}
                      className="rounded-lg border border-red-200 px-3 py-2 text-xs font-bold text-red-700 hover:bg-red-50 disabled:opacity-50"
                    >
                      {deletingId === role.id_rol ? "Eliminando..." : "Eliminar"}
                    </button>
                  )}
                </div>
              </div>
              <div className="mt-4 border-t border-slate-100 pt-4">
                <p className="text-xs font-bold uppercase tracking-wide text-slate-500">Permisos activos</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {(role.protegido ? ["Acceso completo"] : role.permisos.length ? role.permisos : ["Sin permisos asignados"]).map((permission) => (
                    <span key={permission} className="rounded-lg bg-slate-100 px-2.5 py-1.5 text-xs text-slate-600">
                      {permission}
                    </span>
                  ))}
                </div>
              </div>
            </article>
          ))}
        </section>
      </div>
      {modalRole !== undefined && (
        <AdminModal title={modalRole ? `Editar rol: ${modalRole.nombre}` : "Crear rol"} onClose={() => setModalRole(undefined)}>
          <AdminRoleForm
            key={modalRole?.id_rol || "new"}
            role={modalRole || null}
            saving={saving}
            canManagePermissions={canManagePermissions}
            canUpdateRole={canUpdate}
            isAdministrator={["admin", "administrador"].includes(auth.user.rol.toLocaleLowerCase())}
            onSubmit={saveRole}
            onCancel={() => setModalRole(undefined)}
          />
        </AdminModal>
      )}
      {roleToDelete && (
        <AdminDeleteModal
          itemName={`el rol «${roleToDelete.nombre}»`}
          onClose={() => setRoleToDelete(null)}
          onConfirm={removeRole}
        />
      )}
    </>
  );
};

export default AdminRoles;
