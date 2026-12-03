from apify_client import ApifyClient
from config import settings

ACTOR_ID = "santamaria-automations/computrabajo-scraper"
client = ApifyClient(settings.apify_token)

runs = client.actor(ACTOR_ID).runs().list(limit=1, desc=True).items
dataset_id = runs[0].default_dataset_id

con_arroba = 0
menciones_correo = 0
menciones_plataforma = 0
total = 0

for item in client.dataset(dataset_id).iterate_items():
    if item.get("id") == "RUN_SUMMARY":
        continue
    total += 1
    desc = (item.get("description_full") or "").lower()

    if "@" in desc:
        con_arroba += 1
    if "correo" in desc or "e-mail" in desc or "email" in desc:
        menciones_correo += 1
    if "aplica" in desc or "postul" in desc or "botón" in desc:
        menciones_plataforma += 1

print(f"Total ofertas: {total}")
print(f"Descripción contiene '@':            {con_arroba}")
print(f"Mencionan 'correo/email':            {menciones_correo}")
print(f"Piden aplicar/postularse en sitio:   {menciones_plataforma}")

# Muestra 2 descripciones de ejemplo para ver el formato real
print("\n--- MUESTRA DE DESCRIPCIONES ---")
for i, item in enumerate(client.dataset(dataset_id).iterate_items()):
    if item.get("id") == "RUN_SUMMARY":
        continue
    print(f"\n>>> {item.get('title')} @ {item.get('company')}")
    print((item.get("description_full") or "(VACÍA)")[:400])
    if i >= 1:
        break