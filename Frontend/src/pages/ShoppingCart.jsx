import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ApiError } from "../services/authService";
import CatalogImage from "../components/catalog/CatalogImage";
import useCart from "../context/useCart";
import { formatCatalogPrice } from "../data/catalogVisuals";
import { fetchProduct, fetchService } from "../services/catalogService";

export default function ShoppingCart() {
  const navigate = useNavigate();
  const {
    items,
    serviceRequests,
    itemCount,
    totalsByCurrency,
    updateQuantity,
    removeFromCart,
    refreshProduct,
    removeServiceRequest,
    refreshService,
    quotedServices,
  } = useCart();
  const [checking, setChecking] = useState(false);
  const [unavailableIds, setUnavailableIds] = useState([]);
  const [notice, setNotice] = useState(null);

  const updateItemQuantity = (productId, quantity) => {
    setNotice(null);
    updateQuantity(productId, quantity);
  };

  const removeItem = (productId) => {
    setNotice(null);
    setUnavailableIds((current) => current.filter((id) => id !== `product:${productId}`));
    removeFromCart(productId);
  };

  const removeService = (serviceId) => {
    setNotice(null);
    setUnavailableIds((current) => current.filter((id) => id !== `service:${serviceId}`));
    removeServiceRequest(serviceId);
  };

  const checkAvailability = async () => {
    if (items.length + serviceRequests.length === 0) return;

    setChecking(true);
    setNotice(null);
    try {
      const results = await Promise.all([
        ...items.map(async ({ product, quantity }) => {
          try {
            const currentProduct = await fetchProduct(product.id_producto);
            refreshProduct(currentProduct);
            return {
              id: `product:${product.id_producto}`,
              type: "product",
              name: currentProduct.nombre,
              available: currentProduct.existencias >= quantity,
              quantity,
              stock: currentProduct.existencias,
            };
          } catch (error) {
            if (error instanceof ApiError && error.status === 404) {
              return {
                id: `product:${product.id_producto}`,
                type: "product",
                name: product.nombre,
                available: false,
                quantity,
                stock: 0,
              };
            }
            throw error;
          }
        }),
        ...serviceRequests.map(async ({ service }) => {
          try {
            const currentService = await fetchService(service.id_servicio);
            refreshService(currentService);
            return {
              id: `service:${service.id_servicio}`,
              type: "service",
              name: currentService.nombre,
              available: true,
            };
          } catch (error) {
            if (error instanceof ApiError && error.status === 404) {
              return {
                id: `service:${service.id_servicio}`,
                type: "service",
                name: service.nombre,
                available: false,
              };
            }
            throw error;
          }
        }),
      ]);

      const issues = results.filter((result) => !result.available);
      setUnavailableIds(issues.map((item) => item.id));
      if (issues.length > 0) {
        const messages = issues.map((item) => (
          item.type === "product" && item.stock > 0
            ? `${item.name}: solicitaste ${item.quantity} y solo quedan ${item.stock}.`
            : `${item.name}: ya no está disponible.`
        ));
        setNotice({ type: "error", message: messages.join(" ") });
        return;
      }

      navigate("/checkout");
    } catch (error) {
      setUnavailableIds([]);
      setNotice({ type: "error", message: error.message });
    } finally {
      setChecking(false);
    }
  };

  return (
    <main>
      <section className="bg-brand-950">
        <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-mint-400">Antes de finalizar</p>
          <h1 className="mt-3 text-4xl font-bold tracking-tight text-white sm:text-5xl">Tu carrito de compras</h1>
          <p className="mt-4 max-w-2xl leading-7 text-slate-300">Revisa los productos, servicios y cantidades. Confirmaremos disponibilidad antes de continuar al checkout.</p>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-5 py-10 sm:px-8 lg:px-10 lg:py-14">
        {items.length + serviceRequests.length === 0 ? (
          <div className="rounded-3xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
            <p className="text-sm font-bold uppercase tracking-wide text-brand-700">Carrito vacío</p>
            <h2 className="mt-3 text-2xl font-bold text-brand-950">Todavía no has agregado productos ni servicios.</h2>
            <p className="mx-auto mt-3 max-w-lg text-slate-600">Puedes seguir explorando; lo que agregues permanecerá guardado al navegar por el sitio.</p>
            <div className="mt-6 flex flex-wrap justify-center gap-3">
              <Link className="inline-flex rounded-full bg-brand-700 px-5 py-3 text-sm font-bold text-white transition hover:bg-brand-900" to="/productos">Explorar productos</Link>
              <Link className="inline-flex rounded-full border border-brand-200 px-5 py-3 text-sm font-bold text-brand-700 transition hover:bg-brand-50" to="/servicios">Explorar servicios</Link>
            </div>
          </div>
        ) : (
          <div className="grid items-start gap-8 lg:grid-cols-[1fr_21rem]">
            <div className="space-y-8">
            {items.length > 0 && <section aria-label="Productos seleccionados" className="space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-bold text-brand-950">Productos seleccionados</h2>
                <span className="text-sm text-slate-500">{itemCount} elemento{itemCount === 1 ? "" : "s"}</span>
              </div>
              {items.map(({ product, quantity }) => {
                const unavailable = unavailableIds.includes(`product:${product.id_producto}`);
                const subtotal = Number(product.precio) * quantity;
                return (
                  <article className="grid gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-[7rem_1fr_auto] sm:items-center sm:p-5" key={product.id_producto}>
                    <CatalogImage
                      item={product}
                      alt={`Imagen de ${product.nombre}`}
                      className="h-28 w-full rounded-xl object-cover sm:h-24 sm:w-28"
                    />
                    <div className="min-w-0">
                      <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">{product.categoria}</p>
                      <h3 className="mt-1 truncate text-lg font-bold text-brand-950">{product.nombre}</h3>
                      <p className="mt-1 text-sm text-slate-600">{formatCatalogPrice(product.precio, product.moneda)} por unidad</p>
                      <p className={`mt-2 text-xs font-semibold ${unavailable ? "text-red-700" : "text-slate-500"}`}>
                        {unavailable
                          ? "No disponible; elimínalo o vuelve a consultar."
                          : `${product.existencias} disponibles en la última consulta.`}
                      </p>
                    </div>
                    <div className="flex items-center justify-between gap-4 sm:flex-col sm:items-end">
                      <div className="flex items-center rounded-xl border border-slate-300">
                        <button
                          className="h-10 w-10 rounded-l-xl text-lg font-bold text-brand-800 transition hover:bg-brand-50 disabled:cursor-not-allowed disabled:text-slate-300"
                          type="button"
                          aria-label={`Disminuir cantidad de ${product.nombre}`}
                          disabled={checking || quantity <= 1 || Number(product.existencias) <= 0}
                          onClick={() => updateItemQuantity(product.id_producto, quantity - 1)}
                        >
                          −
                        </button>
                        <input
                          className="h-10 w-12 border-x border-slate-200 text-center text-sm font-semibold text-slate-800 outline-none"
                          aria-label={`Cantidad de ${product.nombre}`}
                          type="number"
                          min="1"
                          max={product.existencias}
                          step="1"
                          value={quantity}
                          disabled={checking || Number(product.existencias) <= 0}
                          onChange={(event) => {
                            const value = Number(event.target.value);
                            if (Number.isInteger(value) && value >= 1) {
                              updateItemQuantity(product.id_producto, value);
                            }
                          }}
                        />
                        <button
                          className="h-10 w-10 rounded-r-xl text-lg font-bold text-brand-800 transition hover:bg-brand-50 disabled:cursor-not-allowed disabled:text-slate-300"
                          type="button"
                          aria-label={`Aumentar cantidad de ${product.nombre}`}
                          disabled={checking || unavailable || quantity >= product.existencias}
                          onClick={() => updateItemQuantity(product.id_producto, quantity + 1)}
                        >
                          +
                        </button>
                      </div>
                      <div className="text-right">
                        <p className="text-sm font-extrabold text-brand-950">{formatCatalogPrice(subtotal, product.moneda)}</p>
                        <button
                          className="mt-1 text-xs font-semibold text-red-700 transition hover:underline disabled:opacity-50"
                          type="button"
                          disabled={checking}
                          onClick={() => removeItem(product.id_producto)}
                        >
                          Eliminar
                        </button>
                      </div>
                    </div>
                  </article>
                );
              })}
            </section>}
            {serviceRequests.length > 0 && (
              <section aria-label="Servicios solicitados" className="space-y-4">
                <h2 className="text-xl font-bold text-brand-950">Servicios solicitados</h2>
                {serviceRequests.map(({ service }) => {
                  const unavailable = unavailableIds.includes(`service:${service.id_servicio}`);
                  return (
                    <article className="grid gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-[7rem_1fr_auto] sm:items-center sm:p-5" key={service.id_servicio}>
                      <CatalogImage item={service} alt={`Imagen de ${service.nombre}`} className="h-28 w-full rounded-xl object-cover sm:h-24 sm:w-28" />
                      <div>
                        <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">{service.categoria}</p>
                        <h3 className="mt-1 text-lg font-bold text-brand-950">{service.nombre}</h3>
                        <p className="mt-1 text-sm text-slate-600">{formatCatalogPrice(service.precio_base, service.moneda)}</p>
                        <p className={`mt-2 text-xs font-semibold ${unavailable ? "text-red-700" : "text-slate-500"}`}>
                          {unavailable ? "Este servicio ya no está disponible." : "Servicio sujeto a confirmación de alcance."}
                        </p>
                      </div>
                      <button className="text-left text-xs font-semibold text-red-700 transition hover:underline sm:text-right" type="button" disabled={checking} onClick={() => removeService(service.id_servicio)}>
                        Eliminar
                      </button>
                    </article>
                  );
                })}
              </section>
            )}
            <Link className="inline-flex py-2 text-sm font-bold text-brand-700 hover:text-brand-950" to="/productos">
              ← Seguir explorando el catálogo
            </Link>
            </div>

            <aside className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
              <h2 className="text-xl font-bold text-brand-950">Resumen de compra</h2>
              <p className="mt-1 text-sm text-slate-500">Los valores se muestran en la moneda de cada producto o servicio.</p>
              <div className="mt-5 space-y-4">
                {Object.entries(totalsByCurrency).map(([currency, subtotal]) => (
                  <div className="space-y-2 border-b border-slate-100 pb-4" key={currency}>
                    <p className="flex justify-between gap-3 text-sm text-slate-600">
                      <span>Subtotal ({currency})</span><span className="font-semibold text-slate-800">{formatCatalogPrice(subtotal, currency)}</span>
                    </p>
                    <p className="flex justify-between gap-3 text-sm text-slate-600">
                      <span>Costos adicionales</span><span className="font-semibold text-slate-800">{formatCatalogPrice(0, currency)}</span>
                    </p>
                    <p className="flex justify-between gap-3 text-base font-extrabold text-brand-950">
                      <span>Total ({currency})</span><span>{formatCatalogPrice(subtotal, currency)}</span>
                    </p>
                  </div>
                ))}
                {quotedServices > 0 && (
                  <p className="rounded-xl bg-amber-50 px-3 py-2 text-sm leading-5 text-amber-900">
                    {quotedServices} servicio{quotedServices === 1 ? "" : "s"} requiere{quotedServices === 1 ? "" : "n"} cotización y no está{quotedServices === 1 ? "" : "n"} incluido{quotedServices === 1 ? "" : "s"} en el subtotal.
                  </p>
                )}
              </div>
              <p className="mt-4 text-xs leading-5 text-slate-500">Los productos digitales no tienen cargos de envío. Cualquier servicio o costo adicional se confirma en la cotización.</p>
              <button
                className="mt-6 w-full rounded-xl bg-brand-700 px-4 py-3.5 text-sm font-bold text-white transition hover:bg-brand-900 disabled:cursor-not-allowed disabled:bg-slate-300"
                type="button"
                disabled={checking || items.length + serviceRequests.length === 0}
                onClick={checkAvailability}
              >
                {checking ? "Verificando existencias..." : "Finalizar compra"}
              </button>
              {notice && (
                <p className={`mt-4 rounded-xl px-4 py-3 text-sm leading-6 ${notice.type === "error" ? "bg-red-50 text-red-800" : "bg-emerald-50 text-emerald-800"}`} role={notice.type === "error" ? "alert" : "status"}>
                  {notice.message}
                </p>
              )}
            </aside>
          </div>
        )}
      </section>
    </main>
  );
}
