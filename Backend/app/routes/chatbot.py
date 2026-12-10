import re
import unicodedata
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import PaymentOrder, Producto, Servicio
from .auth import optional_current_user


router = APIRouter(prefix="/chatbot", tags=["asistente virtual"])

STOP_WORDS = {
    "cloudware", "producto", "productos", "servicio", "servicios", "catalogo",
    "precio", "precios", "cuesta", "cuestan", "vale", "valen", "disponible",
    "disponibles", "agotado", "agotados", "stock", "existencias", "hay", "tienen",
    "tiene", "quiero", "saber", "conocer", "mostrar", "muestrame", "buscar",
    "busco", "por", "favor", "que", "cual", "cuales", "como", "cuanto", "cuanta",
    "del", "de", "la", "el", "los", "las", "un", "una", "para", "sobre", "me",
    "puedes", "podrian", "informacion", "ofrecen", "tienes", "ver", "necesito",
    "interesa", "interesado", "quisiera", "gustaria", "informarme", "son", "es",
    "opciones", "existen", "ofrece", "cuantos", "venden", "vende",
}

FAQS = [
    {
        "question": "¿Cómo puedo realizar una compra?",
        "answer": "Explora el catálogo, agrega productos al carrito y selecciona «Finalizar compra». En Checkout podrás revisar tus datos y el total antes de continuar al pago.",
        "links": [
            {"label": "Ver productos", "to": "/productos"},
            {"label": "Ir al carrito", "to": "/carrito"},
        ],
    },
    {
        "question": "¿Qué métodos de pago están disponibles?",
        "answer": "La aplicación está preparada para procesar pagos con Mercado Pago. El pago se inicia desde Checkout cuando la configuración del comercio está habilitada.",
        "links": [{"label": "Ir al carrito", "to": "/carrito"}],
    },
    {
        "question": "¿Cuál es el horario de atención?",
        "answer": "Nuestro horario de atención es de lunes a viernes, de 8:00 a. m. a 5:00 p. m.",
        "links": [{"label": "Contacto", "to": "/contacto"}],
    },
    {
        "question": "¿Cómo puedo contactar a CloudWare?",
        "answer": "Puedes escribir a cloudware@email.com o llamar al +57 321 321 3201.",
        "links": [{"label": "Más información de contacto", "to": "/contacto"}],
    },
    {
        "question": "¿Dónde está ubicada CloudWare?",
        "answer": "CloudWare se encuentra en Medellín, Colombia.",
        "links": [
            {
                "label": "Ver ubicación en Google Maps",
                "href": "https://www.google.com/maps/search/?api=1&query=Medell%C3%ADn%2C%20Colombia",
            },
            {"label": "Contacto", "to": "/contacto"},
        ],
    },
]

ORDER_STATUS_LABELS = {
    "recibido": "recibido",
    "en_proceso": "en proceso",
    "completado": "completado",
    "cancelado": "cancelado",
}
PAYMENT_STATUS_LABELS = {
    "pendiente": "pendiente",
    "aprobada": "aprobada",
    "rechazada": "rechazada",
    "cancelada": "cancelada",
}


class ChatQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=500)

    @field_validator("question")
    @classmethod
    def normalize_question(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized or any(ord(character) < 32 and character not in "\t\n" for character in normalized):
            raise ValueError("La pregunta está vacía o contiene caracteres no permitidos.")
        return normalized


def normalize_text(value: str) -> str:
    decomposed = unicodedata.normalize("NFD", value)
    without_accents = "".join(
        character for character in decomposed
        if unicodedata.category(character) != "Mn"
    )
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s-]", " ", without_accents.casefold())).strip()


def has_term(value: str, terms: tuple[str, ...]) -> bool:
    return any(term in value for term in terms)


