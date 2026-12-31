# -*- coding: utf-8 -*-
"""La corrida única de reels de prueba (nacionales/noche.py, 31/12/2026), sin red y con reloj de mentira.

    venv\\Scripts\\python.exe tools\\test_noche_prueba.py
"""
import json
import os
os.environ["APRENDIZ"] = "0"
os.environ.setdefault("VIDEO_CONTROL", "0")
for k in ("NAC_PRUEBA_TOTAL", "NAC_PRUEBA_NOCHE_UNICA", "NOCHE_PRUEBA_HORA", "NOCHE_PRUEBA_PASO", "NAC_PRUEBA_FB_NOCHE"):
    os.environ.pop(k, None)
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")
from nacionales import noche as N  # noqa: E402
from nacionales import pasada as PA  # noqa: E402
from nacionales import prueba as PR  # noqa: E402

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK  " if condicion else "MAL ") + nombre)
    if not condicion:
        fallas.append(nombre)


TZ = PR.TZ_AR
TOPE = "FalloRed: Instagram: publicar: HTTP 400 — Alcanzaste el número máximo de reels de prueba [9/2207078]"
HORAS = ["21:00", "21:30", "22:00", "22:30", "23:00", "23:30", "00:00", "00:30", "01:00", "01:30", "02:00"]
hh = lambda t: t.strftime("%H:%M")  # noqa: E731
en = lambda d, h, m=0: datetime(2027, 1, d, h, m, tzinfo=TZ)  # noqa: E731

chequear("11 turnos: de 21:00 a 02:00, cada 30 minutos", [hh(t) for t in N.turnos(en(5, 20).date())] == HORAS)
chequear("la 01:30 es todavía la noche anterior", N.noche_de(en(6, 1, 30)).day == 5 and N.noche_de(en(5, 20)).day == 5)


class Mundo:
    """Un día entero: reloj, memoria, notas e Instagram."""
    def __init__(self, notas=14, acepta=lambda n, t: True, armar_min=2):
        self.t, self.mem, self.ig, self.fb, self.yt = en(5, 20), {"piezas": {}, "descartadas": {}, "carruseles": {}}, [], [], []
        self.intentos, self.acepta, self.armar_min = [], acepta, armar_min
        self.notas = [self.nota(i) for i in range(notas)]
        self.nuevas = []                              # (desde cuándo, nota): lo que se publica de noche

    def nota(self, i):
        return {"url": f"https://tn.com.ar/policiales/n{i}", "titulo": f"hecho{i} palabra{i} lugar{i}", "categoria": "policiales",
                "tema": [f"hecho{i}", f"palabra{i}", f"lugar{i}"], "puntos": 100 - i}

    def cands(self, ahora, notas=None, horas=0):
        self.horas = horas
        return [dict(n) for n in self.notas] + [dict(n) for d, n in self.nuevas if d <= ahora], []

    def siguiente(self, cola, contadas, leer, carpeta, redactar, mem, publicar, ahora, informe, cuenta, tope):
        if not cola or cuenta[0] >= tope:
            return None, None
        cuenta[0] += 1
        c = cola.pop(0)
        self.t += timedelta(minutes=self.armar_min)
        return {"nota": c, "url_original": c["url"], "guion": {"titular": c["titulo"], "volanta": "", "seccion": "", "viral": False}}, c

    def publicar(self, pend):
        self.intentos.append((hh(self.t), pend["orden"]))
        if self.acepta(len(self.ig), self.t):
            self.ig.append((hh(self.t), pend["orden"]))
            return {"estado": "ok", "id": f"ig{pend['orden']}"}
        return {"estado": "fallo", "error": TOPE}

    def correr(self, parte):
        PA.cargar = lambda: self.mem
        PA.guardar = lambda m: json.dumps(m)          # tiene que poder guardarse
        PA._lugar_ig = lambda: (50, 50, 100)
        PA._ahora = lambda: self.t
        PR.candidatas_policiales, PR._siguiente, PR.caption_prueba = self.cands, self.siguiente, lambda p: "texto"

        def dormir(s):
            self.t += timedelta(seconds=s)
        return N.corrida(parte, True, ahora_fn=lambda: self.t, dormir=dormir,
                         subir_fn=lambda p, c: {"estado": "ok", "video_url": "u", "caption": c}, ig_fn=self.publicar,
                         fb_fn=lambda p, c: self.fb.append(hh(self.t)) or {"estado": "ok", "id": "f"},
                         short_fn=lambda p, m, d, a: self.yt.append(hh(a)) or {"estado": "ok", "id": "y", "sale": "21:00"})

    def noche(self):
        a = self.correr(1)
        self.fin1 = self.t
        self.t += timedelta(minutes=3)                # la segunda parte arranca unos minutos después
        return a, self.correr(2)


