import { useEffect, useState } from "react";
import useAuth from "../../context/useAuth";
import { fetchAdminDashboard } from "../../services/adminService";
import { AdminNotice, AdminPageHeader } from "../../components/admin/AdminUi";

const AdminDashboard = () => {
  const { auth } = useAuth();
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    fetchAdminDashboard(auth.token)
      .then((result) => {
        if (active) setSummary(result);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      });

    return () => {
      active = false;
    };
  }, [auth.token]);

  const cards = summary ? [
    { label: "Usuarios registrados", value: summary.usuarios },
    { label: "Usuarios activos", value: summary.usuarios_activos },
    { label: "Roles configurados", value: summary.roles },
    { label: "Roles activos", value: summary.roles_activos },
    { label: "Clientes", value: summary.clientes },
    { label: "Servicios", value: summary.servicios },
    { label: "Productos", value: summary.productos },
  ] : [];

  return (
    <>
      <AdminPageHeader
        eyebrow="Panel administrativo"
        title="Resumen"
        description="Consulta el estado general de usuarios, clientes y catálogos del sistema."
      />
      <AdminNotice notice={error ? { type: "error", message: error } : null} />
      {summary ? (
        <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4" aria-label="Resumen del sistema">
          {cards.map((card) => (
            <article key={card.label} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <p className="text-sm font-medium text-slate-500">{card.label}</p>
              <p className="mt-3 text-3xl font-bold tracking-tight text-brand-950">{card.value}</p>
            </article>
          ))}
        </section>
      ) : !error ? (
        <p className="rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-600" role="status">Cargando resumen...</p>
      ) : null}
      <section className="mt-6 rounded-2xl border border-brand-100 bg-brand-50 p-5">
        <h2 className="font-bold text-brand-950">Acceso basado en permisos</h2>
        <p className="mt-2 text-sm leading-6 text-brand-900">
          Los módulos visibles dependen de los permisos asignados al rol. El servidor vuelve a validar cada operación antes de modificar información.
        </p>
      </section>
    </>
  );
};

export default AdminDashboard;
