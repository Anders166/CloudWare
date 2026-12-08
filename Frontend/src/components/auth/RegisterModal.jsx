import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import Register from "../../pages/Register";

const focusableElements = [
  "a[href]",
  "button:not([disabled])",
  "input:not([disabled])",
  "select:not([disabled])",
  "textarea:not([disabled])",
  '[tabindex]:not([tabindex="-1"])',
].join(",");

const RegisterModal = ({ isOpen, onClose, onRegistered }) => {
  const dialogRef = useRef(null);
  const onCloseRef = useRef(onClose);

  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    if (!isOpen) return undefined;

    const previouslyFocused = document.activeElement;
    const previousOverflow = document.body.style.overflow;
    const appRoot = document.getElementById("root");
    const wasInert = appRoot?.inert ?? false;

    document.body.style.overflow = "hidden";
    if (appRoot) appRoot.inert = true;
    dialogRef.current?.focus();

    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onCloseRef.current();
        return;
      }

      if (event.key !== "Tab" || !dialogRef.current) return;

      const focusable = [...dialogRef.current.querySelectorAll(focusableElements)];
      const first = focusable[0];
      const last = focusable[focusable.length - 1];

      if (!first) {
        event.preventDefault();
      } else if (event.shiftKey && (document.activeElement === first || document.activeElement === dialogRef.current)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };

    document.addEventListener("keydown", handleKeyDown);

    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = previousOverflow;
      if (appRoot) appRoot.inert = wasInert;
      if (previouslyFocused instanceof HTMLElement && previouslyFocused.isConnected) {
        previouslyFocused.focus();
      }
    };
  }, [isOpen]);

  if (!isOpen) return null;

  return createPortal(
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/60 p-3 backdrop-blur-sm sm:p-6"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <section
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="register-modal-title"
        tabIndex={-1}
        className="max-h-[calc(100dvh-1.5rem)] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white shadow-2xl shadow-slate-950/30 outline-none sm:max-h-[calc(100dvh-3rem)] sm:rounded-3xl"
      >
        <header className="sticky top-0 z-10 flex items-start justify-between gap-4 border-b border-slate-100 bg-white/95 px-5 py-4 backdrop-blur sm:px-8 sm:py-5">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand-700">Únete a CloudWare</p>
            <h2 id="register-modal-title" className="mt-1 text-2xl font-bold tracking-tight text-brand-950">
              Crear una cuenta
            </h2>
            <p className="mt-1 text-sm leading-5 text-slate-600">
              Completa tus datos para registrarte.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-2xl leading-none text-slate-500 transition hover:bg-slate-100 hover:text-slate-900"
            aria-label="Cerrar ventana de registro"
          >
            <span aria-hidden="true">&times;</span>
          </button>
        </header>
        <div className="px-5 py-5 sm:px-8 sm:py-7">
          <Register embedded onSuccess={onRegistered} />
          <p className="mt-5 text-center text-sm text-slate-600">
            ¿Ya tienes cuenta?{" "}
            <button type="button" onClick={onClose} className="font-bold text-brand-700 hover:text-brand-950">
              Iniciar sesión
            </button>
          </p>
        </div>
      </section>
    </div>,
    document.body,
  );
};

export default RegisterModal;
