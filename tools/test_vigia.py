# -*- coding: utf-8 -*-
"""El vigía de lo publicado (vigia/), sin red.

    python tools\\test_vigia.py

Los números de «lo normal» imitan las 4 semanas reales con las que se calibró (13/11 → 10/12/2026):
Instagram del diario ~40 por día de semana (17 a la mañana, 8 a la tarde, 13 a la noche) y ~19 el finde.
"""
import os
import sys
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import entorno  # noqa: E402
from vigia import analisis as A  # noqa: E402
from vigia import fuentes as F  # noqa: E402
from vigia import run as R  # noqa: E402

entorno.consola_utf8()
fallas, total = [], 0
TZ = F.TZ_AR


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK " if condicion else "MAL") + " " + nombre)
    if not condicion:
        fallas.append(nombre)


def posteos(dia: date, por_hora: dict) -> list[datetime]:
    """{hora: cantidad} → fechas de ese día en hora argentina."""
    out = []
    for h, n in por_hora.items():
        out += [datetime(dia.year, dia.month, dia.day, h, 5 + i, tzinfo=TZ) for i in range(n)]
    return out


SEMANA = {8: 9, 10: 8, 14: 8, 21: 13}      # 38: mañana 17, tarde 8, noche 13
FINDE = {9: 2, 15: 4, 22: 13}              # 19


def historia(hasta: date, dias: int, cambio=None) -> list[datetime]:
    """`dias` días normales hasta `hasta` inclusive; `cambio(dia)` puede devolver otro reparto."""
    out = []
    for i in range(dias):
        d = hasta - timedelta(days=i)
        reparto = (cambio(d) if cambio else None) or (FINDE if d.weekday() >= 5 else SEMANA)
        out += posteos(d, reparto)
    return out


JUE = date(2026, 12, 10)
SAB = date(2026, 12, 5)

# ─── Días normales: nada que avisar ─────────────────────────────────────────
c = A.contar(historia(JUE, 30), TZ)
chequear("día de semana normal, noche: sin hallazgos", A.revisar_cuenta("IG", c, JUE, ["tarde", "noche"], True) == [])
chequear("día de semana normal, mediodía: sin hallazgos", A.revisar_cuenta("IG", c, JUE, ["madrugada", "mañana"], False) == [])
chequear("sábado normal comparado con findes: sin hallazgos", A.revisar_cuenta("IG", c, SAB, ["tarde", "noche"], True) == [])
chequear("el sábado no se compara con los días de semana",
         all(d.weekday() >= 5 for d in A.dias_de_referencia(SAB)) and len(A.dias_de_referencia(SAB)) == 8)
chequear("un jueves se compara con los 10 días hábiles anteriores",
         len(A.dias_de_referencia(JUE)) == 10 and all(d.weekday() < 5 for d in A.dias_de_referencia(JUE)))

# ─── Se cayó la mañana (ej.: el carrusel de las 10 no salió) ───────────────
sin_manana = A.contar(historia(JUE, 30, lambda d: {14: 8, 21: 13} if d == JUE else None), TZ)
h = A.revisar_cuenta("IG", sin_manana, JUE, ["madrugada", "mañana"], False)
chequear("mañana vacía → FALLA a mediodía", len(h) == 1 and h[0].nivel == "FALLA" and "mañana" in h[0].texto)
chequear("la madrugada (casi vacía siempre) no avisa", not any("madrugada" in x.texto for x in h))

