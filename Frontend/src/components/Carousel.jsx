import { useEffect, useState } from "react";
import slides from "../data/slides";

const Carousel = () => {
  const [currentIndex, setCurrentIndex] = useState(0);
  const total = slides.length;
  const currentSlide = slides[currentIndex];

  const previousSlide = () => setCurrentIndex((i) => (i === 0 ? total - 1 : i - 1));
  const nextSlide = () => setCurrentIndex((i) => (i + 1) % total);

  // Avance automático cada 5 s. Se reinicia al cambiar de imagen,
  // así un clic manual no provoca un salto inmediato.
  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentIndex((i) => (i + 1) % total);
    }, 5000);
    return () => clearInterval(interval);
  }, [currentIndex, total]);

  return (
    <section className="mx-auto max-w-7xl px-5 py-12 sm:px-8 lg:px-10 lg:py-16" aria-label="Carrusel de servicios">
      <div className="relative h-[360px] overflow-hidden rounded-3xl bg-brand-950 shadow-2xl shadow-brand-900/15 sm:h-[440px] lg:h-[520px]">
        <img key={currentSlide.id} src={currentSlide.image} alt={currentSlide.title} className="carousel-fade h-full w-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-t from-slate-950/90 via-slate-950/20 to-transparent" />
        <div className="absolute inset-x-0 bottom-0 p-6 text-white sm:p-10 lg:p-14">
          <span className="mb-3 inline-flex rounded-full border border-white/25 bg-white/10 px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-mint-100 backdrop-blur">
            Soluciones CloudWare
          </span>
          <h3 className="mb-2 max-w-2xl text-3xl font-bold tracking-tight text-white sm:text-4xl lg:text-5xl">{currentSlide.title}</h3>
          <p className="mb-4 max-w-xl text-base leading-relaxed text-slate-100 sm:text-lg">{currentSlide.description}</p>
          <span className="text-sm text-slate-300">0{currentIndex + 1} <span aria-hidden="true">/</span> {String(total).padStart(2, "0")}</span>
        </div>

        <button className="absolute left-3 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-full border border-white/30 bg-slate-950/30 text-xl text-white backdrop-blur transition hover:bg-white hover:text-brand-950 sm:left-6 sm:h-12 sm:w-12" onClick={previousSlide} aria-label="Imagen anterior">
          &#8592;
        </button>
        <button className="absolute right-3 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-full border border-white/30 bg-slate-950/30 text-xl text-white backdrop-blur transition hover:bg-white hover:text-brand-950 sm:right-6 sm:h-12 sm:w-12" onClick={nextSlide} aria-label="Imagen siguiente">
          &#8594;
        </button>
      </div>

      <div className="mt-5 flex justify-center gap-2.5">
        {slides.map((slide, index) => (
          <button
            key={slide.id}
            className={`h-2.5 rounded-full transition-all ${currentIndex === index ? "w-8 bg-brand-700" : "w-2.5 bg-slate-300 hover:bg-brand-400"}`}
            onClick={() => setCurrentIndex(index)}
            aria-label={`Mostrar imagen ${index + 1}: ${slide.title}`}
            aria-current={currentIndex === index ? "true" : undefined}
          />
        ))}
      </div>
    </section>
  );
};

export default Carousel;
