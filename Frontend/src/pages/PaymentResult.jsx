import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { fetchPaymentStatus } from "../services/paymentService";

const paymentStates = {
  pendiente: {
    title: "Pago pendiente",
    message: "El simulador todavía está confirmando el resultado. Puedes actualizar el estado en unos momentos.",
    style: "border-amber-200 bg-amber-50 text-amber-950",
  },
  aprobada: {
    title: "Pago aprobado",
    message: "La transacción fue confirmada. Gracias por tu compra.",
    style: "border-emerald-200 bg-emerald-50 text-emerald-950",
  },
  rechazada: {
    title: "Pago rechazado",
    message: "La transacción no fue aprobada. Puedes revisar el método de pago e intentarlo nuevamente.",
    style: "border-red-200 bg-red-50 text-red-950",
  },
  cancelada: {
    title: "Pago cancelado",
    message: "La transacción fue cancelada. Si todavía deseas comprar, puedes regresar al catálogo.",
    style: "border-slate-300 bg-slate-100 text-slate-900",
  },
};

function formatAmount(amountInCents, currency) {
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  }).format(amountInCents / 100);
}

export default function PaymentResult() {
  const [searchParams] = useSearchParams();
  const reference = searchParams.get("reference") || "";
  const transactionId = searchParams.get("transactionId") || searchParams.get("transaction_id") || searchParams.get("id") || "";
  const payuValue = searchParams.get("TX_VALUE") || "";
  const payuCurrency = searchParams.get("currency") || "";
  const payuState = searchParams.get("transactionState") || "";
  const payuSignature = searchParams.get("signature") || "";
  const [payment, setPayment] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let active = true;
    let timer;
    let attempts = 0;

    const checkPayment = async () => {
      if (!reference) {
        setError("Falta la referencia para consultar el pago.");
        setLoading(false);
        return;
      }

      setLoading(true);
      setError("");
      try {
        const currentPayment = await fetchPaymentStatus(reference, {
          transaction_id: transactionId,
          TX_VALUE: payuValue,
          currency: payuCurrency,
          transactionState: payuState,
          signature: payuSignature,
        });
        if (!active) return;
        setPayment(currentPayment);
        if (currentPayment.status === "pendiente" && transactionId && attempts < 12) {
          attempts += 1;
          timer = window.setTimeout(checkPayment, 4000);
        }
      } catch (requestError) {
        if (active) setError(requestError.message);
      } finally {
        if (active) setLoading(false);
      }
    };

    checkPayment();
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [reference, transactionId, payuValue, payuCurrency, payuState, payuSignature, refreshKey]);

  const state = paymentStates[payment?.status] || paymentStates.pendiente;

  return (
    <main className="mx-auto w-full max-w-3xl px-5 py-12 sm:px-8 sm:py-16">
      <section className={`rounded-3xl border p-6 shadow-sm sm:p-10 ${state.style}`}>
        <p className="text-sm font-bold uppercase tracking-[0.16em]">Resultado del pago</p>
        <h1 className="mt-3 text-3xl font-bold sm:text-4xl">{state.title}</h1>
        <p className="mt-4 leading-7">{error || state.message}</p>

        {payment && (
          <dl className="mt-7 grid gap-4 rounded-2xl bg-white/70 p-5 text-sm sm:grid-cols-2">
            <div>
              <dt className="font-semibold text-slate-500">Referencia</dt>
              <dd className="mt-1 break-all font-bold text-slate-900">{payment.reference}</dd>
            </div>
            <div>
              <dt className="font-semibold text-slate-500">Valor</dt>
              <dd className="mt-1 font-bold text-slate-900">
                {formatAmount(payment.amount_in_cents, payment.currency)}
              </dd>
            </div>
          </dl>
        )}

        {payment?.inventory_issue && payment.status === "aprobada" && (
          <p className="mt-5 rounded-xl border border-amber-300 bg-amber-100 px-4 py-3 text-sm leading-6 text-amber-950" role="status">
            El pago fue aprobado, pero el inventario requiere una revisión manual. El equipo se comunicará contigo para coordinar la entrega.
          </p>
        )}

        {loading && (
          <p className="mt-5 text-sm font-semibold" role="status">
            Consultando el estado confirmado por el simulador...
          </p>
        )}

        <div className="mt-8 flex flex-wrap gap-3">
          {(error || payment?.status === "pendiente") && (
            <button
              className="rounded-full bg-brand-700 px-5 py-3 text-sm font-bold text-white transition hover:bg-brand-900 disabled:cursor-wait disabled:opacity-60"
              type="button"
              disabled={loading}
              onClick={() => setRefreshKey((current) => current + 1)}
            >
              Consultar nuevamente
            </button>
          )}
          <Link
            className="rounded-full border border-current px-5 py-3 text-sm font-bold transition hover:bg-white/70"
            to="/productos"
          >
            Volver a productos
          </Link>
        </div>
        <p className="mt-7 text-xs leading-5 opacity-80">
          El estado se consulta desde el servidor; regresar a esta página no modifica el resultado de la transacción.
        </p>
      </section>
    </main>
  );
}