# ─── Salió poco en todo el día ──────────────────────────────────────────────
poco = A.contar(historia(JUE, 30, lambda d: {8: 9, 10: 3, 14: 3, 21: 7} if d == JUE else None), TZ)
h = A.revisar_cuenta("IG", poco, JUE, ["tarde", "noche"], True)
chequear("22 de 38 en el día → AVISO del total", any(x.nivel == "AVISO" and "todo el día" in x.texto for x in h))
casi_nada = A.contar(historia(JUE, 30, lambda d: {8: 5, 21: 2} if d == JUE else None), TZ)
h = A.revisar_cuenta("IG", casi_nada, JUE, ["tarde", "noche"], True)
chequear("7 de 38 → FALLA del total", any(x.nivel == "FALLA" and "todo el día" in x.texto for x in h))
chequear("tarde en 0 con 8 de normal → FALLA de la franja", any(x.nivel == "FALLA" and "tarde" in x.texto for x in h))

# ─── Sin historia suficiente no opina ──────────────────────────────────────
nuevo = A.contar(historia(JUE, 2), TZ)
chequear("con 1 día de referencia no opina", A.revisar_cuenta("IG", nuevo, JUE, ["tarde", "noche"], True, JUE - timedelta(days=1)) == [])
chequear("los días antes de tener datos no cuentan como cero",
         A.revisar_cuenta("IG", A.contar(historia(JUE, 5), TZ), JUE, ["tarde", "noche"], True, JUE - timedelta(days=4)) == [])

# ─── Historias (Instagram solo muestra 24 h: la referencia la anota el vigía) ──
hist = {(JUE - timedelta(days=i)).isoformat(): 19 for i in range(1, 15)}
chequear("19 historias normales: nada", A.revisar_historias("IG", hist, JUE, 18) == [])
h = A.revisar_historias("IG", hist, JUE, 0)
chequear("0 historias → FALLA (ej.: se cayó la tapa de las 05)", len(h) == 1 and h[0].nivel == "FALLA")
chequear("sin referencia anotada todavía no opina", A.revisar_historias("IG", {}, JUE, 0) == [])

# ─── Corridas de GitHub ─────────────────────────────────────────────────────
def corridas(dia_caido=None, n_normal=100, fallas_dia=0):
    out = []
    for i in range(15):
        d = JUE - timedelta(days=i)
        n = 10 if d == dia_caido else n_normal
        for k in range(n):
            out.append({"cuando": datetime(d.year, d.month, d.day, 6, 0, tzinfo=TZ) + timedelta(minutes=9 * k),
                        "flujo": "Publicador Diario",
                        "resultado": "failure" if d == JUE and k < fallas_dia else "success"})
    return out


chequear("corridas normales: nada", A.revisar_corridas("x/y", corridas(), JUE, TZ) == [])
h = A.revisar_corridas("x/y", corridas(dia_caido=JUE), JUE, TZ)
chequear("10 corridas de 100 → FALLA (cron-job.org caído)", len(h) == 1 and h[0].nivel == "FALLA")
h = A.revisar_corridas("x/y", corridas(fallas_dia=4), JUE, TZ)
chequear("4 fallas en el día → AVISO", len(h) == 1 and h[0].nivel == "AVISO" and "falló 4" in h[0].texto)
chequear("flujo que corre poco no se vigila por cantidad",
         A.revisar_corridas("x/y", corridas(dia_caido=JUE, n_normal=2), JUE, TZ) == [])

# ─── Vencimientos ───────────────────────────────────────────────────────────
ahora = datetime(2026, 12, 11, 0, 40, tzinfo=TZ)
chequear("a 45 días no avisa", A.revisar_vencimiento("Meta", ahora + timedelta(days=45), ahora, None) is None)
h = A.revisar_vencimiento("Meta", ahora + timedelta(days=14), ahora, None)
chequear("a 14 días → AVISO", h is not None and h.nivel == "AVISO" and "faltan" in h.texto)
chequear("avisado hace 3 días: no repite", A.revisar_vencimiento("Meta", ahora + timedelta(days=12), ahora, "2026-12-08") is None)
chequear("avisado hace 7 días: repite", A.revisar_vencimiento("Meta", ahora + timedelta(days=9), ahora, "2026-12-04") is not None)
h = A.revisar_vencimiento("Meta", ahora + timedelta(days=5), ahora, "2026-12-10")
chequear("última semana → FALLA todos los días", h is not None and h.nivel == "FALLA")
h = A.revisar_vencimiento("Meta", ahora - timedelta(days=1), ahora, "2026-12-10")
chequear("vencido → FALLA «VENCIÓ»", h is not None and "VENCIÓ" in h.texto)
chequear("sin fecha (no vence) → nada", A.revisar_vencimiento("Meta", None, ahora, None) is None)

