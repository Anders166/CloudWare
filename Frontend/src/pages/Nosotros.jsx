const Nosotros = () => (
  <main>
    <section className="bg-brand-950">
      <div className="mx-auto max-w-7xl px-5 py-16 sm:px-8 sm:py-20 lg:px-10">
        <p className="text-sm font-bold uppercase tracking-[0.18em] text-mint-400">Personas detrás de la tecnología</p>
        <h1 className="mt-4 max-w-3xl text-4xl font-bold tracking-tight text-white sm:text-5xl">Creamos tecnología con propósito y cercanía.</h1>
        <p className="mt-5 max-w-2xl text-lg leading-8 text-slate-300">Somos CloudWare, un estudio de desarrollo de software fundado en Medellín en 2012.</p>
      </div>
    </section>
    <section className="mx-auto max-w-7xl px-5 py-14 sm:px-8 lg:px-10 lg:py-20">
      <div className="grid gap-12 lg:grid-cols-[0.8fr_1.2fr] lg:gap-20">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-brand-700">Quiénes somos</p>
          <h2 className="mt-3 text-3xl font-bold leading-tight text-brand-950">Tu equipo de tecnología, de principio a fin.</h2>
        </div>
        <div className="space-y-5 text-lg leading-8 text-slate-600">
          <p>Apoyamos a pequeñas empresas y emprendimientos transformando sus ideas en aplicaciones que les den un mayor impulso.</p>
          <p>Nos enfocamos en páginas web, apps móviles, sistemas de gestión y servicios en la nube. Trabajamos en etapas cortas y compartimos avances cada semana para escuchar tu opinión y mejorar el producto durante el proceso.</p>
        </div>
      </div>
      <div className="mt-12 grid gap-5 md:grid-cols-2">
        <article className="rounded-3xl border border-slate-200 bg-white p-8 shadow-sm sm:p-10">
          <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-xl text-brand-700" aria-hidden="true">◎</span>
          <h3 className="mt-6 text-2xl font-bold text-brand-950">Nuestra misión</h3>
          <p className="mt-3 leading-7 text-slate-600">Crear software de calidad, claro y a la medida, que ayude a nuestros clientes con sus necesidades y su crecimiento.</p>
        </article>
        <article className="rounded-3xl border border-slate-200 bg-white p-8 shadow-sm sm:p-10">
          <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-mint-100 text-xl text-brand-700" aria-hidden="true">↗</span>
          <h3 className="mt-6 text-2xl font-bold text-brand-950">Nuestra visión</h3>
          <p className="mt-3 leading-7 text-slate-600">Ser un estudio de desarrollo de software reconocido y preferido por los pequeños emprendedores de Colombia por su calidad técnica y su trato cercano.</p>
        </article>
      </div>
    </section>
  </main>
);

export default Nosotros;
