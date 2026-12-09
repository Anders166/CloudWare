import { Navigate, Outlet, useLocation } from "react-router-dom";
import useAuth from "../../context/useAuth";
import { hasPanelAccess } from "./panelAccess";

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

  if (!hasPanelAccess(auth.user)) {
    return <Navigate to="/cuenta" replace />;
  }

  return <Outlet />;
}

export function AdminIndex() {
  const { auth } = useAuth();
  const permissions = auth?.user.permisos || [];
  if (auth?.user.rol?.toLocaleLowerCase() === "cliente") {
    return <Navigate to="/admin/cuenta" replace />;
  }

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

export function CustomerPanelRoute({ children }) {
  const { auth } = useAuth();
  if (auth?.user.rol?.toLocaleLowerCase() !== "cliente") {
    return <Navigate to="/admin" replace />;
  }
  return children;
}
