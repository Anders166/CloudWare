import { useEffect, useState } from "react";
import {
  formatOrderAmount,
  formatOrderDate,
  orderStatusLabels,
  paymentStatusLabels,
} from "../../utils/orderFormatting";
import { fetchCustomerOrders } from "../../services/paymentService";

const PAGE_SIZE = 10;

function statusStyle(status) {
  if (status === "aprobada" || status === "completado") return "bg-emerald-50 text-emerald-800";
  if (status === "rechazada" || status === "cancelada" || status === "cancelado") return "bg-red-50 text-red-800";
  return "bg-amber-50 text-amber-900";
}

export default function CustomerOrderHistory({ token }) {
  const [resultState, setResultState] = useState(null);
  const [page, setPage] = useState(0);
  const [loadedKey, setLoadedKey] = useState(null);
  const [errorState, setErrorState] = useState(null);
  const requestKey = `${token}:${page}`;
  const loading = loadedKey !== requestKey;
  const result = resultState?.key === requestKey ? resultState.value : null;
  const error = errorState?.key === requestKey ? errorState.message : "";

  useEffect(() => {
    let active = true;
    fetchCustomerOrders(token, page * PAGE_SIZE, PAGE_SIZE)
      .then((response) => {
        if (active) {
          setResultState({ key: requestKey, value: response });
          setErrorState(null);
        }
      })
      .catch((requestError) => {
        if (active) setErrorState({ key: requestKey, message: requestError.message });
      })
      .finally(() => {
        if (active) setLoadedKey(requestKey);
      });

    return () => {
      active = false;
    };
  }, [page, requestKey, token]);

  return (
    <section className="mt-8 rounded-3xl border border-slate-200 bg-white p-6 shadow-lg shadow-brand-950/5 sm:p-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.16em] text-brand-700">Tus compras</p>
          <h2 className="mt-1 text-2xl font-bold text-brand-950">Historial de pedidos</h2>
        </div>
        {result && <p className="text-sm text-slate-500">{result.total} pedido{result.total === 1 ? "" : "s"}</p>}
      </div>

      {error && (
        <p className="mt-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800" role="alert">
          {error}
        </p>
      )}
      {loading && (
        <p className="mt-5 rounded-xl bg-slate-50 p-4 text-sm text-slate-600" role="status">
          Cargando tu historial...
        </p>
      )}
      {!loading && !error && result?.items.length === 0 && (
        <p className="mt-5 rounded-xl bg-slate-50 p-5 text-sm leading-6 text-slate-600">
          Todavía no tienes pedidos asociados a esta cuenta. Las compras realizadas como invitado no se muestran en este perfil.
        </p>
      )}

      {!loading && !error && result?.items.length > 0 && (
        <div className="mt-5 space-y-4">
          {result.items.map((order) => (
            <article key={order.reference} className="rounded-2xl border border-slate-200 p-4 sm:p-5">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div className="min-w-0">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Pedido</p>
                  <h3 className="mt-1 break-all font-bold text-brand-950">{order.reference}</h3>
                  <p className="mt-1 text-sm text-slate-500">{formatOrderDate(order.created_at)}</p>
                </div>
                <p className="text-xl font-extrabold text-brand-950">
                  {formatOrderAmount(order.amount_in_cents, order.currency)}
                </p>
              </div>

              <div className="mt-4 flex flex-wrap gap-2">
                <span className={`rounded-full px-3 py-1 text-xs font-bold ${statusStyle(order.order_status)}`}>
                  Pedido: {orderStatusLabels[order.order_status] || order.order_status}
                </span>
                <span className={`rounded-full px-3 py-1 text-xs font-bold ${statusStyle(order.status)}`}>
                  Pago: {paymentStatusLabels[order.status] || order.status}
                </span>
              </div>

              <ul className="mt-4 divide-y divide-slate-100 border-t border-slate-100">
                {order.items.map((item) => (
                  <li key={`${item.item_type}-${item.item_id}`} className="flex flex-wrap justify-between gap-2 py-3 text-sm">
                    <span className="text-slate-700">
                      <span className="font-semibold">{item.name}</span>
                      <span className="ml-2 text-slate-500">
                        {item.item_type === "product" ? `× ${item.quantity}` : "Servicio"}
                      </span>
                    </span>
                    <span className="font-semibold text-slate-800">
                      {formatOrderAmount(item.line_total_in_cents, order.currency)}
                    </span>
                  </li>
                ))}
              </ul>

              {order.inventory_issue && (
                <p className="mt-3 rounded-lg bg-amber-50 px-3 py-2 text-xs leading-5 text-amber-900">
                  El pago se aprobó y el equipo está revisando la disponibilidad del pedido.
                </p>
              )}
            </article>
          ))}
          <div className="flex items-center justify-between pt-2">
            <button
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
              type="button"
              disabled={page === 0}
              onClick={() => setPage((current) => current - 1)}
            >
              Anterior
            </button>
            <p className="text-xs text-slate-500">Página {page + 1}</p>
            <button
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
              type="button"
              disabled={(page + 1) * PAGE_SIZE >= result.total}
              onClick={() => setPage((current) => current + 1)}
            >
              Siguiente
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
