import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import CatalogImage from "../components/catalog/CatalogImage";
import { formatCatalogPrice, splitCatalogLines } from "../data/catalogVisuals";
import useCart from "../context/useCart";
import { fetchService } from "../services/catalogService";

export default function ServiceDetail() {
  const { serviceId } = useParams();
  const navigate = useNavigate();
  const { addServiceRequest } = useCart();
  const [result, setResult] = useState(null);

  useEffect(() => {
    let active = true;
    fetchService(serviceId)
      .then((result) => {
        if (active) setResult({ serviceId, service: result, error: "" });
      })
      .catch((requestError) => {
        if (active) setResult({ serviceId, service: null, error: requestError.message });
      });
    return () => {
      active = false;
    };
  }, [serviceId]);

  const loading = !result || result.serviceId !== serviceId;
  const service = loading ? null : result.service;
  const error = loading ? "" : result.error;
  if (loading) return <main className="mx-auto w-full max-w-7xl px-5 py-16 text-slate-600 sm:px-8" role="status">Cargando servicio...</main>;
  if (error || !service) {
    return (
      <main className="mx-auto w-full max-w-7xl px-5 py-16 sm:px-8">
        <p className="rounded-xl bg-red-50 px-4 py-3 text-red-800" role="alert">{error || "No se encontró el servicio."}</p>
        <Link className="mt-6 inline-flex font-bold text-brand-700 hover:text-brand-950" to="/servicios">← Volver a servicios</Link>
      </main>
    );
  }

  const features = splitCatalogLines(service.caracteristicas);
  const conditions = splitCatalogLines(service.condiciones);
  const requestService = () => {
    addServiceRequest(service);
    navigate("/carrito");
  };

  return (
    <main>
      <section className="mx-auto max-w-7xl px-5 py-10 sm:px-8 lg:px-10 lg:py-14">
        <Link className="text-sm font-bold text-brand-700 hover:text-brand-950" to="/servicios">← Volver a servicios</Link>
        <div className="mt-7 grid gap-9 lg:grid-cols-2 lg:gap-14">
          <div className="overflow-hidden rounded-3xl bg-brand-50 shadow-sm">
            <CatalogImage key={service.id_servicio} item={service} alt={`Imagen ilustrativa de ${service.nombre}`} className="h-full min-h-72 max-h-[34rem] w-full object-cover" />
          </div>
          <div className="flex flex-col justify-center">
            <span className="w-fit rounded-full bg-brand-50 px-3 py-1.5 text-xs font-bold uppercase tracking-wide text-brand-700">{service.categoria}</span>
            <p className="mt-5 text-sm font-semibold text-slate-500">Servicio · {service.codigo}</p>
            <h1 className="mt-2 text-3xl font-bold tracking-tight text-brand-950 sm:text-4xl">{service.nombre}</h1>
            <p className="mt-5 text-base leading-7 text-slate-600">{service.descripcion || "Un servicio profesional diseñado alrededor de los objetivos de tu negocio."}</p>
            <p className="mt-6 text-3xl font-extrabold text-brand-950">{formatCatalogPrice(service.precio_base, service.moneda)}</p>

            {features.length > 0 && (
              <section className="mt-7 border-t border-slate-200 pt-6">
                <h2 className="text-lg font-bold text-brand-950">Qué incluye</h2>
                <ul className="mt-3 space-y-2 text-sm leading-6 text-slate-600">
                  {features.map((feature) => <li className="flex gap-2" key={feature}><span className="font-bold text-brand-600" aria-hidden="true">✓</span>{feature}</li>)}
                </ul>
              </section>
            )}

            {conditions.length > 0 && (
              <section className="mt-6 border-t border-slate-200 pt-6">
                <h2 className="text-lg font-bold text-brand-950">Condiciones de prestación</h2>
                <ul className="mt-3 list-disc space-y-2 pl-5 text-sm leading-6 text-slate-600">
                  {conditions.map((condition) => <li key={condition}>{condition}</li>)}
                </ul>
              </section>
            )}

            <button className="mt-8 inline-flex w-fit items-center justify-center rounded-full bg-brand-700 px-6 py-3.5 text-sm font-bold text-white shadow-sm transition hover:bg-brand-900" type="button" onClick={requestService}>
              Solicitar este servicio <span className="ml-2" aria-hidden="true">→</span>
            </button>
          </div>
        </div>
      </section>
    </main>
  );
}
