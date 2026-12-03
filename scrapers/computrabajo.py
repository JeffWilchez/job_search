import json
import re
from apify_client import ApifyClient
from config import settings
from models import JobOffer
from scrapers.base import BaseScraper

ACTOR_ID = "santamaria-automations/computrabajo-scraper"
EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
EMAILS_BASURA = ("ejemplo", "example", "tucorreo", "email@", "correo@")
ARCHIVO_CACHE = "cache_ofertas.json"

class CompuTrabajoScraper(BaseScraper):
    def __init__(self):
        self.client = ApifyClient(settings.apify_token)
        self.total_encontradas = 0

    def buscar(self, queries: list[str], usar_cache: bool = False) -> list[JobOffer]:
        if usar_cache:
            print(f"Modo caché: leyendo {ARCHIVO_CACHE} (sin gastar créditos)")
            with open(ARCHIVO_CACHE, encoding="utf-8") as f:
                items = json.load(f)
        else:
            run_input = {
                "country": settings.pais,
                "searchQueries": queries,
                "sortBy": "newest",
                "postedWithinDays": 1,
                "includeJobDetails": True,
                "maxResults": settings.max_ofertas_diarias,
                "maxConcurrency": 3,
            }
            print(f"Buscando {queries} en CompuTrabajo {settings.pais.upper()} (últimas 24-48h)...")
            run = self.client.actor(ACTOR_ID).call(run_input=run_input)
            items = list(self.client.dataset(run.default_dataset_id).iterate_items())

        ofertas = []
        for item in items:
            if item.get("id") == "RUN_SUMMARY":
                continue
            self.total_encontradas += 1
            oferta = self._mapear(item)
            if oferta:
                ofertas.append(oferta)

        return ofertas

    def _mapear(self, item: dict) -> JobOffer | None:
        """Convierte un item del actor en JobOffer.
        Devuelve None si la oferta no pasa los filtros de negocio."""
        if not self._pasa_filtros(item):
            return None

        descripcion = item.get("description_full") or ""
        return JobOffer(
            id=str(item.get("id") or ""),
            title=item.get("title") or "",
            company=item.get("company") or "",   # algunas vienen en null
            description=descripcion,
            tags=item.get("tags") or [],
            city=item.get("city") or "",
            salary_text=item.get("salary_text") or "",
            listing_date=item.get("listing_date") or "",
            work_arrangement=item.get("work_arrangement") or "",
            apply_url=item.get("apply_url") or "",
            email=self._extraer_email(descripcion),  # bonus, puede quedar ""
            source_url=item.get("source_url") or "",
        )

    @staticmethod
    def _pasa_filtros(item: dict) -> bool:
        """Reglas de negocio: ubicación y tipo de contrato."""
        titulo = (item.get("title") or "").lower()
        contrato = (item.get("contract_type") or "").lower()

        # Descartar aprendizaje SENA y prácticas universitarias
        texto = f"{titulo} {contrato}"
        if any(p in texto for p in ("aprendiz", "aprendizaje", "practicante", "prácticas")):
            return False

        # Ubicación: presencial/híbrido solo Bogotá; remoto puede ser cualquier ciudad
        modalidad = (item.get("work_arrangement") or "").lower()
        ciudad = (item.get("city") or "").lower()
        if modalidad != "remote" and "bogotá" not in ciudad and "bogota" not in ciudad:
            return False

        return True

    @staticmethod
    def _extraer_email(texto: str) -> str:
        """Primer email válido del texto, o '' si no hay."""
        for email in EMAIL_REGEX.findall(texto):
            if not any(basura in email.lower() for basura in EMAILS_BASURA):
                return email
        return ""