def rank_catalog_items(items: list[Any], question: str) -> list[Any]:
    terms = [
        term for term in normalize_text(question).split()
        if len(term) > 2 and term not in STOP_WORDS
    ]

    def score(item: Any) -> int:
        content = normalize_text(" ".join(
            str(value) for value in (
                item.nombre,
                item.codigo,
                item.categoria,
                item.descripcion,
                item.caracteristicas,
            ) if value
        ))
        return sum(term in content for term in terms)

    ranked = [(item, score(item)) for item in items]
    return [
        item for item, item_score in sorted(
            (entry for entry in ranked if entry[1] > 0),
            key=lambda entry: (-entry[1], entry[0].nombre.casefold()),
        )[:3]
    ]


def catalog_response(items: list[Any], question: str, item_type: str) -> dict[str, Any]:
    is_product = item_type == "product"
    label = "productos" if is_product else "servicios"
    matching = rank_catalog_items(items, question)
    specific_terms = [
        term for term in normalize_text(question).split()
        if len(term) > 2 and term not in STOP_WORDS
    ]
    results = matching if matching else (items[:4] if not specific_terms else [])
    if not results:
        return {
            "text": f"No encontré una coincidencia en el catálogo de {label}. Puedes revisar las opciones publicadas o contactar al equipo.",
            "links": [{"label": f"Abrir {label}", "to": "/productos" if is_product else "/servicios"}],
        }

    answers = []
    links = []
    for item in results:
        if is_product:
            price = f"${item.precio:,.0f} {item.moneda}"
            availability = "Disponible." if item.existencias > 0 else "Actualmente agotado."
            detail_path = f"/productos/{item.id_producto}"
        else:
            price = (
                "Cotización según el proyecto"
                if item.precio_base is None
                else f"${item.precio_base:,.0f} {item.moneda}"
            )
            availability = ""
            detail_path = f"/servicios/{item.id_servicio}"
        description = f" {item.descripcion}" if item.descripcion else ""
        features = f" Características: {item.caracteristicas}." if item.caracteristicas else ""
        answers.append(f"{item.nombre}: {price}. {availability}{description}{features}".strip())
        links.append({"label": f"Ver {item.nombre}", "to": detail_path})
    return {"text": "\n\n".join(answers), "links": links}


def order_response(question: str, actor: dict[str, Any] | None, db: Session) -> dict[str, Any]:
    if actor is None:
        return {
            "text": "Para proteger tus datos, solo puedo consultar pedidos asociados a una sesión iniciada. Inicia sesión y vuelve a preguntarme; también puedes revisar el historial en «Mi cuenta».",
            "links": [
                {"label": "Iniciar sesión", "to": "/login"},
                {"label": "Mi cuenta", "to": "/cuenta"},
            ],
        }

    orders = (
        db.query(PaymentOrder)
        .filter(PaymentOrder.id_usuario == int(actor["id_usuario"]))
        .order_by(PaymentOrder.fecha_creacion.desc(), PaymentOrder.id_payment_order.desc())
        .limit(20)
        .all()
    )
    reference = re.search(r"\bcw_[a-z0-9_-]{8,}\b", question, re.IGNORECASE)
    if reference:
        orders = [
            order for order in orders
            if order.reference.casefold() == reference.group(0).casefold()
        ]
    else:
        orders = orders[:3]

    if not orders:
        return {
            "text": (
                "No encontré esa referencia entre los pedidos recientes cargados. Verifica el número o revisa el historial completo; las compras como invitado no aparecen en tu cuenta."
                if reference
                else "No encuentro pedidos asociados a tu cuenta. Las compras realizadas como invitado no aparecen en el historial del perfil."
            ),
            "links": [{"label": "Ver mi historial", "to": "/cuenta"}],
        }

    summary = "\n".join(
        f"{order.reference} · Pedido: {ORDER_STATUS_LABELS.get(order.order_status, order.order_status)} · "
        f"Pago: {PAYMENT_STATUS_LABELS.get(order.status, order.status)} · "
        f"${Decimal(order.amount_in_cents) / Decimal(100):,.2f} {order.currency} · "
        f"{order.fecha_creacion.strftime('%Y-%m-%d') if order.fecha_creacion else 'fecha no disponible'}"
        for order in orders
    )
    return {
        "text": f"Este es el estado de {'tu pedido' if len(orders) == 1 else 'tus pedidos recientes'}:\n\n{summary}",
        "links": [{"label": "Ver historial completo", "to": "/cuenta"}],
    }


