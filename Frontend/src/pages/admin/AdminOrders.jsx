import { useEffect, useState } from "react";
import { AdminModal, AdminNotice, AdminPageHeader } from "../../components/admin/AdminUi";
import useAuth from "../../context/useAuth";
import {
  fetchAdminOrder,
  fetchAdminOrders,
  updateAdminOrderStatus,
} from "../../services/adminService";
import {
  formatOrderAmount,
  formatOrderDate,
  orderStatusLabels,
  paymentStatusLabels,
} from "../../utils/orderFormatting";

const PAGE_SIZE = 20;

const orderTransitions = {
  recibido: ["en_proceso", "cancelado"],
  en_proceso: ["completado", "cancelado"],
  completado: [],
  cancelado: [],
};

function badgeStyle(status) {
  if (status === "aprobada" || status === "completado") return "bg-emerald-50 text-emerald-800";
  if (status === "rechazada" || status === "cancelada" || status === "cancelado") return "bg-red-50 text-red-800";
  return "bg-amber-50 text-amber-900";
}

function availableTransitions(order) {
  return (orderTransitions[order.order_status] || []).filter((nextStatus) => {
    if (["en_proceso", "completado"].includes(nextStatus)) return order.status === "aprobada";
    if (nextStatus === "cancelado") return order.status !== "aprobada";
    return true;
  });
}

function OrderBadges({ order }) {
  return (
    <div className="flex flex-wrap gap-2">
      <span className={`rounded-full px-3 py-1 text-xs font-bold ${badgeStyle(order.order_status)}`}>
        Pedido: {orderStatusLabels[order.order_status] || order.order_status}
      </span>
      <span className={`rounded-full px-3 py-1 text-xs font-bold ${badgeStyle(order.status)}`}>
        Pago: {paymentStatusLabels[order.status] || order.status}
      </span>
    </div>
  );
}

