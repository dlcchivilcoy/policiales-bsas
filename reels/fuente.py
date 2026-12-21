"""LA FUENTE EN EL TEXTO DE LOS POLICIALES (pedido del editor, 21/12/2026: «para los reels o carruseles
policiales que se suben a @diarioyradio poné en la descripción el texto de la fuente, tanto de la nota como de
la foto o video»).

El 03/10/2026 se había sacado la línea «📰 Fuente: <medio>» (reels/guion.descripcion_tiktok). Vuelve, en un
párrafo aparte del cuerpo y antes del link o de los hashtags, en Instagram y Facebook:

    📰 Fuente: Infobae
    🎥 Video: Infobae

La foto o el video salen de la página de la misma nota, así que el crédito es el del medio. El texto sigue
escrito de cero (no se copia al medio). POL_FUENTE=0 lo apaga.
"""
from __future__ import annotations

import os
import re

MARCA = "📰 Fuente:"


def activa() -> bool:
    return (os.environ.get("POL_FUENTE") or "1").strip() != "0"


def limpio(medio: str) -> str:
    """El nombre del medio sin «https://» ni «www.» (los de la zona vienen muchas veces como su dominio)."""
    medio = " ".join(str(medio or "").split())
    return re.sub(r"^(?:https?://)?(?:www\.)?", "", medio, flags=re.I).rstrip("/")


def linea(medio: str, imagen: str = "foto", medio_imagen: str = "") -> str:
    """«📰 Fuente: <medio>» y abajo «🎥 Video: …» o «📷 Foto: …». "" sin medio o con el interruptor apagado."""
    medio = limpio(medio)
    if not medio or not activa():
        return ""
    etiqueta = "🎥 Video" if imagen == "video" else "📷 Foto"
    return f"{MARCA} {medio}\n{etiqueta}: {limpio(medio_imagen) or medio}"


def poner(texto: str, renglon: str) -> str:
    """La fuente como párrafo antes del link (📲), de la invitación a deslizar (👉) o de los hashtags. Si ya
    está, no se repite."""
    texto = texto or ""
    if not renglon or MARCA in texto:
        return texto
    partes = texto.split("\n\n")
    j = next((k for k, p in enumerate(partes) if p.lstrip().startswith(("📲", "👉", "#"))), len(partes))
    partes.insert(j, renglon)
    return "\n\n".join(p for p in partes if p)


def imagen_de(pieza: dict, como_foto: bool = False) -> str:
    """«video» si lo que se publica es el reel con el video del medio; si no, «foto» (el carrusel y el posteo de
    foto llevan la foto de la nota o un cuadro del video)."""
    if como_foto or not pieza.get("tenia_video"):
        return "foto"
    if any("video del medio no se pudo usar" in str(a) for a in (pieza.get("avisos") or [])):
        return "foto"
    return "video"
