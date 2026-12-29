# -*- coding: utf-8 -*-
"""La web de las 4 con 10 notas (28/12/2026, nacionales/agenda.py v15), sin red ni IA.

    venv\\Scripts\\python.exe tools\\test_nacionales_web10.py
"""
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")
os.environ["APRENDIZ"] = "0"
for _k in [k for k in os.environ if k.startswith(("NAC_WEB_", "NAC_SHORT_"))]:
    os.environ.pop(_k)
from nacionales import agenda as AG, categorias as CAT, pasada as PA  # noqa: E402

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK  " if condicion else "MAL ") + nombre)
    if not condicion:
        fallas.append(nombre)


AR = timezone(timedelta(hours=-3))
LAS7 = datetime(2026, 12, 29, 7, 2, tzinfo=AR)
INICIO = LAS7.replace(minute=0)

chequear("de fábrica: solo servicio (4) y generales (10), 10 en total",
         AG.topes(INICIO) == {"": 10, "servicios": 4} and AG.web_total() == 10)
os.environ["NAC_WEB_COMPLETA"] = "1"
chequear("NAC_WEB_COMPLETA=1 vuelve a las cantidades de antes, sin tope",
         len(AG.topes(INICIO)) == 11 and AG.topes(INICIO)["virales_short"] == 5 and AG.web_total() is None)
os.environ.pop("NAC_WEB_COMPLETA")
os.environ["NAC_WEB_TOTAL"] = "6"
chequear("NAC_WEB_TOTAL cambia el total", AG.web_total() == 6)
os.environ.pop("NAC_WEB_TOTAL")
for vacia in ("NAC_WEB_COMPLETA", "NAC_WEB_TOTAL"):       # GitHub manda "" si la variable no existe
    os.environ[vacia] = ""
chequear("variables vacías (como las manda GitHub): 10 en total", AG.web_total() == 10 and len(AG.topes(INICIO)) == 2)

TEMAS = ("peajes acceso oeste", "paro docente suteba", "tarifas luz hogares", "colectivos conurbano boleto",
         "hospital garrahan residentes", "ruta cinco autopista obras", "vacunas antigripales campaña",
         "inundaciones salado cuenca", "supermercados inflación alimentos", "universidades presupuesto ley",
         "trenes sarmiento servicio", "combustibles naftas aumento", "alquileres contratos inquilinos",
         "prepagas cuotas afiliados")


def cand(i, titulo, puntos, seccion="economia"):
    return {"url": f"https://www.infobae.com/{seccion}/2026/12/29/n{i}/", "titulo": titulo, "puntos": puntos,
            "fecha": LAS7.timestamp() - 3600, "tema": titulo.lower().split(), "resumen": "", "cuerpo": titulo}


GEN = [cand(i, t, 90 - i) for i, t in enumerate(TEMAS)]
SER = [cand(100 + i, t, 0) for i, t in enumerate(
    ("anses jubilados cobran calendario", "dólar oficial cotiza jueves", "aguinaldo diciembre plazo empleados",
     "plazo fijo bancos rinde", "asignación universal monto enero"))]
pedidas = []


def correr(colas, sirve=lambda c: True):
    pedidas.clear()

    def pieza(c, mem, publicar, carpeta, ahora, dia, redactar, leer, informe, contadas, **kw):
        pedidas.append(c["url"])
        return {"titular": c["titulo"]} if sirve(c) else None
    antes, PA._una_pieza_web = PA._una_pieza_web, pieza
    inf = {}
    try:
        PA.corrida_web(colas, AG.topes(INICIO), {"piezas": {}, "descartadas": {}, "carruseles": {}}, False,
                       Path(tempfile.gettempdir()), LAS7, "2026-12-29", None, None, inf)
    finally:
        PA._una_pieza_web = antes
    return inf["por_categoria"]


r = correr({"": GEN, "servicios": SER})
chequear("salen 10: las 4 de servicio primero y 6 generales, las de más puntos",
         r == {"servicios": 4, "": 6} and pedidas == [c["url"] for c in SER[:4] + GEN[:6]])
r = correr({"": GEN})
chequear("sin notas de servicio, las 10 son generales", r == {"servicios": 0, "": 10} and len(pedidas) == 10)
r = correr({"": GEN, "servicios": SER}, sirve=lambda c: c is not GEN[0] and c is not SER[0])
chequear("si una se cae (sin foto, por ejemplo), entra la que sigue", sum(r.values()) == 10 and len(pedidas) == 12)

# Las de un día que ya pasó no salen (29/12/2026: el martes se subió «quiénes cobran hoy, lunes 28»).
AYER, HOY_1 = LAS7.timestamp() - 14 * 3600, LAS7.timestamp() - 3600


def vence(titulo, fecha=AYER):
    return AG.vencida({"titulo": titulo, "fecha": fecha}, LAS7)


