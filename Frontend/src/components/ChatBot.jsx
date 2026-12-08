import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import useAuth from "../context/useAuth";
import { askChatbot } from "../services/chatbotService";

const WELCOME_MESSAGE = {
  id: "welcome",
  role: "assistant",
  text: "¡Hola! Soy el asistente virtual de CloudWare. Puedo ayudarte con productos, servicios, compras, pagos y pedidos.",
  suggestions: true,
};

const SUGGESTIONS = [
  { label: "Ver productos", prompt: "¿Qué productos tienen disponibles?" },
  { label: "Ver servicios", prompt: "¿Qué servicios ofrecen?" },
  { label: "Cómo comprar", prompt: "¿Cómo puedo realizar una compra?" },
  { label: "Mis pedidos", prompt: "Quiero consultar el estado de mi pedido" },
];

function ChatBot() {
  const { auth } = useAuth();
  const [isOpen, setIsOpen] = useState(false);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([WELCOME_MESSAGE]);
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const requestIdRef = useRef(0);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [isOpen, isTyping, messages]);

  useEffect(() => {
    if (isOpen) inputRef.current?.focus();
  }, [isOpen]);

  const sendMessage = async (value) => {
    const question = value.trim();
    if (!question || isTyping) return;

    const requestId = requestIdRef.current + 1;
    requestIdRef.current = requestId;
    setMessages((current) => [
      ...current,
      { id: `user-${requestId}`, role: "user", text: question },
    ]);
    setInput("");
    setIsTyping(true);

    try {
      const response = await askChatbot(question, auth?.token);
      if (requestIdRef.current === requestId) {
        setMessages((current) => [
          ...current,
          { id: `assistant-${requestId}`, role: "assistant", ...response },
        ]);
      }
    } catch (error) {
      if (requestIdRef.current === requestId) {
        setMessages((current) => [
          ...current,
          {
            id: `assistant-${requestId}`,
            role: "assistant",
            text: `No pude consultar esa información ahora: ${error.message}`,
            links: [{ label: "Contactar al equipo", to: "/contacto" }],
          },
        ]);
      }
    } finally {
      if (requestIdRef.current === requestId) setIsTyping(false);
    }
  };

  const resetConversation = () => {
    requestIdRef.current += 1;
    setMessages([WELCOME_MESSAGE]);
    setInput("");
    setIsTyping(false);
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    sendMessage(input);
  };

  return (
    <div className="fixed bottom-24 right-5 z-[70] flex flex-col items-end gap-3 sm:right-7">
      {isOpen && (
        <section
          aria-label="Asistente virtual de CloudWare"
          className="flex h-[min(70vh,38rem)] max-h-[calc(100dvh-13rem)] w-[calc(100vw-2.5rem)] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl shadow-slate-950/20 sm:w-96"
          role="dialog"
          aria-modal="false"
        >
          <header className="flex items-center justify-between bg-brand-950 px-4 py-3 text-white">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-full bg-mint-400 text-lg font-bold text-brand-950" aria-hidden="true">
                C
              </span>
              <div>
                <h2 className="text-sm font-bold">Asistente CloudWare</h2>
                <p className="text-xs text-slate-300">Atención virtual</p>
              </div>
            </div>
            <button
              className="rounded-lg px-2 py-1 text-xs font-semibold text-slate-200 transition hover:bg-white/10 hover:text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-mint-400"
              type="button"
              onClick={resetConversation}
              aria-label="Reiniciar conversación"
              title="Reiniciar conversación"
            >
              Reiniciar
            </button>
          </header>

          <div
            className="flex-1 space-y-4 overflow-y-auto bg-slate-50 p-4"
            role="log"
            aria-live="polite"
            aria-relevant="additions text"
            aria-label="Mensajes de la conversación"
          >
            {messages.map((message) => (
              <div
                className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
                key={message.id}
              >
                <article className={`max-w-[88%] rounded-2xl px-3.5 py-3 text-sm leading-6 shadow-sm ${
                  message.role === "user"
                    ? "rounded-br-md bg-brand-700 text-white"
                    : "rounded-bl-md border border-slate-200 bg-white text-slate-700"
                }`}>
                  <p className="mb-1 text-[10px] font-bold uppercase tracking-wide opacity-70">
                    {message.role === "user" ? "Tú" : "CloudWare"}
                  </p>
                  <p className="whitespace-pre-wrap break-words">{message.text}</p>
                  {message.links?.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-2">
                      {message.links.map((link, index) => (
                        link.to ? (
                          <Link
                            className="rounded-full bg-brand-50 px-3 py-1 text-xs font-bold text-brand-800 hover:bg-brand-100"
                            key={`${link.label}-${index}`}
                            to={link.to}
                            onClick={() => setIsOpen(false)}
                          >
                            {link.label}
                          </Link>
                        ) : (
                          <a
                            className="rounded-full bg-brand-50 px-3 py-1 text-xs font-bold text-brand-800 hover:bg-brand-100"
                            href={link.href}
                            key={`${link.label}-${index}`}
                            target="_blank"
                            rel="noreferrer"
                          >
                            {link.label}
                          </a>
                        )
                      ))}
                    </div>
                  )}
                  {message.suggestions && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {SUGGESTIONS.map((suggestion) => (
                        <button
                          className="rounded-full border border-brand-200 bg-white px-3 py-1.5 text-xs font-semibold text-brand-800 transition hover:bg-brand-50 disabled:opacity-50"
                          disabled={isTyping}
                          key={suggestion.label}
                          type="button"
                          onClick={() => sendMessage(suggestion.prompt)}
                        >
                          {suggestion.label}
                        </button>
                      ))}
                    </div>
                  )}
                </article>
              </div>
            ))}

            {isTyping && (
              <div className="flex justify-start">
                <p className="rounded-2xl rounded-bl-md border border-slate-200 bg-white px-4 py-3 text-sm text-slate-600 shadow-sm" role="status">
                  <span className="mr-2 inline-flex gap-1 align-middle" aria-hidden="true">
                    <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-brand-600 [animation-delay:-0.3s]" />
                    <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-brand-600 [animation-delay:-0.15s]" />
                    <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-brand-600" />
                  </span>
                  Escribiendo...
                </p>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <form className="flex gap-2 border-t border-slate-200 bg-white p-3" onSubmit={handleSubmit}>
            <label className="sr-only" htmlFor="chatbot-message">Escribe tu pregunta</label>
            <input
              autoComplete="off"
              className="min-w-0 flex-1 rounded-xl border border-slate-300 px-3 py-2.5 text-sm outline-none transition placeholder:text-slate-400 focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
              id="chatbot-message"
              maxLength={500}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Escribe tu pregunta..."
              ref={inputRef}
              value={input}
            />
            <button
              className="rounded-xl bg-brand-700 px-4 py-2 text-sm font-bold text-white transition hover:bg-brand-900 disabled:cursor-not-allowed disabled:opacity-50"
              disabled={!input.trim() || isTyping}
              type="submit"
            >
              Enviar
            </button>
          </form>
        </section>
      )}

      <button
        aria-expanded={isOpen}
        aria-label={isOpen ? "Cerrar asistente virtual" : "Abrir asistente virtual"}
        className="flex h-14 w-14 items-center justify-center rounded-full bg-brand-700 text-white shadow-lg shadow-brand-950/25 transition hover:scale-105 hover:bg-brand-900 focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-brand-300"
        onClick={() => setIsOpen((open) => !open)}
        type="button"
      >
        {isOpen ? (
          <svg aria-hidden="true" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
            <path d="m6 6 12 12M18 6 6 18" strokeLinecap="round" />
          </svg>
        ) : (
          <svg aria-hidden="true" className="h-7 w-7" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24">
            <path d="M7 18.5 3.5 20l1-4A8.5 8.5 0 1 1 7 18.5Z" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M8 10h8M8 14h5" strokeLinecap="round" />
          </svg>
        )}
      </button>
    </div>
  );
}

export default ChatBot;
