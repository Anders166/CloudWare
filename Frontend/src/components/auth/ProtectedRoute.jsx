import { Navigate, useLocation } from "react-router-dom";
import useAuth from "../../context/useAuth";

const ProtectedRoute = ({ children }) => {
  const { auth, loading, sessionError } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <main className="flex min-h-80 items-center justify-center px-5">
        <p className="text-sm font-semibold text-slate-600" role="status">Verificando tu sesión...</p>
      </main>
    );
  }

  if (!auth) {
    return (
      <Navigate
        to="/login"
        replace
        state={{
          from: location,
          sessionError: sessionError || undefined,
        }}
      />
    );
  }

  return children;
};

export default ProtectedRoute;
