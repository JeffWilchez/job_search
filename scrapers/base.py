from abc import ABC, abstractmethod
from models import JobOffer

class BaseScraper(ABC):
    """Interfaz para plataformas de empleo.
    En fase 2 del proyecto se enchufa ElEmpleo implementando esta misma interfaz."""

    @abstractmethod
    def buscar(self, queries: list[str], usar_cache: bool = False) -> list[JobOffer]:
        """Busca ofertas recientes del rol y devuelve SOLO las que tienen email."""