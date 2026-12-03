import unicodedata
from config import settings
from models import CVData, JobOffer

STOPWORDS = {
    "de", "la", "el", "en", "y", "del", "los", "las", "para", "con",
    "por", "un", "una", "al", "se", "su", "sus", "mi", "mis", "o",
}

def _normalizar(texto: str) -> str:
    """Minúsculas y sin tildes, para comparar 'gestión' con 'gestion'."""
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def _tokens(texto: str) -> set[str]:
    """Palabras significativas de un texto (sin stopwords ni palabras cortas)."""
    return {
        t.strip(".,;:()")
        for t in _normalizar(texto).split()
        if len(t.strip(".,;:()")) > 2 and t.strip(".,;:()") not in STOPWORDS
    }


def tokens_cv(cv: CVData) -> set[str]:
    """Todos los tokens de skills + keywords del CV."""
    tokens: set[str] = set()
    for termino in cv.skills + cv.keywords:
        tokens |= _tokens(termino)
    return tokens


def puntuar(
    cv: CVData,
    ofertas: list[JobOffer],
    umbral: float | None = None,
) -> list[JobOffer]:
    """Score = 70% tokens en (título+tags) + 30% tokens en descripción.
    Filtra por umbral y ordena de mayor a menor afinidad.
    Guarda en o.score_detalle los tokens que hicieron match (para debug)."""
    if umbral is None:
        umbral = settings.match_threshold

    base = tokens_cv(cv)
    if not base:
        return []

    for o in ofertas:
        tokens_principal = _tokens(f"{o.title} {' '.join(o.tags)}")
        tokens_secundario = _tokens(o.description)

        hits_p = base & tokens_principal
        hits_s = base & tokens_secundario

        o.score = round(
            0.7 * (len(hits_p) / len(base)) + 0.3 * (len(hits_s) / len(base)),
            3,
        )
        # atributo temporal para diagnóstico (no es campo del modelo)
        o.__dict__["score_detalle"] = sorted(hits_p | hits_s)

    filtradas = [o for o in ofertas if o.score >= umbral]
    return sorted(filtradas, key=lambda o: o.score, reverse=True)