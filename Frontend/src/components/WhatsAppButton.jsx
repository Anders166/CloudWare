const WHATSAPP_NUMBER = "573213213201";
const message = encodeURIComponent("Hola, quiero conocer más sobre sus servicios de desarrollo de software.");

const WhatsAppButton = () => (
  <a
    href={`https://wa.me/${WHATSAPP_NUMBER}?text=${message}`}
    target="_blank"
    rel="noreferrer"
    aria-label="Escríbenos por WhatsApp (abre en una pestaña nueva)"
    className="fixed bottom-5 right-5 z-40 flex h-14 w-14 items-center justify-center rounded-full bg-[#25D366] text-white shadow-lg shadow-emerald-950/25 transition hover:scale-105 hover:bg-[#1ebe5d] focus-visible:outline-offset-4 sm:bottom-7 sm:right-7 sm:h-16 sm:w-16"
  >
    <svg viewBox="0 0 32 32" className="h-8 w-8 fill-current" aria-hidden="true">
      <path d="M16.02 3.2A12.7 12.7 0 0 0 5.1 22.38L3.4 28.6l6.36-1.67A12.7 12.7 0 1 0 16.02 3.2Zm0 23.1a10.34 10.34 0 0 1-5.27-1.44l-.38-.23-3.78.99 1.01-3.68-.25-.39a10.38 10.38 0 1 1 8.67 4.75Zm5.7-7.77c-.31-.16-1.84-.91-2.13-1.02-.28-.1-.49-.16-.7.16-.21.31-.8 1.01-.98 1.22-.18.21-.36.23-.67.08-.31-.16-1.3-.48-2.48-1.53-.91-.81-1.52-1.81-1.7-2.12-.18-.31-.02-.48.14-.64.14-.14.31-.36.47-.54.16-.18.21-.31.31-.52.1-.21.05-.39-.03-.55-.08-.16-.7-1.69-.96-2.32-.25-.61-.51-.52-.7-.53h-.6c-.21 0-.55.08-.83.39-.28.31-1.09 1.07-1.09 2.6 0 1.53 1.12 3 1.28 3.21.16.21 2.2 3.36 5.33 4.71.74.32 1.32.51 1.77.65.74.24 1.42.21 1.95.13.59-.09 1.84-.75 2.1-1.48.26-.73.26-1.35.18-1.48-.08-.13-.28-.21-.59-.37Z" />
    </svg>
  </a>
);

export default WhatsAppButton;
