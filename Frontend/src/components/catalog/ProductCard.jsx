import { Link } from "react-router-dom";
import CatalogImage from "./CatalogImage";
import { formatCatalogPrice } from "../../data/catalogVisuals";

export default function ProductCard({ product, onAdd }) {
  const available = Number(product.existencias) > 0;

  return (
    <article className="flex h-full flex-col overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm transition hover:-translate-y-1 hover:shadow-xl">
      <Link to={`/productos/${product.id_producto}`} className="group relative block overflow-hidden bg-brand-50">
        <CatalogImage
          item={product}
          alt={`Imagen de ${product.nombre}`}
          className="h-56 w-full object-cover transition duration-500 group-hover:scale-105"
        />
        <span className="absolute left-4 top-4 rounded-full bg-white/95 px-3 py-1 text-xs font-bold text-brand-800 shadow-sm">
          {product.categoria}
        </span>
      </Link>
      <div className="flex flex-1 flex-col p-5 sm:p-6">
        <div className="flex items-start justify-between gap-3">
          <h2 className="text-xl font-bold text-brand-950">
            <Link className="transition hover:text-brand-700" to={`/productos/${product.id_producto}`}>
              {product.nombre}
            </Link>
          </h2>
          <span className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-bold ${available ? "bg-emerald-50 text-emerald-700" : "bg-slate-100 text-slate-600"}`}>
            {available ? "Disponible" : "Agotado"}
          </span>
        </div>
        <p className="mt-3 line-clamp-3 flex-1 text-sm leading-6 text-slate-600">
          {product.descripcion || "Conoce las características de este producto digital."}
        </p>
        <div className="mt-5 flex items-end justify-between gap-3">
          <div>
            <p className="text-xs font-medium text-slate-500">Precio</p>
            <p className="mt-1 text-lg font-extrabold text-brand-950">{formatCatalogPrice(product.precio, product.moneda)}</p>
            <p className="mt-1 text-xs text-slate-500">{available ? `${product.existencias} disponibles` : "Sin existencias"}</p>
          </div>
          <Link className="text-sm font-bold text-brand-700 hover:text-brand-950" to={`/productos/${product.id_producto}`}>
            Ver detalles <span aria-hidden="true">→</span>
          </Link>
        </div>
        <button
          className="mt-5 w-full rounded-xl bg-brand-700 px-4 py-3 text-sm font-bold text-white transition hover:bg-brand-900 disabled:cursor-not-allowed disabled:bg-slate-300"
          type="button"
          disabled={!available}
          onClick={() => onAdd(product)}
        >
          {available ? "Agregar al carrito" : "No disponible"}
        </button>
      </div>
    </article>
  );
}
