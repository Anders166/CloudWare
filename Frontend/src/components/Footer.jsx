import { Link } from "react-router-dom";
import logo from "../assets/images/logo.png";

const enlaces = [
  { to: "/", label: "Inicio" },
  { to: "/productos", label: "Productos" },
  { to: "/servicios", label: "Servicios" },
  { to: "/nosotros", label: "Quiénes somos" },
  { to: "/contacto", label: "Contacto" },
];

const redes = [
  { nombre: "Facebook", url: "https://www.facebook.com/", icono: "f" },
  { nombre: "Instagram", url: "https://www.instagram.com/", icono: "◎" },
  { nombre: "LinkedIn", url: "https://www.linkedin.com/", icono: "in" },
];

const Footer = () => {
  const year = new Date().getFullYear();

  return (
    <footer className="bg-brand-950 text-slate-300">
      <div className="mx-auto grid max-w-7xl gap-10 px-5 py-12 sm:px-8 md:grid-cols-2 lg:px-10 lg:py-14 xl:grid-cols-[1.2fr_0.8fr_1fr_1.2fr]">
        <div>
          <Link to="/" className="inline-flex rounded-lg bg-white px-3 py-1.5" aria-label="CloudWare, ir al inicio">
            <img src={logo} alt="CloudWare" className="h-10 w-auto object-contain" />
          </Link>
          <p className="mt-4 max-w-sm text-sm leading-6 text-slate-400">
            Tecnología cercana para convertir buenas ideas en soluciones digitales que hacen crecer tu negocio.
          </p>
          <h2 className="mt-6 text-xs font-bold uppercase tracking-wider text-white">Síguenos</h2>
          <div className="mt-3 flex gap-3">
            {redes.map(({ nombre, url, icono }) => (
              <a
                key={nombre}
                href={url}
                target="_blank"
                rel="noreferrer"
                aria-label={`${nombre} (abre en una pestaña nueva)`}
                className="flex h-10 w-10 items-center justify-center rounded-full border border-white/15 text-sm font-bold text-slate-200 transition hover:border-mint-400 hover:bg-mint-400 hover:text-brand-950"
              >
                {icono}
              </a>
            ))}
          </div>
        </div>

        <nav aria-label="Enlaces del pie de página">
          <h2 className="text-sm font-bold uppercase tracking-wider text-white">Explora</h2>
          <ul className="mt-4 flex flex-col items-start gap-3 text-sm">
            {enlaces.map(({ to, label }) => (
              <li key={to}>
                <Link className="transition hover:text-mint-400" to={to}>{label}</Link>
              </li>
            ))}
          </ul>
        </nav>

        <div>
          <h2 className="text-sm font-bold uppercase tracking-wider text-white">Hablemos</h2>
          <a className="mt-4 inline-block text-sm transition hover:text-mint-400" href="mailto:cloudware@email.com">cloudware@email.com</a>
          <a className="mt-3 block text-sm transition hover:text-mint-400" href="tel:+573213213201">+57 321 321 3201</a>
          <p className="mt-3 text-sm text-slate-400">Medellín, Colombia</p>
        </div>

        <div>
          <h2 className="text-sm font-bold uppercase tracking-wider text-white">Encuéntranos</h2>
          <a
            href="https://www.google.com/maps/search/?api=1&query=Medell%C3%ADn%2C%20Colombia"
            target="_blank"
            rel="noreferrer"
            className="mt-2 inline-block text-xs text-slate-400 transition hover:text-mint-400"
          >
            Ver Medellín en Google Maps
          </a>
          <iframe
            title="Mapa de Medellín, Colombia en Google Maps"
            src="https://www.google.com/maps?q=Medell%C3%ADn%2C%20Colombia&output=embed"
            className="mt-3 h-36 w-full rounded-xl border border-white/10"
            loading="lazy"
            referrerPolicy="no-referrer-when-downgrade"
          />
        </div>
      </div>

      <div className="border-t border-white/10">
        <div className="mx-auto flex max-w-7xl flex-col gap-2 px-5 py-5 text-xs leading-5 text-slate-500 sm:px-8 md:flex-row md:items-center md:justify-between lg:px-10">
          <p>© {year} CloudWare. Todos los derechos reservados.</p>
          <p>El contenido, diseño y logotipo de este sitio están protegidos por las normas aplicables de propiedad intelectual.</p>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
