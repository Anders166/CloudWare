import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import CatalogImage from "../components/catalog/CatalogImage";
import useCart from "../context/useCart";
import { formatCatalogPrice, splitCatalogLines } from "../data/catalogVisuals";
import { fetchProduct } from "../services/catalogService";

export default function ProductDetail() {
  const { productId } = useParams();
  const [result, setResult] = useState(null);
  const [quantity, setQuantity] = useState(1);
  const [notice, setNotice] = useState("");
  const { addToCart } = useCart();

  useEffect(() => {
    let active = true;
    fetchProduct(productId)
      .then((result) => {
        if (active) {
          setResult({ productId, product: result, error: "" });
          setQuantity(1);
        }
      })
      .catch((requestError) => {
        if (active) setResult({ productId, product: null, error: requestError.message });
      });
    return () => {
      active = false;
    };
  }, [productId]);

  const loading = !result || result.productId !== productId;
  const product = loading ? null : result.product;
  const error = loading ? "" : result.error;
  if (loading) return <main className="mx-auto w-full max-w-7xl px-5 py-16 text-slate-600 sm:px-8" role="status">Cargando producto...</main>;
  if (error || !product) {
    return (
      <main className="mx-auto w-full max-w-7xl px-5 py-16 sm:px-8">
        <p className="rounded-xl bg-red-50 px-4 py-3 text-red-800" role="alert">{error || "No se encontró el producto."}</p>
        <Link className="mt-6 inline-flex font-bold text-brand-700 hover:text-brand-950" to="/productos">← Volver a productos</Link>
      </main>
    );
  }

  const available = Number(product.existencias) > 0;
  const features = splitCatalogLines(product.caracteristicas);
  const handleAdd = () => {
    const added = addToCart(product, quantity);
    setNotice(added
      ? {
        type: "success",
        message: quantity === 1
          ? `${product.nombre} se agregó al carrito.`
          : `Se agregaron ${quantity} unidades de ${product.nombre} al carrito.`,
      }
      : { type: "error", message: "La cantidad solicitada supera las existencias disponibles." });
  };

  return (
    <main>
      <section className="mx-auto max-w-7xl px-5 py-10 sm:px-8 lg:px-10 lg:py-14">
        <Link className="text-sm font-bold text-brand-700 hover:text-brand-950" to="/productos">← Volver al catálogo</Link>
        <div className="mt-7 grid gap-9 lg:grid-cols-2 lg:gap-14">
          <div className="overflow-hidden rounded-3xl bg-brand-50 shadow-sm">
            <CatalogImage key={product.id_producto} item={product} alt={`Imagen de ${product.nombre}`} className="h-full min-h-72 max-h-[34rem] w-full object-cover" />
          </div>
          <div className="flex flex-col justify-center">
            <span className="w-fit rounded-full bg-brand-50 px-3 py-1.5 text-xs font-bold uppercase tracking-wide text-brand-700">{product.categoria}</span>
            <p className="mt-5 text-sm font-semibold text-slate-500">Código {product.codigo}</p>
            <h1 className="mt-2 text-3xl font-bold tracking-tight text-brand-950 sm:text-4xl">{product.nombre}</h1>
            <p className="mt-5 text-base leading-7 text-slate-600">{product.descripcion || "Una solución digital pensada para acompañar el crecimiento de tu negocio."}</p>
            <p className="mt-6 text-3xl font-extrabold text-brand-950">{formatCatalogPrice(product.precio, product.moneda)}</p>
            <p className={`mt-3 text-sm font-semibold ${available ? "text-emerald-700" : "text-slate-500"}`}>
              {available ? `${product.existencias} unidades disponibles` : "Agotado temporalmente"}
            </p>

            {features.length > 0 && (
              <section className="mt-7 border-t border-slate-200 pt-6">
                <h2 className="text-lg font-bold text-brand-950">Características</h2>
                <ul className="mt-3 space-y-2 text-sm leading-6 text-slate-600">
                  {features.map((feature) => <li className="flex gap-2" key={feature}><span className="font-bold text-brand-600" aria-hidden="true">✓</span>{feature}</li>)}
                </ul>
              </section>
            )}

            <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-end">
              <label className="text-sm font-semibold text-slate-700">
                Cantidad
                <input
                  className="mt-1 block w-28 rounded-xl border border-slate-300 px-3 py-3 outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                  type="number"
                  min="1"
                  max={product.existencias}
                  step="1"
                  value={quantity}
                  disabled={!available}
                  onChange={(event) => {
                    const value = Number(event.target.value);
                    setQuantity(Number.isInteger(value) ? Math.min(Math.max(1, value), Number(product.existencias)) : 1);
                  }}
                />
              </label>
              <button
                className="rounded-xl bg-brand-700 px-6 py-3 text-sm font-bold text-white transition hover:bg-brand-900 disabled:cursor-not-allowed disabled:bg-slate-300"
                type="button"
                disabled={!available}
                onClick={handleAdd}
              >
                Agregar al carrito
              </button>
            </div>
            {notice && <p className={`mt-4 rounded-xl px-4 py-3 text-sm font-semibold ${notice.type === "error" ? "bg-red-50 text-red-800" : "bg-emerald-50 text-emerald-800"}`} role={notice.type === "error" ? "alert" : "status"}>{notice.message}</p>}
          </div>
        </div>
      </section>
    </main>
  );
}
