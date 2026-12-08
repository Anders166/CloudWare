const inputStyles = "w-full rounded-xl border bg-white px-4 py-3 text-sm text-brand-950 outline-none transition placeholder:text-slate-400 focus:border-brand-500 focus:ring-4 focus:ring-brand-100";

const FormField = ({
  as = "input",
  id,
  label,
  error,
  valid = false,
  hint,
  trailing,
  children,
  ...props
}) => {
  const Control = as;
  const descriptionId = error ? `${id}-error` : hint ? `${id}-hint` : undefined;

  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-semibold text-slate-700">{label}</label>
      <div className="relative">
        <Control
          id={id}
          aria-invalid={Boolean(error)}
          aria-describedby={descriptionId}
          className={`${inputStyles} ${error ? "border-red-400 focus:border-red-500 focus:ring-red-100" : valid ? "border-emerald-400" : "border-slate-300"} ${trailing ? "pr-12" : ""}`}
          {...props}
        >
          {as === "select" ? children : undefined}
        </Control>
        {trailing ? (
          <div className="absolute inset-y-0 right-3 flex items-center">{trailing}</div>
        ) : valid ? (
          <span className="pointer-events-none absolute inset-y-0 right-4 flex items-center text-sm font-bold text-emerald-600" aria-label="Campo válido">✓</span>
        ) : null}
      </div>
      {error ? (
        <p id={`${id}-error`} className="mt-1.5 text-xs font-medium text-red-600" role="alert">{error}</p>
      ) : hint ? (
        <p id={`${id}-hint`} className="mt-1.5 text-xs text-slate-500">{hint}</p>
      ) : null}
    </div>
  );
};

export default FormField;
