import { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import useAuth from "../../context/useAuth";

const navigationItems = [
  { to: "/admin/resumen", label: "Resumen", permission: "dashboard:read", icon: "RS", end: true },
  { to: "/admin/usuarios", label: "Usuarios", permission: "users:read", icon: "US" },
  { to: "/admin/clientes", label: "Clientes", permission: "clients:read", icon: "CL" },
  { to: "/admin/servicios", label: "Servicios", permission: "services:read", icon: "SV" },
  { to: "/admin/productos", label: "Productos", permission: "products:read", icon: "PR" },
  { to: "/admin/pedidos", label: "Pedidos", permission: "orders:read", icon: "PD" },
  { to: "/admin/reporte-ventas", label: "Reporte de ventas", permission: "reports:read", icon: "RV" },
  { to: "/admin/roles", label: "Roles y permisos", permission: "roles:read", icon: "RP" },
];

const AdminLayout = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { auth, logout } = useAuth();
  const navigate = useNavigate();
  const permissions = auth?.user.permisos || [];
  const isCustomer = auth?.user.rol?.toLocaleLowerCase() === "cliente";
  const visibleNavigationItems = isCustomer
    ? [{ to: "/admin/cuenta", label: "Mi cuenta y pedidos", icon: "CP", end: true }]
    : navigationItems.filter((item) => permissions.includes(item.permission));

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="fixed inset-x-0 top-0 z-[60] flex h-16 items-center justify-between border-b border-slate-200 bg-white px-4 shadow-sm sm:px-6">
        <div className="flex items-center gap-3">
          <button
            type="button"
            className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 text-lg text-slate-700 md:hidden"
            aria-label={sidebarOpen ? "Cerrar menú administrativo" : "Abrir menú administrativo"}
            aria-expanded={sidebarOpen}
            onClick={() => setSidebarOpen((open) => !open)}
          >
            {sidebarOpen ? "×" : "☰"}
          </button>
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-brand-700">CloudWare</p>
            <p className="text-sm font-bold text-brand-950">{isCustomer ? "Mi panel" : "Panel administrativo"}</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div className="hidden text-right sm:block">
            <p className="text-sm font-semibold text-slate-800">{auth.user.nombres} {auth.user.apellidos}</p>
            <p className="text-xs capitalize text-slate-500">{auth.user.rol}</p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-bold text-slate-700 transition hover:bg-slate-100"
          >
            <span className="sm:hidden">Salir</span>
            <span className="hidden sm:inline">Cerrar sesión</span>
          </button>
        </div>
      </header>

      {sidebarOpen && (
        <button
          type="button"
          aria-label="Cerrar menú administrativo"
          className="fixed inset-0 z-40 bg-slate-950/40 md:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}
      <aside className={`fixed bottom-0 left-0 top-16 z-50 flex w-64 flex-col overflow-y-auto border-r border-slate-200 bg-white px-4 py-6 transition-transform md:translate-x-0 ${sidebarOpen ? "translate-x-0" : "-translate-x-full"}`}>
        <p className="px-3 text-xs font-bold uppercase tracking-[0.16em] text-slate-400">Módulos</p>
        <nav className="mt-3 space-y-1" aria-label="Navegación administrativa">
          {visibleNavigationItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) => `flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-semibold transition ${isActive ? "bg-brand-50 text-brand-800" : "text-slate-600 hover:bg-slate-50 hover:text-brand-800"}`}
            >
              <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-slate-100 text-[10px] font-extrabold text-brand-700" aria-hidden="true">{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto space-y-3 pt-6">
          <Link
            to="/"
            onClick={() => setSidebarOpen(false)}
            className="flex items-center gap-3 rounded-xl border border-brand-200 px-3 py-3 text-sm font-bold text-brand-800 transition hover:bg-brand-50"
          >
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-brand-50 text-lg" aria-hidden="true">←</span>
            Volver al sitio web
          </Link>
          <div className="rounded-xl bg-slate-50 p-4">
            <p className="text-xs font-semibold text-slate-500">Sesión del panel</p>
            <p className="mt-1 break-all text-xs text-slate-700">{auth.user.email}</p>
          </div>
        </div>
      </aside>

      <main className="min-h-screen px-4 pb-10 pt-24 sm:px-6 md:ml-64 md:px-8">
        <div className="mx-auto w-full max-w-7xl">
          <Outlet />
        </div>
      </main>
    </div>
  );
};

export default AdminLayout;
