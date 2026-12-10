# -*- coding: utf-8 -*-
"""La PLACA DE CIERRE DEL MEDIO en el video bajado (10/12/2026).

El editor: «cuando armás los reels de prueba de videos de policiales cortá la placa final, por ejemplo la que siempre
dejás de Clarín o de cualquier medio que scrappes, si es que la tiene». Los videos de Clarín terminan SIEMPRE con su
cortina: tapas viejas del diario y el logo en negro, o el logo sobre un degradé, de 5 a 8 segundos (los 3 que se
bajaron ese día la tenían). Los de TN, Infobae y La Nación, en general, no. Esos segundos de marca ajena quedaban en
el medio de nuestro reel, antes de nuestra placa.

Cómo se corta, sin tocar el video si hay dudas:
1. Se sacan cuadros de los últimos VENTANA_SEG segundos, uno por segundo, chicos.
2. Gemini los mira y dice desde qué cuadro empieza el cierre del medio (logo en pantalla, animación de marca, tapas,
   «suscribite», redes, créditos). Una marca de agua en una esquina o un zócalo NO son placa.
3. Entre el último cuadro de la noticia y el primero de la placa, ffmpeg busca el cambio de escena exacto y se corta
   ahí (recodificando, con el sonido).
4. Si la IA no contesta, si la «placa» ocupa toda la ventana o si el video quedaría de menos de QUEDA_MIN segundos,
   el video queda como vino.

VIDEO_SIN_PLACA_MEDIO=0 lo apaga.
"""
import os
import re
import subprocess
import tempfile
from pathlib import Path

VENTANA_SEG = 15.0          # cuánto del final se mira
PASO_SEG = 1.0              # un cuadro por segundo
QUEDA_MIN = 4.0             # el video que queda dura al menos esto
PLACA_MAX = 14.0            # una «placa» más larga no es una placa
UMBRAL_ESCENA = 0.08          # el barrido de Clarín (logo sobre degradé) da 0,09

SISTEMA = (
    "Sos editor de video de un diario. Te paso los ÚLTIMOS cuadros de un video de un portal de noticias, uno por "
    "segundo, numerados en orden desde el 1. Muchos medios cierran sus videos con una PLACA o CORTINA propia: el "
    "logo del medio grande en pantalla (Clarín, TN, Infobae, La Nación, LN+, A24, C5N, Telefe, El Doce, etc.), una "
    "animación de marca, tapas viejas del diario, un fondo liso o degradado con el logo, «Suscribite», «Seguinos», "
    "las redes del medio o créditos. Decí si el video termina con esa placa y desde qué cuadro empieza. NO son placa: "
    "un logo chico en una esquina (marca de agua) sobre las imágenes de la noticia, un zócalo o título sobre las "
    "imágenes, una persona hablando, imágenes del hecho, un fundido corto. Mirá los cuadros UNO POR UNO y marcá cada "
    "uno: «N» si muestra la noticia (aunque sea una toma quieta, una cámara de seguridad sin movimiento o la misma "
    "imagen repetida) o «P» si ya es la placa del medio. Si el último cuadro todavía muestra la noticia, no hay "
    "placa. Ante la duda, «N». "
    "Respondé SOLO un JSON: "
    '{"cuadros": ["N", "N", ..., "P"] (uno por cuadro, en orden), "que_es": "qué se ve al final, en una frase"}'
)


def activo() -> bool:
    return (os.environ.get("VIDEO_SIN_PLACA_MEDIO") or "1").strip() != "0"


def _ffmpeg() -> str:
    from reels import reel_bot as R
    try:
        return R.motor()._ffmpeg()
    except Exception:                                # noqa: BLE001
        return "ffmpeg"


def _duracion(clip) -> float:
    from reels import reel_bot as R
    try:
        return float(R.motor().duration_seconds(Path(clip)) or 0)
    except Exception:                                # noqa: BLE001
        return 0.0


def tiempos(dur: float) -> list:
    """Los segundos de los cuadros que se miran: cada PASO_SEG desde VENTANA_SEG antes del final, y el último
    pegado al final."""
    desde = max(0.0, dur - VENTANA_SEG)
    salida, t = [], desde
    while t < dur - 0.6:
        salida.append(round(t, 2))
        t += PASO_SEG
    salida.append(round(max(0.0, dur - 0.3), 2))
    return salida