chequear("vencida: la fecha del título ya pasó", vence("ANSES: quiénes cobran hoy, lunes 28 de diciembre de 2026"))
chequear("vencida: «hoy» o «este lunes», publicada ayer",
         vence("Dólar hoy: a cuánto cotiza") and vence("ANSES: quiénes cobran este lunes"))
chequear("vigente: la de hoy, la de mañana y un rango que incluye hoy",
         not vence("ANSES: quiénes cobran hoy, martes 29 de diciembre") and not vence("Dólar hoy: a cuánto cotiza", HOY_1)
         and not vence("ANSES: quiénes cobran este martes")
         and not vence("ANSES: quiénes cobran del 28 al 31 de diciembre"))
chequear("vigente: el cambio de año", not vence("ANSES: quiénes cobran hoy, 4 de enero"))
chequear("no toca las que no son de un día ni las que no son de servicio",
         not vence("De cuánto será la PUAM de ANSES en enero 2027") and not vence("Paro de trenes hoy, lunes 28 de diciembre")
         and not vence("Jubilaciones: qué cambió con la ley del 10 de diciembre"))
_vieja = dict(SER[0], titulo="ANSES: quiénes cobran hoy, lunes 28 de diciembre de 2026", url="vieja")
r = correr({"": [_vieja] + GEN, "servicios": [_vieja] + SER})
chequear("la vencida no sale por ningún lado y su lugar lo ocupa otra",
         "vieja" not in pedidas and sum(r.values()) == 10 and r["servicios"] == 4)

# La de hoy se llama casi igual que la de ayer: el «tema ya contado en 24 h» no la frena, y sale una sola vez.
_hoy = dict(SER[0], titulo="ANSES: quiénes cobran hoy, martes 29 de diciembre de 2026", url="hoy",
            tema=["*anses", "29", "anses", "cobran"])
_ayer = {"titular": "ANSES: quiénes cobran este lunes 28 de diciembre de 2026", "tema": ["*anses", "28", "anses", "cobran"],
         "cuando": (LAS7 - timedelta(hours=23, minutes=58)).isoformat(timespec="seconds")}
_memoria = {"piezas": {"ayer": _ayer}, "descartadas": {}, "carruseles": {}}
pedidas.clear()
_antes, PA._una_pieza_web = PA._una_pieza_web, lambda c, mem, *a, **k: pedidas.append(c["url"]) or mem["piezas"].update(
    {c["url"]: {"titular": c["titulo"], "tema": c["tema"], "cuando": LAS7.isoformat(timespec="seconds")}}) or {"t": 1}
try:
    for _ in range(2):
        PA.corrida_web({"servicios": [_hoy, dict(_hoy, url="hoy2")]}, AG.topes(INICIO), _memoria, False,
                       Path(tempfile.gettempdir()), LAS7 + timedelta(minutes=1), "2026-12-29", None, None, {})
finally:
    PA._una_pieza_web = _antes
chequear("la de ANSES de hoy sale aunque ayer haya salido la de ayer, y una sola vez", pedidas == ["hoy"])
chequear("un tema común contado ayer sí frena",
         not PA.elegir([_hoy], {"piezas": {"ayer": _ayer}, "descartadas": {}}, 1, LAS7))
chequear("la corrida web es la de las 7", AG.CORRIDA_WEB == (7, 0) and AG.modo(INICIO) == "web")

# Los portales de variedad no se bajan (ni se le pide a la IA que marque los virales) si nadie los va a usar.
bajadas = []
_guard = (CAT.bajar, PA.IB.bajar, PA.PO.bajar, PA.SE.juntar, PA._ahora, PA.MEMORIA, PA.corrida_web)
CAT.bajar = lambda *a, **k: bajadas.append(1) or ([], [], {})
PA.IB.bajar = lambda *a, **k: ([dict(g, seccion_feed="economia") for g in GEN], [])
PA.PO.bajar = lambda *a, **k: ([], [], {})
PA.SE.juntar = lambda *a, **k: PA.SE.vacias()
PA._ahora = lambda: LAS7
PA.MEMORIA = Path(tempfile.mkdtemp()) / "nacionales.json"
PA.corrida_web = lambda *a, **k: None
try:
    PA.pasada(False, agenda=True)
    chequear("la web de 10 no baja los portales de variedad", not bajadas)
    os.environ["NAC_WEB_COMPLETA"] = "1"
    PA.pasada(False, agenda=True)
    chequear("la web completa sí los baja", len(bajadas) == 1)
    PA._ahora = lambda: LAS7.replace(hour=4)
    _r = PA.pasada(True, agenda=True)
    chequear("un aviso a las 4 no dispara el carrusel de las 22 (apagado)",
             _r["estado"] == "fuera_de_hora" and not _r["piezas"])
finally:
    os.environ.pop("NAC_WEB_COMPLETA", None)
    CAT.bajar, PA.IB.bajar, PA.PO.bajar, PA.SE.juntar, PA._ahora, PA.MEMORIA, PA.corrida_web = _guard

print(f"\n--- {total - len(fallas)}/{total} correctos ---")
sys.exit(1 if fallas else 0)
