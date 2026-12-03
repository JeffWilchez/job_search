import json
import time
from datetime import datetime
from pathlib import Path
import typer
from rich.console import Console
from rich.table import Table
from config import settings
from cv_adapter import adaptar_cv
from cv_parser import cargar_cv
from matcher import puntuar
from render import generar_review, render_cv_pdf
from scrapers.computrabajo import CompuTrabajoScraper

app = typer.Typer(help="Busca ofertas recientes, adapta el CV por oferta y prepara el paquete de aplicación.")
console = Console()

def _cargar_applied() -> dict:
    ruta = Path(settings.applied_file)
    if ruta.exists():
        return json.loads(ruta.read_text(encoding="utf-8"))
    return {"ofertas": {}}


def _guardar_applied(data: dict) -> None:
    Path(settings.applied_file).write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


@app.command()
def run(
    cv: str = typer.Option(..., "--cv", "-c", help="Ruta del CV en PDF"),
    umbral: float = typer.Option(None, "--umbral", "-u", help="Umbral de afinidad (default: .env)"),
    usar_cache: bool = typer.Option(
        False, "--usar-cache", help="Pruebas: usa cache_ofertas.json en vez de llamar a Apify"
    ),
) -> None:
    console.rule("[bold]Job Search Assistant[/bold]")
    console.print(f"Fecha: {datetime.now():%Y-%m-%d %H:%M}")

    # --- 1. CV ---
    console.print("\n[bold]1/5[/bold] Parseando CV...")
    datos_cv = cargar_cv(cv)
    console.print(f"   Rol: [cyan]{datos_cv.rol}[/cyan]")
    console.print(f"   Búsqueda: {datos_cv.terminos_busqueda}")

    # --- 2. Ofertas ---
    console.print("\n[bold]2/5[/bold] Buscando ofertas recientes...")
    scraper = CompuTrabajoScraper()
    ofertas = scraper.buscar(datos_cv.terminos_busqueda, usar_cache=usar_cache)
    console.print(
        f"   {scraper.total_encontradas} ofertas recientes, "
        f"{len(ofertas)} pasan filtros (Bogotá/remoto, sin aprendizaje/prácticas)"
    )

    # --- Deduplicación ---
    applied = _cargar_applied()
    ids_aplicadas = set(applied["ofertas"])
    nuevas = [o for o in ofertas if o.id not in ids_aplicadas]
    omitidas = len(ofertas) - len(nuevas)
    if omitidas:
        console.print(f"   [yellow]{omitidas} ofertas ya procesadas en corridas anteriores (applied.json)[/yellow]")

    if not nuevas:
        console.print("\n[green]No hay ofertas nuevas para procesar hoy.[/green]")
        raise typer.Exit(code=0)

    # --- 3. Matching ---
    console.print("\n[bold]3/5[/bold] Calculando afinidad...")
    rankeadas = puntuar(datos_cv, nuevas, umbral=umbral)
    console.print(f"   {len(rankeadas)} ofertas sobre el umbral")

    if not rankeadas:
        console.print(
            "\n[yellow]Ninguna oferta superó el umbral de afinidad.[/yellow]\n"
            "Baja MATCH_THRESHOLD en .env o usa --umbral 0.05"
        )
        raise typer.Exit(code=0)

    # --- 4. Adaptación + PDFs ---
    console.print("\n[bold]4/5[/bold] Adaptando CV por oferta...")
    resultados = []
    for oferta in rankeadas:
        console.print(f"   → {oferta.title[:60]} @ {oferta.company or 'n/d'} (score {oferta.score})")
        adaptada = adaptar_cv(datos_cv, oferta)
        if not adaptada:
            continue

        pdf = render_cv_pdf(adaptada, oferta)
        resultados.append((oferta, pdf))

        # Marcar como procesada de inmediato (idempotente ante cortes)
        applied["ofertas"][oferta.id] = {
            "titulo": oferta.title,
            "empresa": oferta.company,
            "fecha": datetime.now().isoformat(timespec="seconds"),
            "pdf": str(pdf),
        }
        _guardar_applied(applied)

        time.sleep(2)  # espaciar llamadas a Groq

    # --- 5. Review ---
    console.print("\n[bold]5/5[/bold] Generando review...")
    if not resultados:
        console.print("[red]Ninguna oferta pudo adaptarse sin inventar información.[/red]")
        raise typer.Exit(code=0)

    review = generar_review(resultados)

    tabla = Table(title="Ofertas listas para aplicar")
    tabla.add_column("Score", justify="right")
    tabla.add_column("Cargo")
    tabla.add_column("Empresa")
    tabla.add_column("PDF")
    for oferta, pdf in resultados:
        tabla.add_row(str(oferta.score), oferta.title[:40], (oferta.company or "n/d")[:25], pdf.name)

    console.print(tabla)
    console.print(f"\n📋 Review completo: [bold cyan]{review}[/bold cyan]")
    console.print(f"📁 PDFs en: [bold cyan]{Path(settings.output_dir)}/[/bold cyan]")
    console.print(
        "\n[green]Listo.[/green] Abre el review, entra a cada link de aplicación "
        "y sube el PDF correspondiente."
    )


if __name__ == "__main__":
    app()