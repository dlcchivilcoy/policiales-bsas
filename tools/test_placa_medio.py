# -*- coding: utf-8 -*-
"""La placa de cierre del medio (reels/placa_medio.py), sin red ni IA.

    venv\\Scripts\\python.exe tools\\test_placa_medio.py

Con video real (genera un mp4 con ffmpeg): noticia en gris 8 s + «placa» blanca 4 s; la IA es de mentira.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")

from reels import placa_medio as PM  # noqa: E402

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK " if condicion else "MAL") + " " + nombre)
    if not condicion:
        fallas.append(nombre)


# --- las marcas de la IA ---------------------------------------------------------------------------------------
chequear("marcas: el primer cuadro del tramo final de placa", PM.desde_marcas(list("NNNNPPP")) == 5)
chequear("marcas: si termina en noticia, no hay placa", PM.desde_marcas(list("NNPPN")) is None)
chequear("marcas: una P suelta en el medio no cuenta", PM.desde_marcas(list("NPNNPP")) == 5)
chequear("marcas: vacío", PM.desde_marcas([]) is None)

# --- los cuadros que se miran ----------------------------------------------------------------------------------
t = PM.tiempos(55.2)
chequear("tiempos: arranca 15 s antes del final", abs(t[0] - 40.2) < 0.01)
chequear("tiempos: el último pegado al final", abs(t[-1] - 54.9) < 0.01 and len(t) == 16)
chequear("tiempos: video corto, desde el principio", PM.tiempos(8.0)[0] == 0.0)

# --- el punto de corte -----------------------------------------------------------------------------------------
seg = [40.0 + i for i in range(16)]
c, m = PM.punto_de_corte(seg, 10, 55.5, escena=lambda a, b: 50.4)
chequear("corte: en el cambio de escena, un poquito antes", c == 50.35 and not m)
c, m = PM.punto_de_corte(seg, 10, 55.5, escena=lambda a, b: None)
chequear("corte: sin cambio de escena, apenas después del último cuadro de noticia", c == 49.25)
_vent = []
PM.punto_de_corte(seg, 10, 55.5, escena=lambda a, b: _vent.append((a, b)))
chequear("corte: busca la escena hasta 1,5 s después del primer cuadro marcado", _vent == [(49.0, 51.5)])
c, m = PM.punto_de_corte(seg, 0, 55.5)
chequear("corte: si todo es placa no se toca", c is None and "todo" in m)
c, m = PM.punto_de_corte([0.0, 1.0, 2.0, 3.0, 4.0, 5.0], 2, 6.0, escena=lambda a, b: None)
chequear("corte: si quedaría muy corto no se toca", c is None and "quedarían" in m)
c, m = PM.punto_de_corte([10.0 + i for i in range(16)], 2, 40.0, escena=lambda a, b: None)
chequear("corte: una «placa» de más de 14 s no es placa", c is None and "no es una placa" in m)

# --- apagado y sin IA ------------------------------------------------------------------------------------------
os.environ["VIDEO_SIN_PLACA_MEDIO"] = "0"
chequear("VIDEO_SIN_PLACA_MEDIO=0 lo apaga", PM.quitar("x.mp4")["motivo"].startswith("apagado"))
os.environ.pop("VIDEO_SIN_PLACA_MEDIO")
chequear("sin archivo no hace nada", PM.quitar("no-existe.mp4")["cortado"] is False)

# --- con un video de verdad ------------------------------------------------------------------------------------
with tempfile.TemporaryDirectory() as d:
    mp4 = Path(d) / "v.mp4"
    ff = PM._ffmpeg()
    r = subprocess.run([ff, "-y", "-loglevel", "error",
                        "-f", "lavfi", "-i", "color=c=gray:s=320x240:d=8:r=25",
                        "-f", "lavfi", "-i", "color=c=white:s=320x240:d=4:r=25",
                        "-f", "lavfi", "-i", "sine=frequency=440:duration=12",
                        "-filter_complex", "[0][1]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-map", "2",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(mp4)],
                       capture_output=True)
    if r.returncode != 0:
        print("(sin ffmpeg con lavfi: se saltea la prueba con video)")
    else:
        vistos = []

        def ia_falsa(imgs, medio, titulo):
            vistos.append(len(imgs))
            # 12 s → cuadros en 0,1,…,11 y 11,7: del 9.º (segundo 8) en adelante es la placa blanca
            return {"placa": True, "desde": 9, "marcas": "N" * 8 + "P" * (len(imgs) - 8), "que_es": "logo", "via": "test"}

        res = PM.quitar(mp4, "Clarín", "Algo", mirar_fn=ia_falsa)
        chequear("video: la IA vio la cola entera", vistos and vistos[0] == 13)
        chequear("video: cortó la placa", res.get("cortado") and abs(res["seg"] - 7.95) < 0.15)
        chequear("video: quedan ~8 s, con sonido", abs(PM._duracion(mp4) - 8.0) < 0.3 and b"Audio" in subprocess.run(
            [ff, "-i", str(mp4)], capture_output=True).stderr)
        res2 = PM.quitar(mp4, "TN", "Algo", mirar_fn=lambda *a: {"placa": False, "desde": None})
        chequear("video: sin placa no se toca", res2["cortado"] is False and abs(PM._duracion(mp4) - 8.0) < 0.3)
        res3 = PM.quitar(mp4, "TN", "Algo", mirar_fn=lambda *a: 1 / 0)
        chequear("video: si la IA falla queda como vino", res3["cortado"] is False and "IA" in res3["motivo"])

print(f"\n--- {total - len(fallas)}/{total} correctos ---")
sys.exit(1 if fallas else 0)
