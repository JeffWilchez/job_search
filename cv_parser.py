import json
import os
from llm import llamar_groq
from pypdf import PdfReader
from models import CVData

CACHE_CV = "cache_cv.json"

PROMPT_SISTEMA = """Eres un extractor de información de hojas de vida.
Del texto del CV que recibirás, extrae SOLO información presente en el texto
y devuélvela como JSON con EXACTAMENTE esta estructura:

{
  "nombre": "nombre completo de la persona",
  "rol": "cargo o rol profesional principal (ej: 'profesional de recursos humanos')",
  "terminos_busqueda": ["2 a 4 términos AMPLIOS para buscar empleo en portales como Computrabajo"],
  "email": "correo electrónico de contacto (está en el encabezado del CV)",
  "telefono": "número de teléfono o celular de contacto",
  "ciudad": "ciudad de residencia",
  "resumen": "perfil profesional en 3-4 frases, en PRIMERA PERSONA, basado solo en el texto",
  "skills": ["lista", "de", "habilidades", "técnicas", "y", "blandas"],
  "conocimientos": ["conocimientos técnicos o teóricos de la sección 'Conocimientos' del CV; si no existe esa sección, []"],
  "experiencia": [
    {"cargo": "", "empresa": "", "periodo": "", "descripcion": ""}
  ],
  "educacion": ["título - institución - año"],
  "keywords": ["palabras", "clave", "relevantes", "para", "buscar", "empleo"]
}

Reglas para "terminos_busqueda":
- Deben ser términos GENERALES con los que se publican ofertas, NO el título exacto del CV.
  Malo: "técnologo en gestión de recursos humanos"
  Bueno: "recursos humanos", "talento humano", "gestión humana"
- Incluye sinónimos comunes del sector y el nivel del cargo si aplica (ej: "auxiliar contable", "analista de datos").
- NO inventes ningún otro dato que no esté en el texto.
- Responde ÚNICAMENTE con el JSON, sin texto adicional."""

def extraer_texto_pdf(ruta: str) -> str:
    """Extrae el texto plano de todas las páginas del PDF."""
    reader = PdfReader(ruta)
    texto = "\n".join(page.extract_text() or "" for page in reader.pages)
    if not texto.strip():
        raise ValueError(f"No se pudo extraer texto de {ruta} (¿PDF escaneado como imagen?)")
    return texto


def estructurar_cv(texto: str) -> CVData:
    """Pasa el texto del CV por Groq para estructurarlo en CVData."""
    contenido = llamar_groq(
        messages=[
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user", "content": texto},
        ],
        temperature=0,
    )
    return CVData(**json.loads(contenido), texto_original=texto)


# def cargar_cv(ruta: str) -> CVData:
#     """Punto de entrada: PDF -> CVData estructurado."""
#     return estructurar_cv(extraer_texto_pdf(ruta))

def cargar_cv(ruta: str, usar_cache: bool = True) -> CVData:
    """PDF -> CVData. Con usar_cache=True, solo re-procesa con Groq
    si el nombre del archivo cambió desde la última vez."""
    if usar_cache and os.path.exists(CACHE_CV):
        with open(CACHE_CV, encoding="utf-8") as f:
            cache = json.load(f)
        if cache.get("archivo") == ruta:
            print(f"CV cargado desde caché ({CACHE_CV})")
            return CVData(**cache["data"])
        print(f"El archivo cambió ({cache.get('archivo')} -> {ruta}), re-procesando...")

    cv = estructurar_cv(extraer_texto_pdf(ruta))

    with open(CACHE_CV, "w", encoding="utf-8") as f:
        json.dump({"archivo": ruta, "data": cv.model_dump()}, f, ensure_ascii=False, indent=2)

    return cv