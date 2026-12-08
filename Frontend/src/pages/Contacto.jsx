import { Link } from "react-router-dom";

const datosContacto = [
  { etiqueta: "Correo electrónico", valor: "cloudware@email.com", href: "mailto:cloudware@email.com", icono: "@" },
  { etiqueta: "Teléfono", valor: "+57 321 321 3201", href: "tel:+573213213201", icono: "☎" },
  { etiqueta: "Dirección", valor: "Medellín, Colombia", icono: "⌖" },
  { etiqueta: "Horario de atención", valor: "Lunes a viernes, de 8:00 a. m. a 5:00 p. m.", icono: "◷" },
];

const Contacto = () => (
  <main>
    <section className="bg-brand-950">
      <div className="mx-auto max-w-7xl px-5 py-16 text-center sm:px-8 sm:py-20 lg:px-10">
        <p className="text-sm font-bold uppercase tracking-[0.18em] text-mint-400">Hagamos algo increíble</p>
        <h1 className="mt-4 text-4xl font-bold tracking-tight text-white sm:text-5xl">Cuéntanos qué tienes en mente.</h1>
        <p className="mx-auto mt-5 max-w-2xl text-lg leading-8 text-slate-300">Estamos disponibles para escuchar tu idea, resolver tus dudas y ayudarte a encontrar el mejor camino.</p>
      </div>
    </section>
    <section className="mx-auto grid max-w-7xl gap-10 px-5 py-14 sm:px-8 lg:grid-cols-[0.8fr_1.2fr] lg:gap-16 lg:px-10 lg:py-20">
      <div>
        <p className="text-sm font-bold uppercase tracking-[0.18em] text-brand-700">Contacto</p>
        <h2 className="mt-3 text-3xl font-bold text-brand-950">Conversemos sobre tu proyecto.</h2>
        <p className="mt-4 leading-7 text-slate-600">Escríbenos o llámanos. Nuestro equipo en Medellín está listo para atenderte.</p>
        <a href="mailto:cloudware@email.com" className="mt-7 inline-flex items-center rounded-full bg-brand-700 px-6 py-3.5 text-sm font-bold text-white shadow-sm transition hover:bg-brand-900">
          Enviar un correo <span className="ml-2" aria-hidden="true">→</span>
        </a>
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        {datosContacto.map(({ etiqueta, valor, href, icono }) => (
          <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm" key={etiqueta}>
            <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-lg font-bold text-brand-700" aria-hidden="true">{icono}</span>
            <h3 className="mt-5 text-sm font-semibold text-slate-500">{etiqueta}</h3>
            {href ? (
              <a className="mt-1 inline-block font-bold leading-6 text-brand-950 transition hover:text-brand-700" href={href}>{valor}</a>
            ) : (
              <p className="mt-1 font-bold leading-6 text-brand-950">{valor}</p>
            )}
          </article>
        ))}
      </div>
    </section>
    <section className="mx-auto max-w-7xl px-5 pb-14 sm:px-8 lg:px-10">
      <div className="flex flex-col items-start justify-between gap-5 rounded-3xl bg-brand-50 p-7 sm:p-9 md:flex-row md:items-center">
        <div>
          <h2 className="text-xl font-bold text-brand-950">¿Quieres saber más sobre nosotros?</h2>
          <p className="mt-1 text-slate-600">Conoce cómo trabajamos y qué nos mueve.</p>
        </div>
        <Link to="/nosotros" className="rounded-full border border-brand-200 px-5 py-3 text-sm font-bold text-brand-700 transition hover:bg-white">Conócenos <span aria-hidden="true">→</span></Link>
      </div>
    </section>
  </main>
);

export default Contacto;
