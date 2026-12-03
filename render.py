import re
import unicodedata
from datetime import datetime
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML
from config import settings
from models import CVData, JobOffer

def _slug(texto: str) -> str:
    """Nombre de archivo seguro: sin tildes ni caracteres raros."""
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", texto).strip("_")[:40]


def render_cv_pdf(cv: CVData, oferta: JobOffer) -> Path:
    """Genera el PDF del CV adaptado en output/."""
    env = Environment(loader=FileSystemLoader("templates"))
    html = env.get_template("cv.html").render(cv=cv)

    carpeta = Path(settings.output_dir)
    carpeta.mkdir(exist_ok=True)

    nombre = f"cv_{_slug(oferta.company or 'empresa')}_{_slug(oferta.title)}.pdf"
    ruta = carpeta / nombre
    HTML(string=html).write_pdf(ruta)
    return ruta


def generar_review(resultados: list[tuple[JobOffer, Path]]) -> Path:
    """Genera output/review.md con todo lo necesario para aplicar manualmente."""
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M")
    lineas = [
        f"# Ofertas listas para aplicar — {ahora}",
        "",
        f"Total: **{len(resultados)} ofertas** con CV adaptado.",
        "",
    ]

    for i, (oferta, pdf) in enumerate(resultados, 1):
        lineas += [
            f"## {i}. {oferta.title} — {oferta.company or 'Empresa no especificada'}",
            "",
            f"- **Afinidad:** {oferta.score}",
            f"- **Ubicación:** {oferta.city} ({oferta.work_arrangement or 'no especificado'})",
            f"- **Salario:** {oferta.salary_text or 'no especificado'}",
            f"- **Publicada:** {oferta.listing_date}",
            f"- **Aplicar aquí:** {oferta.source_url}",
        ]
        if oferta.email:
            lineas.append(f"- **✉️ Email directo:** {oferta.email}")
        lineas += [
            f"- **CV adaptado:** `{pdf}`",
            "",
            "---",
            "",
        ]

    ruta = Path(settings.output_dir) / "review.md"
    ruta.write_text("\n".join(lineas), encoding="utf-8")
    return ruta