# ─── Tokens nunca a la vista ────────────────────────────────────────────────
sucio = ("GET https://graph.facebook.com/v26.0/debug_token?input_token=EAAxxFAKEabcdefghijklmnopqrstuvwxyz0123"
         "&access_token=EAAxxFAKEabcdefghijklmnopqrstuvwxyz0123 falló; Bearer ya29.abcdefghijklmnopqrstuvwxyz0123")
limpio = F._limpio(sucio)
chequear("_limpio tapa tokens de Meta y de Google", "EAAxxFAKE" not in limpio and "ya29.abc" not in limpio)
chequear("fecha() entiende el formato de Meta", F.fecha("2026-12-10T14:05:00+0000") == datetime(2026, 12, 10, 14, 5, tzinfo=timezone.utc))

# ─── El mail ────────────────────────────────────────────────────────────────
asunto, cuerpo = R.armar_mail([A.Hallazgo("FALLA", "Instagram @diarioyradio", "no salió nada a la mañana (lo normal son 17)"),
                               A.Hallazgo("AVISO", "Token de Meta", "vence el 25/01/2027 (faltan 14 días)")],
                              ["Instagram @diarioyradio: 3 publicaciones"], "noche", JUE)
chequear("asunto con fallas y avisos", "1 falla" in asunto and "1 aviso" in asunto and "10/12" in asunto)
chequear("el cuerpo separa lo urgente", cuerpo.index("HAY QUE MIRARLO HOY") < cuerpo.index("PARA TENER EN CUENTA"))
chequear("el mail no lleva tokens", "EAA" not in cuerpo and "token=" not in cuerpo)

# ─── La pasada del mediodía disparada de madrugada no juzga la mañana (12/12/2026) ─
HOY = date(2026, 12, 11)   # viernes: la mañana normal tiene 17
vacia = [{"nombre": "Instagram agro", "leer": lambda d: [{"cuando": t} for t in historia(HOY - timedelta(days=1), 28)]}]
cuentas_orig, yt_orig = R.cuentas, os.environ.pop("YT_TOKEN_JSON", None)
R.cuentas = lambda: vacia
try:
    hz, rs = [], []
    R.revisar_publicaciones(HOY, "mediodia", datetime(2026, 12, 11, 4, 59, tzinfo=TZ), {}, hz, rs)
    chequear("a las 04:59 no avisa nada de la mañana", hz == [] and any("temprano" in r for r in rs))
    hz, rs = [], []
    R.revisar_publicaciones(HOY, "mediodia", datetime(2026, 12, 11, 13, 0, tzinfo=TZ), {}, hz, rs)
    chequear("a las 13:00 con la mañana vacía sí avisa", any("mañana" in h.texto for h in hz))
finally:
    R.cuentas = cuentas_orig
    if yt_orig is not None:
        os.environ["YT_TOKEN_JSON"] = yt_orig

# ─── Sin credenciales no inventa cuentas ────────────────────────────────────
guardadas = {k: os.environ.pop(k, None) for k in list(os.environ) if "TOKEN" in k or k.endswith("_ID")}
chequear("sin claves no hay cuentas que leer", R.cuentas() == [])
os.environ.update({k: v for k, v in guardadas.items() if v is not None})

print(f"\n{total - len(fallas)}/{total} OK")
if fallas:
    print("FALLARON:", *fallas, sep="\n  ")
    sys.exit(1)