const AdminOrders = () => {
  const { auth } = useAuth();
  const canUpdateOrders = auth.user.permisos?.includes("orders:update") || false;
  const [filters, setFilters] = useState({
    search: "",
    from_date: "",
    to_date: "",
    order_status: "",
    payment_status: "",
  });
  const [orders, setOrders] = useState([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [refreshKey, setRefreshKey] = useState(0);
  const [loadedKey, setLoadedKey] = useState(null);
  const [notice, setNotice] = useState(null);
  const [statusChanges, setStatusChanges] = useState({});
  const [selectedOrder, setSelectedOrder] = useState(null);
  const [loadingDetails, setLoadingDetails] = useState(false);
  const [updatingReference, setUpdatingReference] = useState("");
  const requestKey = JSON.stringify([auth.token, filters, offset, refreshKey]);
  const loading = loadedKey !== requestKey;

  useEffect(() => {
    let active = true;
    fetchAdminOrders(auth.token, { ...filters, limit: PAGE_SIZE, offset })
      .then((result) => {
        if (!active) return;
        setOrders(result.items);
        setTotal(result.total);
      })
      .catch((error) => {
        if (active) setNotice({ type: "error", message: error.message });
      })
      .finally(() => {
        if (active) setLoadedKey(requestKey);
      });

    return () => {
      active = false;
    };
  }, [auth.token, filters, offset, refreshKey, requestKey]);

  const updateFilter = (event) => {
    const { name, value } = event.target;
    setNotice(null);
    setFilters((current) => ({ ...current, [name]: value }));
    setOffset(0);
  };

  const openDetails = async (reference) => {
    setLoadingDetails(true);
    setSelectedOrder(null);
    try {
      setSelectedOrder(await fetchAdminOrder(auth.token, reference));
    } catch (error) {
      setNotice({ type: "error", message: error.message });
    } finally {
      setLoadingDetails(false);
    }
  };

  const saveStatus = async (order) => {
    const nextStatus = statusChanges[order.reference];
    if (!nextStatus) return;
    setUpdatingReference(order.reference);
    setNotice(null);
    try {
      await updateAdminOrderStatus(auth.token, order.reference, nextStatus);
      setStatusChanges((current) => {
        const changes = { ...current };
        delete changes[order.reference];
        return changes;
      });
      setNotice({ type: "success", message: `El pedido ${order.reference} se actualizó correctamente.` });
      setRefreshKey((current) => current + 1);
      if (selectedOrder?.reference === order.reference) {
        setSelectedOrder(await fetchAdminOrder(auth.token, order.reference));
      }
    } catch (error) {
      setNotice({ type: "error", message: error.message });
    } finally {
      setUpdatingReference("");
    }
  };

  return (
    <>
      <AdminPageHeader
        eyebrow="Gestión comercial"
        title="Pedidos"
        description="Busca compras, revisa el estado del pago y avanza el pedido según el proceso comercial."
      />
      <AdminNotice notice={notice} />

      <section className="mt-5 grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-3">
        <label className="text-sm font-semibold text-slate-700 sm:col-span-2 lg:col-span-3">
          Buscar por número de pedido o cliente
          <input
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-normal outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            name="search"
            type="search"
            maxLength="150"
            value={filters.search}
            onChange={updateFilter}
            placeholder="Referencia, nombre o correo"
          />
        </label>
        <label className="text-sm font-semibold text-slate-700">
          Desde
          <input
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-normal"
            name="from_date"
            type="date"
            value={filters.from_date}
            onChange={updateFilter}
          />
        </label>
        <label className="text-sm font-semibold text-slate-700">
          Hasta
          <input
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-normal"
            name="to_date"
            type="date"
            value={filters.to_date}
            onChange={updateFilter}
          />
        </label>
        <label className="text-sm font-semibold text-slate-700">
          Estado del pedido
          <select
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-normal"
            name="order_status"
            value={filters.order_status}
            onChange={updateFilter}
          >
            <option value="">Todos</option>
            {Object.entries(orderStatusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        <label className="text-sm font-semibold text-slate-700">
          Estado del pago
          <select
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-normal"
            name="payment_status"
            value={filters.payment_status}
            onChange={updateFilter}
          >
            <option value="">Todos</option>
            {Object.entries(paymentStatusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        <button
          className="self-end rounded-lg border border-slate-300 px-4 py-2 text-sm font-bold text-slate-700 hover:bg-slate-50"
          type="button"
          onClick={() => {
            setFilters({ search: "", from_date: "", to_date: "", order_status: "", payment_status: "" });
            setOffset(0);
          }}
        >
          Limpiar filtros
        </button>
      </section>

      <div className="mt-4 flex items-center justify-between text-sm text-slate-500">
        <span>{total} pedido{total === 1 ? "" : "s"}</span>
        {loading && <span role="status">Actualizando...</span>}
      </div>

      <section className="mt-3 space-y-3" aria-label="Pedidos registrados">
        {!loading && orders.length === 0 && (
          <p className="rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
            No se encontraron pedidos con estos filtros.
          </p>
        )}
        {orders.map((order) => {
          const transitions = availableTransitions(order);
          const selectedStatus = statusChanges[order.reference] || "";
          return (
            <article key={order.reference} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
              <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                <div className="min-w-0">
                  <button
                    className="break-all text-left text-base font-bold text-brand-800 hover:underline"
                    type="button"
                    onClick={() => openDetails(order.reference)}
                  >
                    {order.reference}
                  </button>
                  <p className="mt-1 font-semibold text-slate-800">{order.customer.name}</p>
                  <p className="break-all text-sm text-slate-500">{order.customer.email}</p>
                  <p className="mt-1 text-xs text-slate-500">{formatOrderDate(order.created_at)}</p>
                  <p className="mt-3 text-lg font-extrabold text-brand-950">
                    {formatOrderAmount(order.amount_in_cents, order.currency)}
                  </p>
                  <div className="mt-3"><OrderBadges order={order} /></div>
                </div>

                <div className="flex flex-col gap-2 sm:flex-row lg:min-w-72 lg:flex-col">
                  <button
                    className="rounded-lg border border-brand-200 px-4 py-2 text-sm font-bold text-brand-800 hover:bg-brand-50"
                    type="button"
                    onClick={() => openDetails(order.reference)}
                  >
                    Ver detalle
                  </button>
                  {canUpdateOrders && transitions.length > 0 && (
                    <div className="flex gap-2">
                      <select
                        className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
                        aria-label={`Nuevo estado del pedido ${order.reference}`}
                        value={selectedStatus}
                        onChange={(event) => setStatusChanges((current) => ({
                          ...current,
                          [order.reference]: event.target.value,
                        }))}
                      >
                        <option value="">Cambiar estado...</option>
                        {transitions.map((nextStatus) => (
                          <option key={nextStatus} value={nextStatus}>{orderStatusLabels[nextStatus]}</option>
                        ))}
                      </select>
                      <button
                        className="rounded-lg bg-brand-700 px-3 py-2 text-sm font-bold text-white disabled:cursor-not-allowed disabled:bg-slate-300"
                        type="button"
                        disabled={!selectedStatus || updatingReference === order.reference}
                        onClick={() => saveStatus(order)}
                      >
                        {updatingReference === order.reference ? "Guardando..." : "Guardar"}
                      </button>
                    </div>
                  )}
                  {order.transaction_id && (
                    <p className="break-all text-xs text-slate-500">
                      Transacción Mercado Pago: {order.transaction_id}
                    </p>
                  )}
                </div>
              </div>
            </article>
          );
        })}
      </section>

      <div className="mt-5 flex items-center justify-between">
        <button
          className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 disabled:opacity-50"
          type="button"
          disabled={offset === 0 || loading}
          onClick={() => setOffset((current) => Math.max(0, current - PAGE_SIZE))}
        >
          Anterior
        </button>
        <span className="text-xs text-slate-500">Mostrando {total === 0 ? 0 : offset + 1}–{Math.min(offset + PAGE_SIZE, total)}</span>
        <button
          className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 disabled:opacity-50"
          type="button"
          disabled={offset + PAGE_SIZE >= total || loading}
          onClick={() => setOffset((current) => current + PAGE_SIZE)}
        >
          Siguiente
        </button>
      </div>

      {(selectedOrder || loadingDetails) && (
        <AdminModal
          title={selectedOrder ? `Detalle del pedido ${selectedOrder.reference}` : "Detalle del pedido"}
          onClose={() => {
            setSelectedOrder(null);
            setLoadingDetails(false);
          }}
        >
          {loadingDetails ? (
            <p className="text-sm text-slate-600" role="status">Cargando detalle...</p>
          ) : selectedOrder && (
            <div className="space-y-5">
              <div className="grid gap-3 rounded-xl bg-slate-50 p-4 sm:grid-cols-2">
                <p><span className="font-semibold text-slate-500">Cliente: </span>{selectedOrder.customer.name}</p>
                <p><span className="font-semibold text-slate-500">Correo: </span>{selectedOrder.customer.email}</p>
                <p><span className="font-semibold text-slate-500">Teléfono: </span>{selectedOrder.customer.phone}</p>
                <p><span className="font-semibold text-slate-500">Fecha: </span>{formatOrderDate(selectedOrder.created_at)}</p>
                <p><span className="font-semibold text-slate-500">Pedido: </span>{orderStatusLabels[selectedOrder.order_status]}</p>
                <p><span className="font-semibold text-slate-500">Pago: </span>{paymentStatusLabels[selectedOrder.status]}</p>
                <p className="sm:col-span-2"><span className="font-semibold text-slate-500">Transacción: </span>{selectedOrder.transaction_id || "Aún no iniciada"}</p>
                <p className="sm:col-span-2">
                  <span className="font-semibold text-slate-500">Ubicación de entrega: </span>
                  {[
                    selectedOrder.delivery?.address,
                    selectedOrder.delivery?.city,
                    selectedOrder.delivery?.department,
                  ].filter(Boolean).join(", ") || "No registrada"}
                </p>
              </div>
              <div>
                <h3 className="font-bold text-brand-950">Productos y servicios</h3>
                <ul className="mt-3 divide-y divide-slate-100">
                  {selectedOrder.items.map((item) => (
                    <li key={`${item.item_type}-${item.item_id}`} className="flex flex-wrap justify-between gap-2 py-3 text-sm">
                      <span>
                        <span className="font-semibold">{item.name}</span>
                        <span className="ml-2 text-slate-500">
                          {item.item_type === "product" ? `× ${item.quantity}` : "Servicio"}
                        </span>
                      </span>
                      <span className="font-semibold">{formatOrderAmount(item.line_total_in_cents, selectedOrder.currency)}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <p className="flex justify-between border-t border-slate-200 pt-4 font-extrabold text-brand-950">
                <span>Total</span>
                <span>{formatOrderAmount(selectedOrder.amount_in_cents, selectedOrder.currency)}</span>
              </p>
            </div>
          )}
        </AdminModal>
      )}
    </>
  );
};

export default AdminOrders;
