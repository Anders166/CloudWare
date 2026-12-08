export const AdminNotice = ({ notice }) => {
  if (!notice) return null;

  const styles = notice.type === "success"
    ? "border-emerald-200 bg-emerald-50 text-emerald-800"
    : "border-red-200 bg-red-50 text-red-700";

  return (
    <div className={`rounded-xl border px-4 py-3 text-sm ${styles}`} role={notice.type === "success" ? "status" : "alert"}>
      {notice.message}
    </div>
  );
};

export const AdminPageHeader = ({ eyebrow, title, description, action }) => (
  <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
    <div>
      <p className="text-xs font-bold uppercase tracking-[0.16em] text-brand-700">{eyebrow}</p>
      <h1 className="mt-1 text-2xl font-bold tracking-tight text-brand-950 sm:text-3xl">{title}</h1>
      <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">{description}</p>
    </div>
    {action}
  </div>
);

export const StatusBadge = ({ status }) => {
  const active = status === "activo";
  const styles = active
    ? "bg-emerald-50 text-emerald-700 ring-emerald-600/20"
    : "bg-slate-100 text-slate-600 ring-slate-500/20";

  return (
    <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold capitalize ring-1 ring-inset ${styles}`}>
      {status}
    </span>
  );
};

export const AdminModal = ({ title, onClose, children }) => (
  <div
    className="fixed inset-0 z-[70] flex items-center justify-center bg-slate-950/60 p-3 sm:p-6"
    onMouseDown={(event) => {
      if (event.target === event.currentTarget) onClose();
    }}
  >
    <section
      role="dialog"
      aria-modal="true"
      aria-label={title}
      className="max-h-[calc(100dvh-1.5rem)] w-full max-w-3xl overflow-y-auto rounded-2xl bg-white shadow-2xl sm:max-h-[calc(100dvh-3rem)] sm:rounded-3xl"
    >
      <header className="sticky top-0 z-10 flex items-center justify-between border-b border-slate-100 bg-white/95 px-5 py-4 backdrop-blur sm:px-7">
        <h2 className="text-xl font-bold text-brand-950">{title}</h2>
        <button
          type="button"
          onClick={onClose}
          aria-label="Cerrar ventana"
          className="inline-flex h-9 w-9 items-center justify-center rounded-full text-2xl leading-none text-slate-500 hover:bg-slate-100"
        >
          <span aria-hidden="true">&times;</span>
        </button>
      </header>
      <div className="p-5 sm:p-7">{children}</div>
    </section>
  </div>
);
