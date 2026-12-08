import Carousel from "../components/Carousel";
import { Link } from "react-router-dom";

const beneficios = [
  { numero: "01", titulo: "Hecho para ti", texto: "Creamos soluciones digitales que se adaptan a tus objetivos y a la forma en que trabajas." },
  { numero: "02", titulo: "Avances claros", texto: "Trabajamos en etapas cortas para que conozcas el progreso y puedas aportar en cada paso." },
  { numero: "03", titulo: "A tu lado", texto: "Te acompañamos desde la primera idea hasta el lanzamiento y la mejora continua." },
];

const Index = () => (
  <main>
    <section className="relative isolate overflow-hidden bg-brand-950">
      <div className="absolute -right-32 -top-40 -z-10 h-[28rem] w-[28rem] rounded-full bg-brand-700/40 blur-3xl" />
      <div className="mx-auto grid max-w-7xl items-center gap-10 px-5 py-20 sm:px-8 sm:py-24 lg:grid-cols-[1.1fr_0.9fr] lg:px-10 lg:py-32">
        <div>
          <span className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-4 py-2 text-sm font-medium text-mint-100">
            <span className="h-2 w-2 rounded-full bg-mint-400" /> Tecnología cercana, resultados reales
          </span>
          <h1 className="mt-7 max-w-3xl text-4xl font-bold leading-tight tracking-tight text-white sm:text-5xl lg:text-6xl">
            Tu próxima gran idea merece <span className="text-mint-400">un gran software.</span>
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-8 text-slate-300">
            Diseñamos y desarrollamos aplicaciones web y móviles que simplifican tu trabajo y ayudan a crecer tu negocio.
          </p>
          <div className="mt-9 flex flex-col gap-3 sm:flex-row">
            <Link to="/contacto" className="inline-flex items-center justify-center rounded-full bg-mint-400 px-6 py-3.5 text-sm font-bold text-brand-950 shadow-lg shadow-mint-400/15 transition hover:-translate-y-0.5 hover:bg-mint-100">
              Cuéntanos tu idea <span className="ml-2" aria-hidden="true">→</span>
            </Link>
            <Link to="/nosotros" className="inline-flex items-center justify-center rounded-full border border-white/20 px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-white/10">
              Conoce CloudWare
            </Link>
          </div>
          <div className="mt-12 flex flex-wrap gap-x-8 gap-y-4 border-t border-white/10 pt-6 text-sm text-slate-300">
            <span><strong className="text-white">Desde 2012</strong> creando tecnología</span>
            <span><strong className="text-white">Medellín, Colombia</strong></span>
          </div>
        </div>
        <div className="hidden items-center justify-center lg:flex">
          <div className="relative w-full max-w-md rounded-[2rem] border border-white/10 bg-white/[0.06] p-5 shadow-2xl shadow-black/20 backdrop-blur">
            <div className="flex items-center gap-2 border-b border-white/10 pb-4">
              <span className="h-2.5 w-2.5 rounded-full bg-rose-400" /><span className="h-2.5 w-2.5 rounded-full bg-amber-300" /><span className="h-2.5 w-2.5 rounded-full bg-mint-400" />
              <span className="ml-3 text-xs text-slate-400">tu-proximo-proyecto.app</span>
            </div>
            <div className="space-y-4 p-5">
              <div className="h-3 w-1/3 rounded-full bg-mint-400/80" />
              <div className="h-7 w-4/5 rounded-lg bg-white/80" />
              <div className="h-3 w-3/5 rounded-full bg-white/25" />
              <div className="grid grid-cols-2 gap-3 pt-4">
                <div className="h-28 rounded-2xl border border-white/10 bg-brand-700/50" />
                <div className="h-28 rounded-2xl border border-white/10 bg-mint-400/20" />
              </div>
              <div className="flex items-center justify-between rounded-xl bg-white/10 p-4">
                <div><div className="h-2.5 w-20 rounded-full bg-white/50" /><div className="mt-2 h-2 w-14 rounded-full bg-white/20" /></div>
                <div className="flex h-9 w-9 items-center justify-center rounded-full bg-mint-400 text-brand-950">✓</div>
              </div>
            </div>
            <div className="absolute -bottom-5 -left-7 rounded-2xl border border-white/10 bg-white p-4 shadow-xl">
              <p className="text-xs font-medium text-slate-500">Idea en marcha</p>
              <p className="mt-1 text-sm font-bold text-brand-950">Un paso a la vez. ✨</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section className="mx-auto max-w-7xl px-5 py-16 sm:px-8 lg:px-10 lg:py-20">
      <div className="max-w-2xl">
        <p className="text-sm font-bold uppercase tracking-[0.18em] text-brand-700">Una mejor forma de crear</p>
        <h2 className="mt-3 text-3xl font-bold tracking-tight text-brand-950 sm:text-4xl">Software pensado para personas y negocios reales.</h2>
      </div>
      <div className="mt-10 grid gap-5 md:grid-cols-3">
        {beneficios.map(({ numero, titulo, texto }) => (
          <article className="rounded-2xl border border-slate-200 bg-white p-7 shadow-sm transition hover:-translate-y-1 hover:shadow-lg" key={numero}>
            <span className="text-sm font-bold tracking-widest text-brand-500">{numero}</span>
            <h3 className="mt-5 text-xl font-bold text-brand-950">{titulo}</h3>
            <p className="mt-3 leading-7 text-slate-600">{texto}</p>
          </article>
        ))}
      </div>
    </section>

    <Carousel />
  </main>
);

export default Index;
