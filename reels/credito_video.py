"""EL CRÉDITO DEL MEDIO, ESCRITO SOBRE EL VIDEO (30/12/2026).

Desde el 21/12 el texto de los reels de prueba de Instagram llevaba «📰 Fuente: Infobae / 🎥 Video: Infobae»
(reels/fuente.py). Los que pasaban las 400 vistas bajaron de 141 de 157 a 9 de 40, y los Shorts de los mismos videos
no cayeron: lo más probable es que Instagram lea esa línea como contenido ajeno. El medio se sigue nombrando, pero
en una leyenda chica arriba a la izquierda del video (abajo va el título y a la derecha, el logo del medio).

Se estampa en una COPIA que va solo a Instagram: el Short y Facebook no cambian. PRUEBA_CREDITO_VIDEO=0 vuelve a la
línea en el texto.
"""
from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from reels import fuente as FUENTE

SEG_PLACA = 5.0          # la placa «Seguinos en redes» del final va sin la leyenda
Y_45, Y_916 = 28, 170    # en 9:16 Instagram tapa los primeros 150 px
X = 28


def activo() -> bool:
    return (os.environ.get("PRUEBA_CREDITO_VIDEO") or "1").strip() != "0"


def texto(medio: str, medio_video: str = "") -> str:
    """«Fuente y video: Infobae» o, si el video es de otro medio, «Fuente: TN · Video: Clarín»."""
    medio, otro = FUENTE.limpio(medio), FUENTE.limpio(medio_video)
    if not medio:
        return f"Video: {otro}" if otro else ""
    return f"Fuente: {medio} · Video: {otro}" if otro and otro != medio else f"Fuente y video: {medio}"


def leyenda_png(leyenda: str, salida: Path) -> Path:
    """La píldora oscura con el crédito, sobre transparente."""
    from PIL import Image, ImageDraw, ImageFont
    from reels.reel_bot import ESTETICA
    f = ImageFont.truetype(str(ESTETICA / "fonts" / "GoogleSans-Variable.ttf"), 28)
    ancho = round(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(leyenda, font=f))
    im = Image.new("RGBA", (ancho + 36, 50), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=25, fill=(0, 0, 0, 160))
    d.text((18, 25), leyenda, font=f, fill=(245, 245, 245, 255), anchor="lm")
    im.save(salida)
    return Path(salida)


def poner(mp4, leyenda: str, destino) -> Path | None:
    """Una copia del reel con la leyenda. None si no se pudo (nunca lanza: el reel sale igual)."""
    try:
        from reels import reel_bot as R
        m = R.motor()
        mp4, destino = Path(mp4), Path(destino)
        if not leyenda or not mp4.is_file():
            return None
        alto = R.dimensiones(mp4)[1]
        dura = float(m.duration_seconds(mp4))
        hasta = dura - SEG_PLACA if dura > SEG_PLACA + 3 else dura
        with tempfile.TemporaryDirectory(prefix="credito_") as t:
            png = leyenda_png(leyenda, Path(t) / "credito.png")
            r = subprocess.run(
                [m._ffmpeg(), "-nostdin", "-y", "-loglevel", "error", "-i", str(mp4), "-i", str(png),
                 "-filter_complex",
                 f"[0:v][1:v]overlay={X}:{Y_916 if alto >= 1900 else Y_45}:enable='lt(t,{hasta:.2f})'[v]",
                 "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "25",
                 "-maxrate", "2500k", "-bufsize", "5000k", "-pix_fmt", "yuv420p", "-c:a", "copy",
                 "-movflags", "+faststart", str(destino)], capture_output=True, timeout=600)
        if r.returncode or not destino.is_file() or destino.stat().st_size < 10240:
            raise RuntimeError(r.stderr.decode("utf-8", "replace")[-200:] or "ffmpeg no dejó un .mp4 válido")
        if abs(float(m.duration_seconds(destino)) - dura) > 1:
            raise RuntimeError("la copia no dura lo mismo")
        return destino
    except Exception as e:                           # noqa: BLE001
        print(f"  el crédito no se pudo escribir en el video ({type(e).__name__}: {str(e)[:160]})", flush=True)
        return None
