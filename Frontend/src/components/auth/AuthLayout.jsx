import { Link } from "react-router-dom";
import logo from "../../assets/images/logo.png";

const AuthLayout = ({ eyebrow, title, description, children, footer }) => (
  <main className="bg-gradient-to-b from-brand-50 to-white px-5 py-12 sm:px-8 sm:py-16">
    <div className="mx-auto w-full max-w-lg">
      <Link to="/" className="mx-auto mb-8 flex w-fit rounded-xl bg-white px-4 py-2 shadow-sm" aria-label="CloudWare, ir al inicio">
        <img src={logo} alt="CloudWare" className="h-10 w-auto object-contain" />
      </Link>
      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-xl shadow-brand-950/5 sm:p-9">
        <div className="mb-7 text-center">
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand-700">{eyebrow}</p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight text-brand-950">{title}</h1>
          <p className="mt-2 text-sm leading-6 text-slate-600">{description}</p>
        </div>
        {children}
      </section>
      <p className="mt-6 text-center text-xs leading-5 text-slate-500">
        Al continuar, tus datos se validan de forma segura con CloudWare.
      </p>
      {footer}
    </div>
  </main>
);

export default AuthLayout;
