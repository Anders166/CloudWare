import { Link } from "react-router-dom";

const NotFound = () => (
  <main className="flex items-center justify-center px-5 py-24 text-center sm:py-32">
    <div>
      <p className="text-sm font-bold uppercase tracking-[0.2em] text-brand-700">Error 404</p>
      <h1 className="mt-4 text-5xl font-bold tracking-tight text-brand-950 sm:text-7xl">No encontramos esa página.</h1>
      <p className="mx-auto mt-5 max-w-lg text-lg leading-8 text-slate-600">Es posible que el enlace haya cambiado o que la dirección esté escrita de forma incorrecta.</p>
      <Link to="/" className="mt-8 inline-flex rounded-full bg-brand-700 px-6 py-3.5 text-sm font-bold text-white shadow-sm transition hover:bg-brand-900">Volver al inicio</Link>
    </div>
  </main>
);

export default NotFound;
