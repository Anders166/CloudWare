import automationImage from "../assets/images/automation.jpg";
import cloudImage from "../assets/images/cloud.jpg";
import cybersecurityImage from "../assets/images/cybersecurity.jpg";
import dashboardImage from "../assets/images/dashboard.jpg";
import mobileImage from "../assets/images/mobiledev.jpg";
import screenImage from "../assets/images/screen.jpg";
import testingImage from "../assets/images/testing.jpg";
import uiImage from "../assets/images/ui.jpg";

const visualMatches = [
  { pattern: /automat|flujo/i, image: automationImage },
  { pattern: /nube|cloud|infraestructura/i, image: cloudImage },
  { pattern: /seguridad|ciber/i, image: cybersecurityImage },
  { pattern: /m[oó]vil|mobile|aplicaci[oó]n/i, image: mobileImage },
  { pattern: /dise[nñ]o|interfaz|ux|ui/i, image: uiImage },
  { pattern: /prueba|calidad|testing/i, image: testingImage },
  { pattern: /panel|dashboard|anal[ií]tica/i, image: dashboardImage },
];

export function getCatalogImage(item) {
  if (item.imagen_url) return item.imagen_url;
  const description = `${item.categoria || ""} ${item.nombre || ""}`;
  return visualMatches.find(({ pattern }) => pattern.test(description))?.image || screenImage;
}

export function formatCatalogPrice(price, currency = "COP") {
  if (price === null || price === undefined || price === "") return "Cotizar";
  const formatted = new Intl.NumberFormat("es-CO", {
    maximumFractionDigits: 2,
  }).format(Number(price));
  return `${currency} ${formatted}`;
}

export function splitCatalogLines(value) {
  return value ? value.split(/\r?\n/).map((line) => line.trim()).filter(Boolean) : [];
}
