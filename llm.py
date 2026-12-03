import re
import time
from groq import Groq, RateLimitError
from config import settings

_client = Groq(api_key=settings.groq_api_key)

def llamar_groq(messages: list[dict], temperature: float = 0.0, max_reintentos: int = 5) -> str:
    """Llama a Groq (formato JSON) con reintentos automáticos ante rate limit.
    Respeta el tiempo de espera que indica el propio error 429."""
    for intento in range(max_reintentos):
        try:
            resp = _client.chat.completions.create(
                model=settings.groq_model,
                response_format={"type": "json_object"},
                temperature=temperature,
                messages=messages,
            )
            return resp.choices[0].message.content

        except RateLimitError as e:
            espera = _segundos_de_espera(str(e)) or (10 * (intento + 1))
            print(f"  ⏳ Rate limit de Groq. Esperando {espera:.0f}s (intento {intento + 1}/{max_reintentos})...")
            time.sleep(espera)

    raise RuntimeError("Groq sigue saturado tras varios reintentos. Intenta más tarde.")


def _segundos_de_espera(mensaje_error: str) -> float | None:
    """Extrae el 'try again in X s' del mensaje de error de Groq."""
    m = re.search(r"try again in ([\d.]+)s", mensaje_error)
    return float(m.group(1)) + 1 if m else None