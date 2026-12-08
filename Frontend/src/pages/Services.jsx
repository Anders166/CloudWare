import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import CatalogImage from "../components/catalog/CatalogImage";
import { formatCatalogPrice } from "../data/catalogVisuals";
import useCart from "../context/useCart";
import { fetchServices } from "../services/catalogService";

export default function Services() {
  const navigate = useNavigate();
  const { addServiceRequest } = useCart();
  const [services, setServices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const requestService = (service) => {
    addServiceRequest(service);
    navigate("/carrito");
  };

  useEffect(() => {
    let active = true;
    fetchServices()
      .then((result) => {
        if (active) setServices(result);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <main>
      <section className="bg-brand-950">
        <div className="mx-auto max-w-7xl px-5 py-16 sm:px-8 sm:py-20 lg:px-10">
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-mint-400">Servicios CloudWare</p>
          <h1 className="mt-4 max-w-3xl text-4xl font-bold tracking-tight text-white sm:text-5xl">Experiencia y tecnología a tu medida.</h1>
          <p className="mt-5 max-w-2xl text-lg leading-8 text-slate-300">
            Diseñamos, construimos y acompañamos soluciones digitales para que tu equipo pueda enfocarse en lo que más importa.
          </p>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-5 py-12 sm:px-8 lg:px-10 lg:py-16">
        <div className="max-w-2xl">
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-brand-700">Cómo podemos ayudarte</p>
          <h2 className="mt-2 text-3xl font-bold tracking-tight text-brand-950">Servicios para cada etapa de tu proyecto</h2>
        </div>
        {error && <p className="mt-7 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-800" role="alert">{error}</p>}
        {loading && <p className="py-12 text-center text-slate-600" role="status">Cargando servicios...</p>}
        {!loading && !error && services.length === 0 && (
          <div className="mt-8 rounded-3xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
            <h3 className="text-xl font-bold text-brand-950">Cuéntanos qué necesitas</h3>
            <p className="mx-auto mt-2 max-w-lg text-slate-600">Estamos listos para conversar sobre un servicio hecho a la medida de tu negocio.</p>
            <Link className="mt-6 inline-flex rounded-full bg-brand-700 px-5 py-3 text-sm font-bold text-white hover:bg-brand-900" to="/contacto">Hablar con el equipo</Link>
          </div>
        )}
        {!loading && !error && services.length > 0 && (
          <div className="mt-8 grid gap-6 md:grid-cols-2 xl:grid-cols-3">
            {services.map((service) => (
              <article className="flex h-full flex-col overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm transition hover:-translate-y-1 hover:shadow-xl" key={service.id_servicio}>
                <Link className="group relative block overflow-hidden bg-brand-50" to={`/servicios/${service.id_servicio}`}>
                  <CatalogImage item={service} alt={`Imagen ilustrativa de ${service.nombre}`} className="h-56 w-full object-cover transition duration-500 group-hover:scale-105" />
                  <span className="absolute left-4 top-4 rounded-full bg-white/95 px-3 py-1 text-xs font-bold text-brand-800 shadow-sm">{service.categoria}</span>
                </Link>
                <div className="flex flex-1 flex-col p-5 sm:p-6">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Servicio · {service.codigo}</p>
                  <h2 className="mt-2 text-xl font-bold text-brand-950">
                    <Link className="hover:text-brand-700" to={`/servicios/${service.id_servicio}`}>{service.nombre}</Link>
                  </h2>
                  <p className="mt-3 flex-1 text-sm leading-6 text-slate-600">{service.descripcion || "Una solución profesional diseñada alrededor de los objetivos de tu negocio."}</p>
                  <p className="mt-5 text-lg font-extrabold text-brand-950">{formatCatalogPrice(service.precio_base, service.moneda)}</p>
                  <div className="mt-5 grid gap-2 sm:grid-cols-2">
                    <Link className="rounded-xl border border-brand-200 px-3 py-3 text-center text-sm font-bold text-brand-700 transition hover:bg-brand-50" to={`/servicios/${service.id_servicio}`}>
                      Ver detalles
                    </Link>
                    <button className="rounded-xl bg-brand-700 px-3 py-3 text-center text-sm font-bold text-white transition hover:bg-brand-900" type="button" onClick={() => requestService(service)}>
                      Solicitar servicio
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