def answer_question(
    question: str,
    db: Session,
    actor: dict[str, Any] | None = None,
) -> dict[str, Any]:
    normalized = normalize_text(question)
    if (
        has_term(normalized, ("pedido", "pedidos", "orden", "ordenes", "mi compra", "mis compras"))
        and has_term(normalized, ("estado", "seguimiento", "consultar", "consulta", "donde", "mi ", "mis ", "referencia", "numero"))
    ):
        return order_response(question, actor, db)

    if has_term(normalized, ("pago", "pagos", "pagar", "wompi", "mercado pago", "tarjeta", "metodo de pago")):
        return {"text": FAQS[1]["answer"], "links": FAQS[1]["links"]}
    if has_term(normalized, ("comprar", "compra", "checkout", "carrito", "realizar pedido")):
        return {"text": FAQS[0]["answer"], "links": FAQS[0]["links"]}
    if has_term(normalized, ("horario", "horarios", "atienden", "atencion")):
        return {"text": FAQS[2]["answer"], "links": FAQS[2]["links"]}
    if has_term(normalized, ("ubicacion", "direccion", "donde estan", "mapa", "medellin")):
        return {"text": FAQS[4]["answer"], "links": FAQS[4]["links"]}
    if has_term(normalized, ("correo", "email", "telefono", "contacto", "llamar", "whatsapp")):
        return {"text": FAQS[3]["answer"], "links": FAQS[3]["links"]}
    if has_term(normalized, ("servicio", "servicios", "desarrollo", "consultoria", "diseno")):
        items = (
            db.query(Servicio)
            .filter(Servicio.estado == "activo")
            .order_by(Servicio.nombre)
            .all()
        )
        return (
            catalog_response(items, question, "service")
            if items
            else {
                "text": "No hay servicios publicados en el catálogo por el momento. Contacta al equipo para conversar sobre tu proyecto.",
                "links": [{"label": "Contactar a CloudWare", "to": "/contacto"}],
            }
        )
    if has_term(normalized, ("producto", "productos", "catalogo", "precio", "precios", "cuesta", "cuestan", "existencia", "stock")):
        items = (
            db.query(Producto)
            .filter(Producto.estado == "activo")
            .order_by(Producto.nombre)
            .all()
        )
        return (
            catalog_response(items, question, "product")
            if items
            else {
                "text": "No hay productos publicados en el catálogo por el momento. Puedes contactar al equipo para recibir ayuda.",
                "links": [{"label": "Contactar a CloudWare", "to": "/contacto"}],
            }
        )
    if has_term(normalized, ("empresa", "cloudware", "nosotros", "quienes son", "quienes somos")):
        return {
            "text": "CloudWare ofrece soluciones de tecnología y desarrollo de software para ayudar a los negocios a crecer. Estamos en Medellín y atendemos de lunes a viernes.",
            "links": [{"label": "Conoce CloudWare", "to": "/nosotros"}],
        }
    return {
        "text": "No estoy seguro de haber entendido tu consulta. Puedo orientarte sobre productos, servicios, horarios, contacto, pagos o el estado de tus pedidos.",
        "suggestions": True,
    }


@router.get("/faq")
def list_faqs():
    return {"items": FAQS}


@router.post("")
def ask_chatbot(
    payload: ChatQuestion,
    db: Session = Depends(get_db),
    actor: dict[str, Any] | None = Depends(optional_current_user),
):
    return answer_question(payload.question, db, actor)
