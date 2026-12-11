import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { formatCatalogPrice } from "../data/catalogVisuals";
import { fetchPaymentStatus, simulatePayment } from "../services/paymentService";

export default function SimulatorPayment() {
  const [searchParams] = useSearchParams();
  const reference = useMemo(() => searchParams.get("reference") || "", [searchParams]);
  const [payment, setPayment] = useState(null);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState("");

  const runSimulation = async (statusResult) => {
    if (!reference) {
      setError("Falta la referencia del pedido.");
      return;
    }
    setProcessing(true);
    setError("");
    try {
      await simulatePayment(reference, statusResult);
      const result = await fetchPaymentStatus(reference);
      setPayment(result);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setProcessing(false);
    }
  };

  return (
    <main className="mx-auto w-full max-w-3xl px-5 py-12 sm:px-8 sm:py-16">
      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-10">
        <p className="text-sm font-bold uppercase tracking-[0.16em] text-brand-700">Entorno de pruebas</p>
        <h1 className="mt-3 text-3xl font-bold text-brand-950 sm:text-4xl">Simulador de pago</h1>
        <p className="mt-4 leading-7 text-slate-600">
          Este pago no usa una pasarela real ni realiza cobros. Selecciona el resultado que deseas probar.
        </p>

        {reference && (
          <p className="mt-5 break-all rounded-xl bg-slate-50 px-4 py-3 text-sm">
            <span className="font-semibold text-slate-500">Referencia:</span>{" "}
            <span className="font-bold text-slate-900">{reference}</span>
          </p>
        )}

        {payment && (
          <div className="mt-6 rounded-2xl border border-brand-100 bg-brand-50 p-5">
            <p className="text-sm font-bold uppercase text-brand-700">Resultado registrado</p>
            <p className="mt-2 text-2xl font-bold capitalize text-brand-950">{payment.status}</p>
            <p className="mt-2 text-slate-700">{formatCatalogPrice(payment.amount_in_cents / 100, payment.currency)}</p>
          </div>
        )}

        {error && (
          <p className="mt-5 rounded-xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-800" role="alert">
            {error}
          </p>
        )}

        <div className="mt-7 grid gap-3 sm:grid-cols-3">
          <button
            type="button"
            disabled={processing}
            onClick={() => runSimulation("aprobada")}
            className="rounded-xl bg-emerald-700 px-4 py-3 text-sm font-bold text-white disabled:opacity-60"
          >
            Aprobar pago
          </button>
          <button
            type="button"
            disabled={processing}
            onClick={() => runSimulation("rechazada")}
            className="rounded-xl bg-red-700 px-4 py-3 text-sm font-bold text-white disabled:opacity-60"
          >
            Rechazar pago
          </button>
          <button
            type="button"
            disabled={processing}
            onClick={() => runSimulation("cancelada")}
            className="rounded-xl border border-slate-300 px-4 py-3 text-sm font-bold text-slate-700 disabled:opacity-60"
          >
            Cancelar pago
          </button>
        </div>

        <div className="mt-8 flex flex-wrap gap-3">
          {payment && (
            <Link
              className="rounded-full bg-brand-700 px-5 py-3 text-sm font-bold text-white"
              to={`/pago/resultado?reference=${encodeURIComponent(reference)}`}
            >
              Ver resultado final
            </Link>
          )}
          <Link className="rounded-full border border-brand-200 px-5 py-3 text-sm font-bold text-brand-700" to="/productos">
            Volver al catálogo
          </Link>
        </div>
      </section>
    </main>
  );
}
