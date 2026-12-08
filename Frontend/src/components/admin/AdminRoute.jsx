import { Navigate, Outlet, useLocation } from "react-router-dom";
import useAuth from "../../context/useAuth";

const availableSections = [
  "dashboard:read",
  "users:read",
  "clients:read",
  "services:read",
  "products:read",
  "orders:read",
  "reports:read",
  "roles:read",
];

export function AdminRoute() {
  const { auth, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50 px-5">
        <p className="text-sm font-semibold text-slate-600" role="status">Verificando permisos...</p>
      </main>
    );
  }

  if (!auth) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  if (!auth.user.permisos?.some((permission) => availableSections.includes(permission))) {
    return <Navigate to="/cuenta" replace />;
  }

  return <Outlet />;
}

export function AdminIndex() {
  const { auth } = useAuth();
  const permissions = auth?.user.permisos || [];
  const destination = [
    ["dashboard:read", "/admin/resumen"],
    ["users:read", "/admin/usuarios"],
    ["clients:read", "/admin/clientes"],
    ["services:read", "/admin/servicios"],
    ["products:read", "/admin/productos"],
    ["orders:read", "/admin/pedidos"],
    ["reports:read", "/admin/reporte-ventas"],
    ["roles:read", "/admin/roles"],
  ].find(([permission]) => permissions.includes(permission))?.[1];

  return <Navigate to={destination || "/cuenta"} replace />;
}

export function AdminPermissionRoute({ permission, children }) {
  const { auth } = useAuth();
  if (!auth?.user.permisos?.includes(permission)) {
    return <Navigate to="/admin" replace />;
  }
  return children;
}