def cuadros_cola(clip, dur: float, carpeta) -> list:
    """[(segundo, jpg)] de la cola del video, a 480 px de ancho."""
    salida = []
    for i, t in enumerate(tiempos(dur)):
        destino = Path(carpeta) / f"cola_{i:02d}.jpg"
        r = subprocess.run([_ffmpeg(), "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(clip),
                            "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "5", str(destino)],
                           capture_output=True, timeout=60)
        if r.returncode == 0 and destino.is_file() and destino.stat().st_size > 0:
            salida.append((t, destino))
    return salida


def mirar(imagenes: list, medio: str = "", titulo: str = "") -> dict:
    """Gemini mira la cola. {"placa", "desde" (1 = el primer cuadro), "que_es", "via"}. Lanza si no contesta."""
    from reels import ia as IA
    material = (f"Medio: {medio or '(no se sabe)'}\nNoticia: {titulo or '(sin título)'}\n"
                f"Arriba van {len(imagenes)} cuadros, uno por segundo, el 1 es el primero y el {len(imagenes)} el "
                "último del video.")
    partes = [("image/jpeg", Path(i).read_bytes()) for i in imagenes]
    crudo, via = IA.redactar_gemini(SISTEMA, material, max_tokens=300, imagenes=partes)
    datos = IA._parsear(crudo)
    marcas = [str(x).strip().upper()[:1] for x in (datos.get("cuadros") or [])]
    desde = desde_marcas(marcas)
    return {"placa": desde is not None, "desde": desde, "marcas": "".join(marcas),
            "que_es": str(datos.get("que_es") or "")[:200], "via": via}


def desde_marcas(marcas: list) -> int | None:
    """El número (desde 1) del primer cuadro del tramo final de «P», o None si el último no es placa."""
    if not marcas or marcas[-1] != "P":
        return None
    k = len(marcas)
    while k > 0 and marcas[k - 1] == "P":
        k -= 1
    return k + 1


def cambio_de_escena(clip, desde: float, hasta: float) -> float | None:
    """El primer cambio de escena entre `desde` y `hasta` (segundos del video), o None."""
    largo = max(0.1, hasta - desde + 0.05)
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-ss", f"{desde:.2f}", "-t", f"{largo:.2f}", "-i", str(clip),
                        "-vf", f"select='gt(scene,{UMBRAL_ESCENA})',showinfo", "-an", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace", timeout=120)
    for m in re.finditer(r"pts_time:([0-9.]+)", r.stderr or ""):
        t = desde + float(m.group(1))
        if desde < t <= hasta + 0.05:
            return t
    return None


def punto_de_corte(segundos: list, desde_idx: int, dur: float, escena=None) -> tuple:
    """(segundo de corte, motivo si no se corta). `desde_idx` es el índice (desde 0) del primer cuadro de placa."""
    if desde_idx <= 0:
        return None, "la placa ocupa todo lo que se miró: no se toca"
    if desde_idx >= len(segundos):
        return None, "la IA marcó un cuadro que no existe"
    antes, primero = segundos[desde_idx - 1], segundos[desde_idx]
    # El cambio de escena se busca hasta 1,5 s DESPUÉS del primer cuadro marcado: en la prueba con videos reales la
    # IA a veces marcaba como placa el último cuadro de una toma quieta (cámara de seguridad) y se perdía 1,5 s.
    t = escena(antes, min(dur - 0.2, primero + 1.5 * PASO_SEG)) if escena else None
    corte = (t - 0.05) if t else (antes + 0.25)
    if corte < QUEDA_MIN:
        return None, f"quedarían {corte:.1f} s de video"
    if dur - corte > PLACA_MAX:
        return None, f"una placa de {dur - corte:.1f} s no es una placa"
    return round(corte, 2), ""


def cortar(clip, corte: float) -> bool:
    """Deja en `clip` solo hasta `corte`, con el sonido. False si no se pudo (el archivo queda como estaba)."""
    clip = Path(clip)
    tmp = clip.with_name(clip.stem + "_sinplaca.mp4")
    r = subprocess.run([_ffmpeg(), "-y", "-loglevel", "error", "-i", str(clip), "-t", f"{corte:.3f}",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp)],
                       capture_output=True, timeout=300)
    if r.returncode != 0 or not tmp.is_file() or abs(_duracion(tmp) - corte) > 0.5:
        tmp.unlink(missing_ok=True)
        return False
    os.replace(tmp, clip)
    return True


def quitar(clip, medio: str = "", titulo: str = "", mirar_fn=None, escena_fn=None, cortar_fn=None) -> dict:
    """Saca del video bajado la placa de cierre del medio, si la tiene. Nunca lanza.
    {"cortado": bool, "motivo", "seg" (lo que queda), "placa_seg", "que_es", "via"}."""
    if not activo():
        return {"cortado": False, "motivo": "apagado (VIDEO_SIN_PLACA_MEDIO=0)"}
    if not clip or not Path(clip).is_file():
        return {"cortado": False, "motivo": "no está el video"}
    dur = _duracion(clip)
    if dur < QUEDA_MIN + 1:
        return {"cortado": False, "motivo": f"video corto ({dur:.1f} s)"}
    try:
        with tempfile.TemporaryDirectory(prefix="placa_medio_") as t:
            cola = cuadros_cola(clip, dur, t)
            if len(cola) < 3:
                return {"cortado": False, "motivo": "no salieron los cuadros del final"}
            ia = (mirar_fn or mirar)([c for _, c in cola], medio, titulo)
    except Exception as e:                           # noqa: BLE001 — sin la IA, el video queda como vino
        return {"cortado": False, "motivo": "la IA no contestó: " + re.sub(r"key=[^&\s]+", "key=…", str(e))[:160]}
    base = {"que_es": ia.get("que_es") or "", "via": ia.get("via") or "", "marcas": ia.get("marcas") or ""}
    if not ia.get("placa") or not ia.get("desde"):
        return dict(base, cortado=False, motivo="no tiene placa")
    segundos = [s for s, _ in cola]
    corte, motivo = punto_de_corte(segundos, int(ia["desde"]) - 1, dur,
                                   escena_fn or (lambda a, b: cambio_de_escena(clip, a, b)))
    if corte is None:
        return dict(base, cortado=False, motivo=motivo)
    try:
        ok = (cortar_fn or cortar)(clip, corte)
    except Exception as e:                           # noqa: BLE001
        ok, motivo = False, f"{type(e).__name__}: {e}"[:160]
    if not ok:
        return dict(base, cortado=False, motivo=motivo or "ffmpeg no pudo cortar")
    return dict(base, cortado=True, motivo="", seg=corte, placa_seg=round(dur - corte, 1))
