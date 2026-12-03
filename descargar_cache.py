import json
from apify_client import ApifyClient
from config import settings

ACTOR_ID = "santamaria-automations/computrabajo-scraper"
ARCHIVO_CACHE = "cache_ofertas.json"

client = ApifyClient(settings.apify_token)

runs = client.actor(ACTOR_ID).runs().list(limit=1, desc=True).items
if not runs:
    raise SystemExit("No hay corridas previas del actor.")

run = runs[0]
items = [
    item
    for item in client.dataset(run.default_dataset_id).iterate_items()
    if item.get("id") != "RUN_SUMMARY"
]

with open(ARCHIVO_CACHE, "w", encoding="utf-8") as f:
    json.dump(items, f, ensure_ascii=False, indent=2)

print(f"Guardadas {len(items)} ofertas en {ARCHIVO_CACHE}")