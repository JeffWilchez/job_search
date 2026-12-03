import time
from cv_parser import cargar_cv
from cv_adapter import adaptar_cv
from matcher import puntuar
from render import render_cv_pdf, generar_review
from scrapers.computrabajo import CompuTrabajoScraper

cv = cargar_cv("hoja-de-vida-laura-w.pdf")
scraper = CompuTrabajoScraper()
ofertas = scraper.buscar(cv.terminos_busqueda, usar_cache=True)
rankeadas = puntuar(cv, ofertas)

print(f"\n{len(rankeadas)} ofertas sobre el umbral. Adaptando CVs...\n")

resultados = []
for oferta in rankeadas:
    adaptada = adaptar_cv(cv, oferta)
    if not adaptada:
        continue
    pdf = render_cv_pdf(adaptada, oferta)
    print(f"  ✅ {oferta.title} -> {pdf}")
    resultados.append((oferta, pdf))
    time.sleep(2)

review = generar_review(resultados)
print(f"\n📋 Resumen listo en: {review}")