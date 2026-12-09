import { useCallback, useEffect, useState } from "react";
import AdminUserForm from "../../components/admin/AdminUserForm";
import { AdminDeleteModal, AdminModal, AdminNotice, AdminPageHeader, StatusBadge } from "../../components/admin/AdminUi";
import useAuth from "../../context/useAuth";
import {
  createAdminUser,
  deleteAdminUser,
  fetchAdminUsers,
  fetchRoleOptions,
  updateAdminUser,
} from "../../services/adminService";

const AdminUsers = () => {
  const { auth } = useAuth();
  const permissions = auth.user.permisos || [];
  const canCreate = permissions.includes("users:create");
  const canUpdate = permissions.includes("users:update");
  const canDelete = permissions.includes("users:delete");
  const canAssignRole = permissions.includes("users:assign_role");
  const needsRoleOptions = canCreate || canUpdate;
  const [users, setUsers] = useState([]);
  const [roles, setRoles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [notice, setNotice] = useState(null);
  const [modalUser, setModalUser] = useState(undefined);
  const [userToDelete, setUserToDelete] = useState(null);

  const refresh = useCallback(async () => {
    try {
      const requests = [fetchAdminUsers(auth.token)];
      if (needsRoleOptions) requests.push(fetchRoleOptions(auth.token));
      const [userList, roleList = []] = await Promise.all(requests);
      setUsers(userList);
      setRoles(roleList);
      setLoadError("");
    } catch (error) {
      setLoadError(error.message);
    } finally {
      setLoading(false);
    }
  }, [auth.token, needsRoleOptions]);

  useEffect(() => {
    let active = true;
    const requests = [fetchAdminUsers(auth.token)];
    if (needsRoleOptions) requests.push(fetchRoleOptions(auth.token));
    Promise.all(requests)
      .then(([userList, roleList = []]) => {
        if (!active) return;
        setUsers(userList);
        setRoles(roleList);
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
  }, [auth.token, needsRoleOptions]);

  const saveUser = async (payload) => {
    setSaving(true);
    setNotice(null);
    try {
      if (modalUser) {
        await updateAdminUser(auth.token, modalUser.id_usuario, payload);
        setNotice({ type: "success", message: "Los cambios del usuario se guardaron correctamente." });
      } else {
        await createAdminUser(auth.token, payload);
        setNotice({ type: "success", message: "El usuario se creó correctamente." });
      }
      setModalUser(undefined);
      await refresh();
    } catch (error) {
      setNotice({ type: "error", message: error.message });
      throw error;
    } finally {
      setSaving(false);
    }
  };

  const removeUser = async () => {
    if (!userToDelete) return;
    const user = userToDelete;
    setUserToDelete(null);
    setDeletingId(user.id_usuario);
    setNotice(null);
    try {
      const result = await deleteAdminUser(auth.token, user.id_usuario);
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
        eyebrow="Gestión de acceso"
        title="Usuarios"
        description="Consulta, crea, actualiza el estado y administra los usuarios del sistema."
        action={canCreate && (
          <button type="button" onClick={() => setModalUser(null)} className="rounded-xl bg-brand-700 px-4 py-3 text-sm font-bold text-white shadow-sm hover:bg-brand-900">
            Crear usuario
          </button>
        )}
      />
      <div className="space-y-4">
        <AdminNotice notice={notice} />
        <AdminNotice notice={loadError ? { type: "error", message: loadError } : null} />
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          {loading ? (
            <p className="p-6 text-sm text-slate-600" role="status">Cargando usuarios...</p>
          ) : loadError ? (
            <p className="p-6 text-sm text-slate-600">No se pudo cargar la lista.</p>
          ) : users.length === 0 ? (
            <p className="p-6 text-sm text-slate-600">No hay usuarios registrados.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th scope="col" className="px-5 py-4 font-semibold">Usuario</th>
                    <th scope="col" className="px-5 py-4 font-semibold">Documento</th>
                    <th scope="col" className="px-5 py-4 font-semibold">Rol</th>
                    <th scope="col" className="px-5 py-4 font-semibold">Estado</th>
                    {(canUpdate || canDelete) && <th scope="col" className="px-5 py-4 text-right font-semibold">Acciones</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {users.map((user) => (
                    <tr key={user.id_usuario} className="align-top">
                      <td className="px-5 py-4">
                        <p className="font-semibold text-brand-950">{user.nombres} {user.apellidos}</p>
                        <p className="mt-1 text-slate-500">{user.email}</p>
                      </td>
                      <td className="whitespace-nowrap px-5 py-4 text-slate-600">{user.tipo_documento} · {user.numero_documento}</td>
                      <td className="px-5 py-4 capitalize text-slate-600">{user.rol}</td>
                      <td className="px-5 py-4"><StatusBadge status={user.estado} /></td>
                      {(canUpdate || canDelete) && (
                        <td className="px-5 py-4">
                          <div className="flex justify-end gap-2">
                            {canUpdate && (
                              <button type="button" onClick={() => setModalUser(user)} className="rounded-lg border border-slate-300 px-3 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50">
                                Editar
                              </button>
                            )}
                            {canDelete && (
                              <button
                                type="button"
                                disabled={deletingId === user.id_usuario}
                                onClick={() => setUserToDelete(user)}
                                className="rounded-lg border border-red-200 px-3 py-2 text-xs font-bold text-red-700 hover:bg-red-50 disabled:opacity-50"
                              >
                                {deletingId === user.id_usuario ? "Eliminando..." : "Eliminar"}
                              </button>
                            )}
                          </div>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
      {modalUser !== undefined && (
        <AdminModal title={modalUser ? "Editar usuario" : "Crear usuario"} onClose={() => setModalUser(undefined)}>
          <AdminUserForm
            key={modalUser?.id_usuario || "new"}
            user={modalUser || null}
            roles={roles}
            saving={saving}
            currentUserId={auth.user.id_usuario}
            canAssignRole={canAssignRole}
            onSubmit={saveUser}
            onCancel={() => setModalUser(undefined)}
          />
        </AdminModal>
      )}
      {userToDelete && (
        <AdminDeleteModal
          itemName={`${userToDelete.nombres} ${userToDelete.apellidos}`}
          description="El usuario se eliminará permanentemente del sistema. Esta acción no se puede deshacer."
          onClose={() => setUserToDelete(null)}
          onConfirm={removeUser}
        />
      )}
    </>
  );
};

export default AdminUsers;