m = Mundo()
i1, i2 = m.noche()
chequear("noche normal: salen los 11, a la hora justa", [h for h, _ in m.ig] == HORAS)
chequear("…del que más promete al que menos", [o for _, o in m.ig] == list(range(1, 12)))
chequear("…se busca en las últimas 24 horas", m.horas == 24)
chequear("…los 11 quedan armados antes de las 21", max(m.yt) < "21:00" and len(m.yt) == 11)
chequear("…Facebook: los 6 de 21:00 a 23:30", m.fb == HORAS[:6])
chequear("…la primera parte termina antes de las 5 horas", m.fin1 - en(5, 20) < timedelta(hours=5) and i1["turnos"] == HORAS[:7])
chequear("…la segunda termina a las 02:00", i2["turnos"] == HORAS[7:] and hh(m.t) == "02:00" and i2["estado"] == "ok")
chequear("…todo queda en la noche del 5", {p["dia"] for p in m.mem["piezas"].values()} == {"2027-01-05"})

# El arranque: la noche en que se subió (31/12/2026) ya había salido la corrida vieja.
for nombre, t, estado in (("un respaldo atrasado del 31/12 no publica", datetime(2026, 12, 31, 22, 10, tzinfo=TZ), "todavia_no"),
                          ("…ni pasada la medianoche", datetime(2027, 1, 1, 0, 40, tzinfo=TZ), "todavia_no")):
    m = Mundo()
    m.t = t
    inf = m.correr(1)
    chequear(nombre, inf["estado"] == estado and not m.ig and not m.fb and not m.yt)
m = Mundo()
m.t = datetime(2027, 1, 1, 19, 45, tzinfo=TZ)
m.correr(1)
m.correr(2)
chequear("el 1/1 publica los 11, aunque el disparo siga siendo a las 19:45", [h for h, _ in m.ig] == HORAS)

m = Mundo(acepta=lambda n, t: n < 4 or t >= en(6, 0, 25))    # corta en 4 y se destraba a las 00:25
m.noche()
chequear("un rechazo no corta la noche: salen 4, se frena y siguen desde las 00:30",
         [h for h, _ in m.ig] == HORAS[:4] + HORAS[7:])
chequear("…y no gasta el reel: van los 8 mejores, en orden", [o for _, o in m.ig] == list(range(1, 9)))
chequear("…reintenta a los 10 minutos del rechazo", ("23:00", 5) in m.intentos and ("23:10", 5) in m.intentos)
chequear("…Facebook sale igual aunque Instagram rechace", len(m.fb) == 6)
rech = [p["ig_prueba"] for p in m.mem["piezas"].values() if p["ig_prueba"]["estado"] == "fallo"]
chequear("…los 3 que no entraron quedan anotados con el motivo", len(rech) == 3 and not
         [p for p in m.mem["piezas"].values() if p["ig_prueba"]["estado"] == "pendiente"])

m = Mundo(acepta=lambda n, t: t.minute % 30 == 10 or n > 0)
m.noche()
chequear("si se libera a los minutos (el de anoche a la misma hora), entra en el reintento", m.ig[0] == ("21:10", 1) and len(m.ig) == 11)

m = Mundo(acepta=lambda n, t: False)
i1, i2 = m.noche()
chequear("si Instagram no acepta ninguno, termina bien y lo dice", not m.ig and i2["estado"] == "sin_piezas" and len(m.yt) == 11)

