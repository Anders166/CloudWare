import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import CatalogImage from "../components/catalog/CatalogImage";
import useAuth from "../context/useAuth";
import useCart from "../context/useCart";
import { formatCatalogPrice } from "../data/catalogVisuals";
import { ApiError } from "../services/authService";
import { fetchProduct, fetchService } from "../services/catalogService";
import { createPaymentCheckout } from "../services/paymentService";

function createCheckoutEmail(customer, items, services, totalsByCurrency, requiresDelivery) {
  const productLines = items.map(({ product, quantity }) => (
    `Producto: ${product.nombre} (${product.codigo}) x ${quantity} — ${formatCatalogPrice(Number(product.precio) * quantity, product.moneda)}`
  ));
  const serviceLines = services.map(({ service }) => (
    `Servicio: ${service.nombre} (${service.codigo}) — ${formatCatalogPrice(service.precio_base, service.moneda)}`
  ));
  const totals = Object.entries(totalsByCurrency)
    .map(([currency, total]) => `Subtotal ${currency}: ${formatCatalogPrice(total, currency)}`);
  const delivery = requiresDelivery
    ? `Dirección: ${customer.address}\nCiudad: ${customer.city}\nDepartamento: ${customer.department}`
    : `Ciudad: ${customer.city}\nDepartamento: ${customer.department}\nEntrega: Producto digital, sin envío físico`;
  const subject = encodeURIComponent("Solicitud de compra CloudWare");
  const body = encodeURIComponent([
    "Hola, quiero continuar con esta solicitud de compra:",
    "",
    `Cliente: ${customer.fullName}`,
    `Correo: ${customer.email}`,
    `Teléfono: ${customer.phone}`,
    delivery,
    "",
    ...productLines,
    ...serviceLines,
    "",
    ...totals,
    requiresDelivery ? "El costo de envío debe confirmarse." : "",
    "Por favor, confirmen el pago y los pasos siguientes.",
  ].filter(Boolean).join("\n"));
  return `mailto:cloudware@email.com?subject=${subject}&body=${body}`;
}

function initialCustomer(user) {
  return {
    fullName: [user?.nombres, user?.apellidos].filter(Boolean).join(" "),
    email: user?.email || "",
    phone: user?.telefono || "",
    address: user?.direccion || "",
    city: "",
    department: "",
    requiresDelivery: false,
  };
}

