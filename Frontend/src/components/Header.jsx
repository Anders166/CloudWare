import { useState } from "react";
import { Link, NavLink } from "react-router-dom";
import logo from "../assets/images/logo.png";
import { hasPanelAccess } from "./admin/panelAccess";
import useAuth from "../context/useAuth";
import useCart from "../context/useCart";
import { formatCatalogPrice } from "../data/catalogVisuals";

const links = [
  { to: "/", label: "Inicio", end: true },
  { to: "/productos", label: "Productos" },
  { to: "/servicios", label: "Servicios" },
  { to: "/nosotros", label: "¿Quiénes somos?" },
  { to: "/contacto", label: "Contacto" },
];

const Header = () => {
  const { auth } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const [cartOpen, setCartOpen] = useState(false);
  const canAccessPanel = !auth || hasPanelAccess(auth.user);
  const {
    items,
    serviceRequests,
    itemCount,
    totalsByCurrency,
    updateQuantity,
    removeFromCart,
    removeServiceRequest,
  } = useCart();

  return (
    <header className="sticky top-0 z-50 border-b border-slate-200/80 bg-white/95 shadow-sm backdrop-blur">
      <nav className="mx-auto flex max-w-7xl flex-wrap items-center justify-between px-5 py-3 sm:px-8 lg:px-10" aria-label="Navegación principal">
        <NavLink className="flex items-center" to="/" onClick={() => setMenuOpen(false)}>
          <img src={logo} alt="CloudWare, inicio" className="h-11 w-auto sm:h-12" />
        </NavLink>

        <div className="relative flex items-center gap-2">
          <button
            className="rounded-xl border border-slate-200 px-3 py-2.5 text-sm font-bold text-brand-800 transition hover:bg-brand-50"
            type="button"
            aria-controls="carritoCompras"
            aria-expanded={cartOpen}
            onClick={() => setCartOpen((open) => !open)}
          >
            Carrito <span className="ml-1 rounded-full bg-brand-100 px-2 py-0.5 text-xs">{itemCount}</span>
          </button>
          <button
            className="inline-flex h-11 w-11 items-center justify-center rounded-xl border border-slate-200 text-brand-900 transition hover:bg-brand-50 lg:hidden"
            type="button"
            aria-controls="menuPrincipal"
            aria-expanded={menuOpen}
            aria-label={menuOpen ? "Cerrar navegación" : "Abrir navegación"}
            onClick={() => setMenuOpen((open) => !open)}
          >
            <span className="text-2xl leading-none" aria-hidden="true">{menuOpen ? "×" : "☰"}</span>
          </button>
          {cartOpen && (
            <section id="carritoCompras" aria-label="Carrito de compras" className="absolute right-0 top-[calc(100%+0.75rem)] z-[60] w-[min(22rem,calc(100vw-2.5rem))] rounded-2xl border border-slate-200 bg-white p-4 shadow-2xl">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <h2 className="font-bold text-brand-950">Tu carrito</h2>
                <button className="rounded-lg px-2 py-1 text-sm font-semibold text-slate-500 hover:bg-slate-100" type="button" onClick={() => setCartOpen(false)} aria-label="Cerrar carrito">×</button>
              </div>
              {items.length + serviceRequests.length === 0 ? (
                <div className="py-5">
                  <p className="text-sm text-slate-600">Aún no agregas productos.</p>
                  <Link className="mt-3 inline-block text-sm font-bold text-brand-700 hover:text-brand-950" to="/productos" onClick={() => setCartOpen(false)}>
                    Explorar productos
                  </Link>
                </div>
              ) : (
                <>
                  <ul className="max-h-72 divide-y divide-slate-100 overflow-y-auto">
                    {items.map(({ product, quantity }) => (
                      <li className="py-3" key={product.id_producto}>
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="text-sm font-bold text-brand-950">{product.nombre}</p>
                            <p className="mt-1 text-xs text-slate-500">{formatCatalogPrice(product.precio, product.moneda)} c/u</p>
                          </div>
                          <button className="text-xs font-semibold text-red-700 hover:underline" type="button" onClick={() => removeFromCart(product.id_producto)}>Quitar</button>
                        </div>
                        <label className="mt-2 flex items-center gap-2 text-xs font-semibold text-slate-600">
                          Cantidad
                          <input
                            className="w-16 rounded-lg border border-slate-300 px-2 py-1 text-sm"
                            type="number"
                            min="1"
                            max={product.existencias}
                            value={quantity}
                            onChange={(event) => {
                              if (event.target.value) updateQuantity(product.id_producto, Number(event.target.value));
                            }}
                          />
                        </label>
                      </li>
                    ))}
                    {serviceRequests.map(({ service }) => (
                      <li className="flex items-start justify-between gap-2 border-t border-slate-100 py-3" key={`service-${service.id_servicio}`}>
                        <div>
                          <p className="text-sm font-bold text-brand-950">{service.nombre}</p>
                          <p className="mt-1 text-xs text-slate-500">{formatCatalogPrice(service.precio_base, service.moneda)}</p>
                        </div>
                        <button className="text-xs font-semibold text-red-700 hover:underline" type="button" onClick={() => removeServiceRequest(service.id_servicio)}>Quitar</button>
                      </li>
                    ))}
                  </ul>
                  <div className="mt-3 space-y-1 border-t border-slate-100 pt-3 text-sm font-bold text-brand-950">
                    {Object.entries(totalsByCurrency).map(([currency, total]) => (
                      <p className="flex justify-between" key={currency}><span>Total ({currency})</span><span>{formatCatalogPrice(total, currency)}</span></p>
                    ))}
                  </div>
                  <Link className="mt-4 block rounded-xl border border-brand-200 px-4 py-3 text-center text-sm font-bold text-brand-800 transition hover:bg-brand-50" to="/carrito" onClick={() => setCartOpen(false)}>
                    Ver carrito completo
                  </Link>
                </>
              )}
            </section>
          )}
        </div>

        <div id="menuPrincipal" className={`${menuOpen ? "flex" : "hidden"} w-full flex-col gap-2 pb-2 pt-4 lg:flex lg:w-auto lg:flex-row lg:items-center lg:gap-2 lg:pb-0 lg:pt-0`}>
          {links.map(({ to, label, end }) => (
            <NavLink
              className={({ isActive }) => `rounded-full px-4 py-2.5 text-sm font-semibold transition ${isActive ? "bg-brand-50 text-brand-700" : "text-slate-600 hover:bg-slate-50 hover:text-brand-700"}`}
              to={to}
              end={end}
              key={to}
              onClick={() => setMenuOpen(false)}
            >
              {label}
            </NavLink>
          ))}
          <NavLink
            className={({ isActive }) => `rounded-full px-4 py-2.5 text-sm font-semibold transition ${isActive ? "bg-brand-50 text-brand-700" : "text-slate-600 hover:bg-slate-50 hover:text-brand-700"}`}
            to={auth ? "/cuenta" : "/login"}
            onClick={() => setMenuOpen(false)}
          >
            {auth ? "Mi cuenta" : "Iniciar sesión"}
          </NavLink>
          {canAccessPanel && (
            <NavLink
              className="mt-1 rounded-full bg-brand-700 px-5 py-2.5 text-center text-sm font-semibold text-white shadow-sm transition hover:bg-brand-900 lg:ml-1 lg:mt-0"
              to="/admin"
              state={auth ? undefined : { from: { pathname: "/admin" } }}
              onClick={() => setMenuOpen(false)}
            >
              {auth ? "Mi panel" : "Ingresar al panel"}
            </NavLink>
          )}
          <NavLink
            className="mt-1 rounded-full bg-brand-700 px-5 py-2.5 text-center text-sm font-semibold text-white shadow-sm transition hover:bg-brand-900 lg:ml-3 lg:mt-0"
            to="/contacto"
            onClick={() => setMenuOpen(false)}
          >
            Hablemos de tu proyecto
          </NavLink>
        </div>
      </nav>
    </header>
  );
};

export default Header;