m = Mundo(notas=5)
m.nuevas = [(en(5, 23, 10), m.nota(50)), (en(6, 0, 50), m.nota(51))]
m.noche()
chequear("faltan videos: publica los que hay y suma los que aparecen de noche (también en la segunda parte)",
         [h for h, _ in m.ig] == HORAS[:5] + ["23:30", "01:00"])

m = Mundo(armar_min=9)
m.noche()
chequear("si armar es lento (9 minutos cada uno), salen los 11 con 5 minutos de demora como mucho", len(m.ig) == 11 and all(
    0 <= (int(h[3:]) - int(t[3:])) <= 5 and h[:2] == t[:2] for (h, _), t in zip(m.ig, HORAS)))

m = Mundo()
m.mem["piezas"] = {f"t{i}": {"prueba": "policiales", "prueba_franja": "tarde", "dia": "2027-01-05", "tema": [], "titular": "x",
                             "ig_prueba": {"estado": "ok"}} for i in range(3)}
m.noche()
chequear("si ese día ya salieron 3 a la tarde, completa 8", len(m.ig) == 8)

m = Mundo()
m.t = en(5, 22, 40)
m.correr(1)
chequear("si arranca tarde (22:40), toma el turno que sigue y no se amontona", [h for h, _ in m.ig][1:3] == ["23:00", "23:30"])
for t, e in ((en(5, 15), "temprano"), (en(6, 7), "fuera_de_hora"), (en(6, 2, 40), "fuera_de_hora")):
    m = Mundo()
    m.t = t
    chequear(f"a las {hh(t)} no hace nada ({e})", m.correr(1)["estado"] == e and not m.intentos)


class Guardia:
    def tomar(self, *a):
        return False


m = Mundo()
PA.cargar = lambda: m.mem
chequear("la de respaldo no repite la noche", N.corrida(1, True, ahora_fn=lambda: m.t, guardia=Guardia())["estado"] == "ya_corrio")

# Un ok nunca vuelve a «pendiente» por la copia vieja de la corrida de policiales de las 23:30.
from tools import guardar_estado as G  # noqa: E402
viejo = {"piezas": {"u": {"cuando": "2027-01-05T20:10", "ig_prueba": {"estado": "pendiente"}}}}
nuevo = {"piezas": {"u": {"cuando": "2027-01-05T20:10", "ig_prueba": {"estado": "ok", "id": "1"}}}}
chequear("la memoria no pierde lo publicado", G.combinar_nacionales(viejo, nuevo)["piezas"]["u"]["ig_prueba"]["estado"] == "ok")

# El interruptor y el workflow.
corridas = []
N.corrida = lambda parte, pub: corridas.append(("noche", parte)) or {"modo": "prueba_noche", "cuando": "", "piezas": [], "descartadas": []}
PR.corrida = lambda g, pub: corridas.append((g, pub)) or {"modo": "prueba_x", "cuando": "", "piezas": [], "descartadas": []}


def main(*args):
    corridas.clear()
    sys.argv = ["prueba", *args]
    PR.main()
    sys.stdout.reconfigure(encoding="utf-8")
    return list(corridas)


chequear("las 20 usan la corrida nueva, parte 1 y parte 2",
         main("--grupo", "policiales") == [("noche", 1)] and main("--grupo", "policiales", "--parte", "2") == [("noche", 2)])
chequear("la de la tarde queda apagada", main("--grupo", "tarde") == [])
os.environ["NAC_PRUEBA_NOCHE_UNICA"] = "0"
chequear("NAC_PRUEBA_NOCHE_UNICA=0 vuelve a las dos de antes, sin segunda parte",
         main("--grupo", "tarde") == [("tarde", False)] and main("--grupo", "policiales") == [("policiales", False)]
         and main("--grupo", "policiales", "--parte", "2") == [])
os.environ.pop("NAC_PRUEBA_NOCHE_UNICA")

print(f"\n--- {total - len(fallas)}/{total} correctos ---")
sys.exit(1 if fallas else 0)