function createRequestKey() {
  const bytes = new Uint8Array(24);
  window.crypto.getRandomValues(bytes);
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

function CheckoutForm({ user, token }) {
  const navigate = useNavigate();
  const {
    items,
    serviceRequests,
    totalsByCurrency,
    quotedServices,
    refreshProduct,
    refreshService,
    clearCart,
  } = useCart();
  const [customer, setCustomer] = useState(() => initialCustomer(user));
  const [checking, setChecking] = useState(false);
  const [creatingPayment, setCreatingPayment] = useState(false);
  const [checkoutReady, setCheckoutReady] = useState(false);
  const [notice, setNotice] = useState(null);
  const [availabilityIssues, setAvailabilityIssues] = useState([]);
  const paymentRequestKey = useRef(null);
  const paymentAttemptInProgress = useRef(false);
  const orderCount = items.length + serviceRequests.length;
  const hasPendingCosts = quotedServices > 0 || customer.requiresDelivery;
  const currencies = Object.keys(totalsByCurrency);
  const paymentEligible = !hasPendingCosts
    && currencies.length === 1
    && currencies[0] === "COP"
    && totalsByCurrency.COP > 0;

  const handleChange = (event) => {
    const { checked, name, type, value } = event.target;
    const nextValue = type === "checkbox"
      ? checked
      : name === "phone"
        ? value.replace(/\D/g, "").slice(0, 20)
        : value;
    setCustomer((current) => ({
      ...current,
      [name]: nextValue,
    }));
    setCheckoutReady(false);
    setNotice(null);
    paymentRequestKey.current = null;
  };

  const verifyAvailability = async (event) => {
    event.preventDefault();
    setChecking(true);
    setCheckoutReady(false);
    setNotice(null);
    setAvailabilityIssues([]);

    try {
      const results = await Promise.all([
        ...items.map(async ({ product, quantity }) => {
          try {
            const latestProduct = await fetchProduct(product.id_producto);
            refreshProduct(latestProduct);
            return latestProduct.existencias >= quantity
              ? null
              : `${latestProduct.nombre}: quedan ${latestProduct.existencias} y solicitas ${quantity}.`;
          } catch (error) {
            if (error instanceof ApiError && error.status === 404) {
              return `${product.nombre}: ya no está disponible.`;
            }
            throw error;
          }
        }),
        ...serviceRequests.map(async ({ service }) => {
          try {
            const latestService = await fetchService(service.id_servicio);
            refreshService(latestService);
            return null;
          } catch (error) {
            if (error instanceof ApiError && error.status === 404) {
              return `${service.nombre}: ya no está disponible.`;
            }
            throw error;
          }
        }),
      ]);
      const issues = results.filter(Boolean);
      if (issues.length > 0) {
        setAvailabilityIssues(issues);
        setNotice({ type: "error", message: "Revisa la disponibilidad de los elementos indicados antes de continuar." });
        return;
      }

      setCheckoutReady(true);
      setNotice({ type: "success", message: "Datos y disponibilidad verificados. Puedes continuar al pago seguro." });
    } catch (error) {
      setNotice({ type: "error", message: error.message });
    } finally {
      setChecking(false);
    }
  };

  const startPayment = async () => {
    if (paymentAttemptInProgress.current) return;
    paymentAttemptInProgress.current = true;
    paymentRequestKey.current ||= createRequestKey();
    setCreatingPayment(true);
    setNotice(null);
    try {
      const checkout = await createPaymentCheckout({
        full_name: customer.fullName,
        email: customer.email,
        phone: customer.phone,
        address: customer.requiresDelivery ? customer.address : null,
        city: customer.city,
        department: customer.department,
        request_key: paymentRequestKey.current,
        items: [
          ...items.map(({ product, quantity }) => ({
            item_type: "product",
            item_id: product.id_producto,
            quantity,
          })),
          ...serviceRequests.map(({ service }) => ({
            item_type: "service",
            item_id: service.id_servicio,
            quantity: 1,
          })),
        ],
      }, token);
      clearCart();
      if (!checkout.checkout_fields) {
        const simulatorUrl = new URL(checkout.checkout_url, window.location.origin);
        if (simulatorUrl.origin === window.location.origin) {
          navigate(`${simulatorUrl.pathname}${simulatorUrl.search}${simulatorUrl.hash}`);
          return;
        }
      }
      const gateway = document.createElement("form");
      gateway.method = "POST";
      gateway.action = checkout.checkout_url;
      for (const [name, value] of Object.entries(checkout.checkout_fields || {})) {
        const input = document.createElement("input");
        input.type = "hidden";
        input.name = name;
        input.value = String(value);
        gateway.appendChild(input);
      }
      document.body.appendChild(gateway);
      gateway.submit();
    } catch (error) {
      setNotice({ type: "error", message: error.message });
      setCreatingPayment(false);
      paymentAttemptInProgress.current = false;
    }
  };

  if (orderCount === 0) {
    return (
      <main className="mx-auto w-full max-w-4xl px-5 py-16 sm:px-8">
        <div className="rounded-3xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
          <h1 className="text-2xl font-bold text-brand-950">No hay elementos para comprar.</h1>
          <p className="mt-3 text-slate-600">Agrega productos o solicita servicios para continuar.</p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link className="rounded-full bg-brand-700 px-5 py-3 text-sm font-bold text-white hover:bg-brand-900" to="/productos">Ver productos</Link>
            <Link className="rounded-full border border-brand-200 px-5 py-3 text-sm font-bold text-brand-700 hover:bg-brand-50" to="/servicios">Ver servicios</Link>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main>
      <section className="bg-brand-950">
        <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-mint-400">Revisión final</p>
          <h1 className="mt-3 text-4xl font-bold tracking-tight text-white sm:text-5xl">Checkout</h1>
          <p className="mt-4 max-w-2xl leading-7 text-slate-300">Verifica tus datos y el resumen del pedido. Confirmaremos la disponibilidad antes de preparar la solicitud de compra.</p>
        </div>
      </section>

      <section className="mx-auto grid max-w-7xl items-start gap-8 px-5 py-10 sm:px-8 lg:grid-cols-[1fr_23rem] lg:px-10 lg:py-14">
        <div className="space-y-8">
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
            <h2 className="text-xl font-bold text-brand-950">Datos del cliente</h2>
            <p className="mt-1 text-sm text-slate-500">Usaremos esta información para contactarte sobre el pedido.</p>
            <form className="mt-6 space-y-5" id="checkoutForm" onSubmit={verifyAvailability}>
              <div className="grid gap-4 sm:grid-cols-2">
                <label className="text-sm font-semibold text-slate-700 sm:col-span-2">
                  Nombre completo
                  <input
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2.5 font-normal outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                    name="fullName"
                    type="text"
                    required
                    minLength="2"
                    maxLength="160"
                    autoComplete="name"
                    value={customer.fullName}
                    onChange={handleChange}
                  />
                </label>
                <label className="text-sm font-semibold text-slate-700">
                  Correo electrónico
                  <input
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2.5 font-normal outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                    name="email"
                    type="email"
                    required
                    maxLength="150"
                    autoComplete="email"
                    value={customer.email}
                    onChange={handleChange}
                    readOnly={Boolean(user)}
                  />
                </label>
                <label className="text-sm font-semibold text-slate-700">
                  Número de contacto
                  <input
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2.5 font-normal outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                    name="phone"
                    type="tel"
                    required
                    minLength="7"
                    maxLength="20"
                    pattern="[0-9]{7,20}"
                    title="Ingresa entre 7 y 20 dígitos, incluido el indicativo de país."
                    placeholder="573001234567"
                    autoComplete="tel"
                    value={customer.phone}
                    onChange={handleChange}
                  />
                </label>
                <label className="text-sm font-semibold text-slate-700">
                  Ciudad
                  <input
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2.5 font-normal outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                    name="city"
                    type="text"
                    required
                    minLength="2"
                    maxLength="80"
                    autoComplete="address-level2"
                    value={customer.city}
                    onChange={handleChange}
                  />
                </label>
                <label className="text-sm font-semibold text-slate-700">
                  Departamento
                  <input
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2.5 font-normal outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                    name="department"
                    type="text"
                    required
                    minLength="2"
                    maxLength="80"
                    autoComplete="address-level1"
                    value={customer.department}
                    onChange={handleChange}
                  />
                </label>
                <label className="flex items-start gap-3 rounded-xl bg-brand-50 p-4 text-sm leading-6 text-slate-700 sm:col-span-2">
                  <input
                    className="mt-1 h-4 w-4 rounded border-slate-300 text-brand-700 focus:ring-brand-600"
                    name="requiresDelivery"
                    type="checkbox"
                    checked={customer.requiresDelivery}
                    onChange={handleChange}
                  />
                  <span>Mi pedido requiere entrega física.</span>
                </label>
                {customer.requiresDelivery && (
                  <label className="text-sm font-semibold text-slate-700 sm:col-span-2">
                    Dirección de entrega
                    <textarea
                      className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2.5 font-normal outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                      name="address"
                      rows="2"
                      required
                      minLength="5"
                      maxLength="200"
                      autoComplete="street-address"
                      value={customer.address}
                      onChange={handleChange}
                    />
                  </label>
                )}
              </div>
              <button
                className="w-full rounded-xl bg-brand-700 px-5 py-3.5 text-sm font-bold text-white transition hover:bg-brand-900 disabled:cursor-not-allowed disabled:bg-slate-300 sm:w-auto"
                type="submit"
                disabled={checking}
              >
                {checking ? "Verificando pedido..." : "Verificar pedido y continuar"}
              </button>
            </form>
          </section>

          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
            <div className="flex items-center justify-between gap-3">
              <h2 className="text-xl font-bold text-brand-950">Elementos del pedido</h2>
              <Link className="text-sm font-bold text-brand-700 hover:text-brand-950" to="/carrito">Editar carrito</Link>
            </div>
            <div className="mt-5 space-y-4">
              {items.map(({ product, quantity }) => (
                <article className="flex gap-4 border-b border-slate-100 pb-4 last:border-0 last:pb-0" key={`product-${product.id_producto}`}>
                  <CatalogImage item={product} alt={`Imagen de ${product.nombre}`} className="h-20 w-20 shrink-0 rounded-xl object-cover" />
                  <div className="min-w-0 flex-1">
                    <h3 className="font-bold text-brand-950">{product.nombre}</h3>
                    <p className="mt-1 text-sm text-slate-600">Cantidad: {quantity} · {formatCatalogPrice(product.precio, product.moneda)} c/u</p>
                    <p className="mt-1 text-sm font-semibold text-brand-800">Subtotal: {formatCatalogPrice(Number(product.precio) * quantity, product.moneda)}</p>
                    {availabilityIssues.some((issue) => issue.startsWith(`${product.nombre}:`)) && (
                      <p className="mt-1 text-xs font-semibold text-red-700">Revisa la disponibilidad en el carrito.</p>
                    )}
                  </div>
                </article>
              ))}
              {serviceRequests.map(({ service }) => (
                <article className="flex gap-4 border-b border-slate-100 pb-4 last:border-0 last:pb-0" key={`service-${service.id_servicio}`}>
                  <CatalogImage item={service} alt={`Imagen de ${service.nombre}`} className="h-20 w-20 shrink-0 rounded-xl object-cover" />
                  <div className="min-w-0 flex-1">
                    <h3 className="font-bold text-brand-950">{service.nombre}</h3>
                    <p className="mt-1 text-sm text-slate-600">Servicio solicitado</p>
                    <p className="mt-1 text-sm font-semibold text-brand-800">{formatCatalogPrice(service.precio_base, service.moneda)}</p>
                    {availabilityIssues.some((issue) => issue.startsWith(`${service.nombre}:`)) && (
                      <p className="mt-1 text-xs font-semibold text-red-700">Este servicio ya no está disponible.</p>
                    )}
                  </div>
                </article>
              ))}
            </div>
          </section>
        </div>

        <aside className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
          <h2 className="text-xl font-bold text-brand-950">Resumen del pedido</h2>
          <p className="mt-1 text-sm text-slate-500">Confirma los valores antes de continuar.</p>
          <div className="mt-5 space-y-4">
            {Object.entries(totalsByCurrency).map(([currency, subtotal]) => (
              <div className="space-y-2 border-b border-slate-100 pb-4" key={currency}>
                <p className="flex justify-between gap-3 text-sm text-slate-600">
                  <span>Subtotal ({currency})</span><span className="font-semibold text-slate-800">{formatCatalogPrice(subtotal, currency)}</span>
                </p>
                <p className="flex justify-between gap-3 text-sm text-slate-600">
                  <span>Costos adicionales</span>
                  <span className="font-semibold text-slate-800">{customer.requiresDelivery ? "Por confirmar" : formatCatalogPrice(0, currency)}</span>
                </p>
                <p className="flex justify-between gap-3 text-base font-extrabold text-brand-950">
                  <span>{hasPendingCosts ? "Total estimado" : `Total (${currency})`}</span>
                  <span>{hasPendingCosts ? `${formatCatalogPrice(subtotal, currency)} + pendientes` : formatCatalogPrice(subtotal, currency)}</span>
                </p>
              </div>
            ))}
            {Object.keys(totalsByCurrency).length === 0 && (
              <p className="rounded-xl bg-amber-50 px-3 py-3 text-sm font-semibold text-amber-900">El valor total está pendiente de cotización del servicio.</p>
            )}
            {quotedServices > 0 && (
              <p className="text-xs leading-5 text-slate-500">{quotedServices} servicio{quotedServices === 1 ? "" : "s"} sin precio base; el equipo confirmará su valor.</p>
            )}
          </div>
          <p className="mt-4 text-xs leading-5 text-slate-500">
            {customer.requiresDelivery
              ? "El costo de entrega se confirmará según la dirección."
              : "Los productos digitales no generan costos de envío."}
          </p>
          {notice && (
            <p className={`mt-4 rounded-xl px-4 py-3 text-sm leading-6 ${notice.type === "error" ? "bg-red-50 text-red-800" : "bg-emerald-50 text-emerald-800"}`} role={notice.type === "error" ? "alert" : "status"}>
              {notice.message}
            </p>
          )}
          {availabilityIssues.length > 0 && (
            <Link className="mt-3 block text-center text-sm font-bold text-brand-700 hover:text-brand-950" to="/carrito">Volver al carrito para ajustar</Link>
          )}
          {checkoutReady && paymentEligible && (
            <button
              className="mt-5 w-full rounded-xl bg-brand-700 px-4 py-3.5 text-center text-sm font-bold text-white transition hover:bg-brand-900 disabled:cursor-wait disabled:bg-slate-400"
              type="button"
              disabled={creatingPayment}
              onClick={startPayment}
            >
            {creatingPayment ? "Preparando pago seguro..." : "Pagar (modo prueba)"}
            </button>
          )}
          {checkoutReady && !paymentEligible && (
            <a
              className="mt-5 block rounded-xl bg-brand-700 px-4 py-3.5 text-center text-sm font-bold text-white transition hover:bg-brand-900"
              href={createCheckoutEmail(customer, items, serviceRequests, totalsByCurrency, customer.requiresDelivery)}
            >
              Solicitar cotización para continuar
            </a>
          )}
          <p className="mt-4 text-xs leading-5 text-slate-500">
            {paymentEligible
              ? "En desarrollo usarás el simulador local. No se realizan cargos ni se envían datos a pasarelas reales."
              : "El pago en línea requiere un total definido en COP y no incluye costos de entrega pendientes. Solicita una cotización para estos elementos."}
          </p>
        </aside>
      </section>
    </main>
  );
}

export default function Checkout() {
  const { auth, loading } = useAuth();
  if (loading) {
    return <main className="mx-auto w-full max-w-7xl px-5 py-16 text-slate-600 sm:px-8" role="status">Cargando tus datos...</main>;
  }
  const user = auth?.user || null;
  return <CheckoutForm key={user?.id_usuario || "guest"} user={user} token={auth?.token} />;
}
