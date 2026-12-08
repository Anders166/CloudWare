import { Link, useNavigate } from "react-router-dom";
import CustomerOrderHistory from "../components/orders/CustomerOrderHistory";
import useAuth from "../context/useAuth";

const Account = () => {
  const { auth, logout } = useAuth();
  const navigate = useNavigate();
  const { user } = auth;

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };
  const canAccessAdmin = user.permisos?.some((permission) => (
    ["dashboard:read", "users:read", "roles:read"].includes(permission)
  ));

  return (
    <main className="bg-brand-50 px-5 py-14 sm:px-8 sm:py-20">
      <div className="mx-auto max-w-3xl">
      <section className="rounded-3xl border border-slate-200 bg-white p-7 shadow-lg shadow-brand-950/5 sm:p-10">
        <p className="text-sm font-bold uppercase tracking-[0.18em] text-brand-700">Sesión activa</p>
        <h1 className="mt-3 text-3xl font-bold text-brand-950">Hola, {user.nombres}.</h1>
        <p className="mt-3 leading-7 text-slate-600">Has iniciado sesión correctamente. Tu acceso está asociado al rol activo de tu cuenta.</p>
        <dl className="mt-8 grid gap-5 rounded-2xl bg-slate-50 p-5 sm:grid-cols-2">
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">Correo</dt>
            <dd className="mt-1 break-all font-semibold text-brand-950">{user.email}</dd>
          </div>
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">Rol</dt>
            <dd className="mt-1 font-semibold capitalize text-brand-950">{user.rol}</dd>
          </div>
        </dl>
        <button
          type="button"
          onClick={handleLogout}
          className="mt-8 rounded-xl border border-slate-300 px-5 py-3 text-sm font-bold text-slate-700 transition hover:bg-slate-50"
        >
          Cerrar sesión
        </button>
        {canAccessAdmin && (
          <Link
            to="/admin"
            className="ml-3 mt-8 inline-flex rounded-xl bg-brand-700 px-5 py-3 text-sm font-bold text-white transition hover:bg-brand-900"
          >
            Abrir panel administrativo
          </Link>
        )}
      </section>
      <CustomerOrderHistory token={auth.token} />
      </div>
    </main>
  );
};

export default Account;
