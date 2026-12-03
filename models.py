from datetime import date
from pydantic import BaseModel, Field

class Experiencia(BaseModel):
    cargo: str
    empresa: str = ""
    periodo: str = ""
    descripcion: str = ""

class CVData(BaseModel):
    nombre: str = ""
    rol: str
    terminos_busqueda: list[str] = Field(default_factory=list) 
    email: str = ""
    telefono: str = ""
    ciudad: str = ""
    resumen: str = ""
    skills: list[str] = Field(default_factory=list)
    conocimientos: list[str] = Field(default_factory=list)
    experiencia: list[Experiencia] = Field(default_factory=list)
    educacion: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    texto_original: str = ""

class JobOffer(BaseModel):
    id: str
    title: str
    company: str = ""
    description: str = ""
    tags: list[str] = Field(default_factory=list)
    city: str = ""
    salary_text: str = ""
    listing_date: str = ""
    work_arrangement: str = ""
    apply_url: str = ""
    email: str = ""
    source_url: str = ""
    score: float = 0.0

