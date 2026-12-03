import json
from llm import llamar_groq
from matcher import _normalizar, _tokens
from models import CVData, JobOffer

PROMPT_ADAPTAR = """Eres un experto en optimización de hojas de vida para filtros ATS.
Recibirás: (1) la hoja de vida estructurada de una candidata en JSON y (2) una oferta de trabajo.

Tu tarea: adaptar la hoja de vida para maximizar su compatibilidad con la oferta,
devolviendo el MISMO JSON con esta estructura idéntica:
{
  "nombre", "rol", "terminos_busqueda", "resumen",
  "skills": [...],
  "conocimientos": [...],
  "experiencia": [{"cargo", "empresa", "periodo", "descripcion"}],
  "educacion": [...], "keywords": [...],
   "email": "correo de contacto si aparece en el CV, si no ''",
  "telefono": "teléfono de contacto si aparece, si no ''",
  "ciudad": "ciudad de residencia si aparece, si no ''",
}

REGLAS:
1. HECHOS INTOCABLES: empresas, cargos, periodos y educación van EXACTAMENTE
   como en el original. Ni una palabra distinta.
2. PROHIBIDO INVENTAR: no agregues herramientas/software, certificaciones,
   idiomas, logros, cifras ni funciones de áreas que el CV no cubre.
3. PERMITIDO ADAPTAR: en resumen, skills y descripciones puedes usar el
   vocabulario de la oferta para funciones RELACIONADAS con las del CV.
   Ejemplo: si el CV dice "revisión de documentos" y la oferta pide
   "gestión documental" o "redacción de documentos", está bien usarlo.
   Si el CV dice "gestión de talento", puedes decir "gestión humana".
   La relación debe ser real y del mismo campo profesional.
3.1 EXTENSIÓN: el "resumen" debe tener 5-6 frases sólidas (no 2-3):
   quién es la candidata, su formación, su experiencia principal,
   las funciones que domina relacionadas con la oferta, y su interés
   en el cargo. Las "descripcion" de cada experiencia deben tener
   2-4 frases detallando funciones, no una sola línea. Más detalle
   = mejor puntaje ATS, siempre que todo tenga respaldo en el CV.
3.2 "conocimientos": si el CV los tiene, consérvalos todos; puedes
   reformularlos con vocabulario de la oferta (misma regla de
   relaciones del punto 3) y reordenarlos por relevancia.
3.3 PERSONA GRAMATICAL: el "resumen" y las "descripcion" de experiencia
   se escriben en PRIMERA PERSONA ("Gestiono la nómina...", "Realicé
   la revisión de..."), no en tercera persona. Es la candidata hablando
   de su propio perfil.
4. Puedes mencionar el cargo y la empresa de la oferta en el resumen.
5. Reordena las skills poniendo primero las más relevantes para la oferta.
6. "terminos_busqueda" déjalo exactamente igual.
7. Responde ÚNICAMENTE con el JSON, sin texto adicional."""

PROMPT_AUDITOR = """Eres un auditor de hojas de vida. Recibirás un CV ORIGINAL y un CV ADAPTADO.

Verifica que cada afirmación del CV adaptado tenga respaldo en el original.

ES VÁLIDO (apruébalo):
- Reformular con sinónimos o vocabulario relacionado del mismo campo
  (ej: "revisión de documentos" -> "gestión documental",
   "gestión de talento" -> "gestión humana",
   "registro de horas extras" -> "control de novedades de nómina").
- Mencionar el cargo o empresa de la oferta como interés de la candidata.
- Reordenar información existente.

NO ES VÁLIDO (repórtalo):
- Herramientas, software, certificaciones o idiomas que no están en el original.
- Logros, cifras, porcentajes o años de experiencia inventados.
- Funciones de un área profesional distinta sin relación con el CV original.
- Empresas, cargos, periodos o educación modificados.

Responde ÚNICAMENTE con este JSON:
{"aprobado": true, "problemas": []}
Si hay problemas: {"aprobado": false, "problemas": ["descripción de cada problema"]}"""


def _validar_hechos(original: CVData, adaptada: CVData) -> list[str]:
    """Capa 1: hechos duros, comparación exacta. Aquí no hay interpretación."""
    errores = []

    empresas_orig = {_normalizar(e.empresa) for e in original.experiencia}
    for exp in adaptada.experiencia:
        if _normalizar(exp.empresa) not in empresas_orig:
            errores.append(f"empresa modificada o desconocida: '{exp.empresa}'")

    periodos_orig = {_normalizar(e.periodo) for e in original.experiencia}
    for exp in adaptada.experiencia:
        if _normalizar(exp.periodo) not in periodos_orig:
            errores.append(f"periodo modificado en '{exp.empresa}': '{exp.periodo}'")

    educ_orig = {_normalizar(e) for e in original.educacion}
    educ_adap = {_normalizar(e) for e in adaptada.educacion}
    if not educ_adap <= educ_orig:
        errores.append(f"educación modificada: {educ_adap - educ_orig}")

    return errores

def _validar_semantica(original: CVData, adaptada: CVData) -> list[str]:
    mensaje = (
        f"CV ORIGINAL:\n{json.dumps(original.model_dump(exclude={'texto_original'}), ensure_ascii=False, indent=2)}\n\n"
        f"CV ADAPTADO:\n{json.dumps(adaptada.model_dump(exclude={'texto_original'}), ensure_ascii=False, indent=2)}"
    )
    contenido = llamar_groq(
        messages=[
            {"role": "system", "content": PROMPT_AUDITOR},
            {"role": "user", "content": mensaje},
        ],
        temperature=0,
    )
    auditoria = json.loads(contenido)
    return auditoria.get("problemas", [])

def adaptar_cv(cv: CVData, oferta: JobOffer) -> CVData | None:
    """Adapta el CV a la oferta con validación en dos capas.
    Devuelve None si no pasa tras 2 intentos."""

    datos_cv = cv.model_dump(exclude={"texto_original"})
    mensaje_base = (
        f"HOJA DE VIDA (JSON):\n{json.dumps(datos_cv, ensure_ascii=False, indent=2)}\n\n"
        f"OFERTA DE TRABAJO:\n"
        f"Cargo: {oferta.title}\n"
        f"Empresa: {oferta.company}\n"
        f"Skills requeridas: {', '.join(oferta.tags)}\n"
        f"Descripción:\n{oferta.description[:3000]}"
    )

    feedback = ""
    for intento in range(2):
        mensaje = mensaje_base
        if feedback:
            mensaje += (
                f"\n\nTU INTENTO ANTERIOR FUE RECHAZADO POR ESTOS PROBLEMAS, corrígelos:\n{feedback}"
            )
        
        contenido = llamar_groq(
            messages=[
                {"role": "system", "content": PROMPT_ADAPTAR},
                {"role": "user", "content": mensaje},
            ],
            temperature=0.4 if intento == 0 else 0.1,
        )
        adaptada = CVData(**json.loads(contenido), texto_original=cv.texto_original)

        errores = _validar_hechos(cv, adaptada)
        if not errores:
            errores = _validar_semantica(cv, adaptada)

        if not errores:
            return adaptada

        feedback = "\n".join(f"- {e}" for e in errores)
        print(f"  ⚠️  Intento {intento + 1} rechazado: {errores}")

    print(f"  ❌ Oferta '{oferta.title}' descartada: no se pudo adaptar con respaldo en el CV")
    return None