import { useEffect, useState } from "react";
import { AdminNotice, AdminPageHeader } from "../../components/admin/AdminUi";
import useAuth from "../../context/useAuth";
import { fetchAdminSalesReport } from "../../services/adminService";
import { formatOrderAmount, paymentStatusLabels } from "../../utils/orderFormatting";

function toDateInput(value) {
  const year = value.getFullYear();
  const month = String(value.getMonth() + 1).padStart(2, "0");
  const day = String(value.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function initialDateRange() {
  const today = new Date();
  const from = new Date(today);
  from.setDate(today.getDate() - 29);
  return { from_date: toDateInput(from), to_date: toDateInput(today) };
}

const AdminSalesReport = () => {
  const { auth } = useAuth();
  const [filters, setFilters] = useState(initialDateRange);
  const [report, setReport] = useState(null);
  const [reportKey, setReportKey] = useState(null);
  const [loadedKey, setLoadedKey] = useState(null);
  const [notice, setNotice] = useState(null);
  const requestKey = JSON.stringify([auth.token, filters]);
  const loading = loadedKey !== requestKey;
  const currentReport = reportKey === requestKey ? report : null;

  useEffect(() => {
    let active = true;
    fetchAdminSalesReport(auth.token, filters)
      .then((result) => {
        if (active) {
          setReport(result);
          setReportKey(requestKey);
        }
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
  }, [auth.token, filters, requestKey]);

  const approvedOrders = currentReport?.payment_status_counts.aprobada || 0;
  const revenue = currentReport?.approved_revenue_by_currency || {};

  return (
    <>
      <AdminPageHeader
        eyebrow="Gestión comercial"
        title="Reporte de ventas"
        description="Resumen de pedidos y ventas aprobadas para el periodo seleccionado."
      />
      <AdminNotice notice={notice} />

      <section className="mt-5 grid gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-3">
        <label className="text-sm font-semibold text-slate-700">
          Desde
          <input
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-normal"
            type="date"
            value={filters.from_date}
            onChange={(event) => {
              setNotice(null);
              setFilters((current) => ({ ...current, from_date: event.target.value }));
            }}
          />
        </label>
        <label className="text-sm font-semibold text-slate-700">
          Hasta
          <input
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-normal"
            type="date"
            value={filters.to_date}
            onChange={(event) => {
              setNotice(null);
              setFilters((current) => ({ ...current, to_date: event.target.value }));
            }}
          />
        </label>
        {loading && <p className="self-end pb-2 text-sm text-slate-500" role="status">Actualizando reporte...</p>}
      </section>

      {currentReport && (
        <>
          <section className="mt-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4" aria-label="Indicadores de ventas">
            <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <p className="text-sm font-medium text-slate-500">Pedidos en el periodo</p>
              <p className="mt-3 text-3xl font-bold text-brand-950">{currentReport.total_orders}</p>
            </article>
            <article className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5 shadow-sm">
              <p className="text-sm font-medium text-emerald-800">Pagos aprobados</p>
              <p className="mt-3 text-3xl font-bold text-emerald-950">{approvedOrders}</p>
            </article>
            <article className="rounded-2xl border border-amber-200 bg-amber-50 p-5 shadow-sm">
              <p className="text-sm font-medium text-amber-900">Pendientes</p>
              <p className="mt-3 text-3xl font-bold text-amber-950">{report.payment_status_counts.pendiente}</p>
            </article>
            <article className="rounded-2xl border border-brand-100 bg-brand-50 p-5 shadow-sm">
              <p className="text-sm font-medium text-brand-800">Ventas aprobadas</p>
              <div className="mt-3 space-y-1">
                {Object.entries(revenue).length > 0
                  ? Object.entries(revenue).map(([currency, amount]) => (
                    <p className="text-lg font-extrabold text-brand-950" key={currency}>
                      {formatOrderAmount(amount, currency)}
                    </p>
                  ))
                  : <p className="text-2xl font-bold text-brand-950">—</p>}
              </div>
            </article>
          </section>

          <section className="mt-5 grid gap-5 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="font-bold text-brand-950">Estado de las transacciones</h2>
              <dl className="mt-3 divide-y divide-slate-100">
                {Object.entries(paymentStatusLabels).map(([status, label]) => (
                  <div key={status} className="flex justify-between gap-3 py-3 text-sm">
                    <dt className="text-slate-600">{label}</dt>
                    <dd className="font-bold text-slate-900">{currentReport.payment_status_counts[status]}</dd>
                  </div>
                ))}
              </dl>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="font-bold text-brand-950">Estado comercial de los pedidos</h2>
              <dl className="mt-3 divide-y divide-slate-100">
                {Object.entries(currentReport.order_status_counts).map(([status, count]) => (
                  <div key={status} className="flex justify-between gap-3 py-3 text-sm">
                    <dt className="capitalize text-slate-600">{status.replace("_", " ")}</dt>
                    <dd className="font-bold text-slate-900">{count}</dd>
                  </div>
                ))}
              </dl>
            </div>
          </section>

          <section className="mt-5 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
            <div className="border-b border-slate-100 px-5 py-4">
              <h2 className="font-bold text-brand-950">Ventas por día (pagos aprobados)</h2>
            </div>
            {currentReport.daily_approved_sales.length === 0 ? (
              <p className="p-5 text-sm text-slate-600">No hay ventas aprobadas en este periodo.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[32rem] text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="px-5 py-3 font-semibold">Fecha</th>
                      <th className="px-5 py-3 font-semibold">Pedidos</th>
                      <th className="px-5 py-3 text-right font-semibold">Total aprobado</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {currentReport.daily_approved_sales.map((day) => (
                      <tr key={day.date}>
                        <td className="px-5 py-3">{day.date}</td>
                        <td className="px-5 py-3">{day.orders}</td>
                        <td className="px-5 py-3 text-right font-semibold">
                          {formatOrderAmount(day.amount_in_cents, "COP")}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </>
  );
};

export default AdminSalesReport;
