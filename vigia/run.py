# -*- coding: utf-8 -*-
"""Vigía de lo publicado y de los vencimientos. Manda un mail SOLO si encuentra algo.

Por qué existe (11/12/2026): los problemas más caros de 2026 fueron corridas que GitHub daba por
«bien» y no publicaban (secret desfasado, .doc en vez de .docx, PAT del Apps Script vencido,
videos perdidos en silencio). Todos se descubrieron mirando las redes a mano, días después.
Este vigía no le cree a los sistemas: le pregunta a Instagram, Facebook y YouTube qué hay
publicado y lo compara con lo normal de cada cuenta (vigia/analisis.py).

Dos pasadas por día:
  --mediodia   13:00  ¿salió lo de la madrugada y la mañana de HOY?
  --noche      00:40  ¿salió lo de la tarde y la noche de AYER, y el total del día? Además:
                      historias, corridas de GitHub, Shorts programados que quedaron privados y
                      vencimientos de tokens y claves (Meta, YouTube, Cloudflare, Buffer, PAT).

Uso:  python -m vigia.run --noche [--simular] [--dia AAAA-MM-DD] [--probar-mail]
      --simular: no manda el mail ni guarda la memoria; imprime el informe.
      --probar-mail: manda el informe aunque esté todo normal (para ver que el mail llega).

Si encuentra una FALLA y no pudo mandar el mail, termina con código 1: así GitHub avisa igual.
"""
import argparse
import json
import os
import smtplib
import ssl
import sys
import time
from datetime import date, datetime, timedelta
from email.mime.text import MIMEText

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import entorno  # noqa: E402
from vigia import analisis as A  # noqa: E402
from vigia import fuentes as F  # noqa: E402

MEMORIA = os.path.join(RAIZ, "estado", "vigia.json")
DIAS_DE_DATOS = 30
REPOS = ("dlcchivilcoy/social_publisher", "dlcchivilcoy/policiales-bsas")

# Vencimientos que no se pueden leer por API: la fecha se carga a mano (y se cambia acá al renovar).
VENCIMIENTOS_FIJOS = {
    "Clave de Buffer (X y TikTok)": "2027-11-03",
    "PAT de GitHub de cron-job.org (dispara los 42 jobs)": "2027-06-09",
}

QUE_HACER = {
    "Meta": "Renovar el token en developers.facebook.com (Explorador de la API Graph → token de página) "
            "y cargarlo con «Sincronizar credenciales.bat» y en los secrets de policiales-bsas.",
    "YouTube": "Volver a autorizar el canal (token de YouTube) y actualizar el secret.",
    "GitHub": "Mirar en cron-job.org si los jobs siguen activos y si el último resultado es 200/204.",
}


def _leer_memoria() -> dict:
    try:
        with open(MEMORIA, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def _guardar_memoria(m: dict) -> None:
    os.makedirs(os.path.dirname(MEMORIA), exist_ok=True)
    with open(MEMORIA, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1, sort_keys=True)


def _con_reintento(fn, intentos: int = 2):
    for i in range(intentos):
        try:
            return fn()
        except F.ErrorFuente:
            if i == intentos - 1:
                raise
            time.sleep(20)


def cuentas() -> list[dict]:
    """Las cuentas a vigilar, con lo que haga falta para leerlas. Las que no tienen claves se saltean."""
    e = F.entorno
    agro_tok = e("AGRO_FACEBOOK_PAGE_ACCESS_TOKEN") or e("AGRO_INSTAGRAM_ACCESS_TOKEN")
    out = [
        {"nombre": "Instagram @diarioyradio", "ok": e("INSTAGRAM_USER_ID") and e("INSTAGRAM_ACCESS_TOKEN"),
         "leer": lambda d: F.ig_posteos(e("INSTAGRAM_USER_ID"), e("INSTAGRAM_ACCESS_TOKEN"), d),
         "historias": lambda: F.ig_historias(e("INSTAGRAM_USER_ID"), e("INSTAGRAM_ACCESS_TOKEN")),
         "clave_historias": "diario"},
        {"nombre": "Facebook Diario La Campaña", "ok": e("FACEBOOK_PAGE_ID") and e("FACEBOOK_PAGE_ACCESS_TOKEN"),
         "leer": lambda d: F.fb_posteos(e("FACEBOOK_PAGE_ID"), e("FACEBOOK_PAGE_ACCESS_TOKEN"), d)},
        {"nombre": "Instagram @diarioyradioagro", "ok": e("AGRO_INSTAGRAM_USER_ID") and agro_tok,
         "leer": lambda d: F.ig_posteos(e("AGRO_INSTAGRAM_USER_ID"), agro_tok, d),
         "historias": lambda: F.ig_historias(e("AGRO_INSTAGRAM_USER_ID"), agro_tok),
         "clave_historias": "agro"},
        {"nombre": "Facebook Diario y Radio Agro", "ok": e("AGRO_FACEBOOK_PAGE_ID") and e("AGRO_FACEBOOK_PAGE_ACCESS_TOKEN"),
         "leer": lambda d: F.fb_posteos(e("AGRO_FACEBOOK_PAGE_ID"), e("AGRO_FACEBOOK_PAGE_ACCESS_TOKEN"), d)},
    ]
    return [c for c in out if c["ok"]]


def revisar_publicaciones(dia: date, modo: str, ahora: datetime, memoria: dict, hallazgos: list, resumen: list):
    desde = datetime.combine(dia - timedelta(days=DIAS_DE_DATOS), datetime.min.time(), F.TZ_AR)
    desde_dato = (desde + timedelta(days=1)).date()
    franjas = ["madrugada", "mañana"] if modo == "mediodia" else ["tarde", "noche"]
    con_total = modo == "noche"
    # 12/12/2026: GitHub disparó la pasada de las 13:00 a las 04:59 y avisó que agro «no sacó nada a la
    # mañana» cuando la mañana todavía no había empezado. Solo se juzgan las franjas que ya terminaron.
    fin_franja = {n: b for _, b, n in A.FRANJAS}
    if dia == ahora.date():
        franjas = [f for f in franjas if fin_franja[f] <= ahora.hour]
    if not franjas and not con_total:
        resumen.append(f"Publicaciones: es temprano ({ahora:%H:%M}), todavía no terminó ninguna franja; no se revisan")
        return

    def _una(nombre, fechas):
        conteo = A.contar(fechas, F.TZ_AR)
        hallazgos.extend(A.revisar_cuenta(nombre, conteo, dia, franjas, con_total, desde_dato))
        c = conteo.get(dia, {})
        parte = c.get("total", 0) if con_total else sum(c.get(f, 0) for f in franjas)
        resumen.append(f"{nombre}: {parte} publicaciones" + ("" if con_total else " hasta el mediodía"))

    for c in cuentas():
        try:
            filas = _con_reintento(lambda: c["leer"](desde))
        except F.ErrorFuente as x:
            hallazgos.append(A.Hallazgo("FALLA", c["nombre"], f"no pude leer lo publicado: {x}"))
            continue
        _una(c["nombre"], [f["cuando"] for f in filas])
        if modo == "noche" and c.get("historias"):
            try:
                n = len(_con_reintento(c["historias"]))
            except F.ErrorFuente as x:
                hallazgos.append(A.Hallazgo("AVISO", c["nombre"], f"no pude leer las historias: {x}"))
            else:
                hist = memoria.setdefault("historias", {}).setdefault(c["clave_historias"], {})
                hallazgos.extend(A.revisar_historias(c["nombre"] + " (historias)", hist, dia, n))
                hist[dia.isoformat()] = n
                for viejo in sorted(hist)[:-40]:
                    del hist[viejo]
                resumen.append(f"{c['nombre']}: {n} historias en las últimas 24 h")

    # YouTube: los Shorts de policiales, nacionales y agro van al canal de Radio del Centro.
    tok = F.entorno("YT_TOKEN_JSON")
    if tok:
        try:
            acceso = _con_reintento(lambda: F.yt_acceso(tok))
            canal, videos = _con_reintento(lambda: F.yt_videos(acceso, desde))
        except F.ErrorFuente as x:
            hallazgos.append(A.Hallazgo("FALLA", "YouTube Radio del Centro", f"no pude leer el canal: {x}"))
        else:
            _una(f"YouTube {canal} (Shorts)", [v["cuando"] for v in videos])
            for v in videos:
                if v["privado"] and v["programado"] and v["programado"] < ahora - timedelta(hours=2):
                    hallazgos.append(A.Hallazgo("FALLA", f"YouTube {canal}",
                                                f"el Short «{v['titulo']}» estaba programado para el "
                                                f"{v['programado'].astimezone(F.TZ_AR):%d/%m %H:%M} y sigue privado"))


def revisar_corridas(dia: date, hallazgos: list, resumen: list):
    tok = F.entorno("GH_TOKEN") or F.entorno("GITHUB_TOKEN")
    desde = datetime.combine(dia - timedelta(days=15), datetime.min.time(), F.TZ_AR)
    for repo in REPOS:
        try:
            corr = _con_reintento(lambda: F.gh_corridas(repo, desde, dia, tok or None))
        except F.ErrorFuente as x:
            hallazgos.append(A.Hallazgo("AVISO", f"GitHub {repo}", str(x)))
            continue
        hallazgos.extend(A.revisar_corridas(repo, corr, dia, F.TZ_AR))
        n = sum(1 for c in corr if c["cuando"].astimezone(F.TZ_AR).date() == dia)
        resumen.append(f"GitHub {repo.split('/')[1]}: {n} corridas")


def revisar_vencimientos(ahora: datetime, memoria: dict, hallazgos: list, resumen: list):
    avisados = memoria.setdefault("vencimientos_avisados", {})

    def _ver(nombre, vence):
        h = A.revisar_vencimiento(nombre, vence, ahora, avisados.get(nombre))
        if h:
            hallazgos.append(h)
            avisados[nombre] = ahora.date().isoformat()
        if vence:
            resumen.append(f"{nombre}: vence el {vence.astimezone(F.TZ_AR):%d/%m/%Y}")

    vistos = set()
    for var, nombre in (("FACEBOOK_PAGE_ACCESS_TOKEN", "Token de Meta del diario (Facebook)"),
                        ("INSTAGRAM_ACCESS_TOKEN", "Token de Meta del diario (Instagram)"),
                        ("AGRO_FACEBOOK_PAGE_ACCESS_TOKEN", "Token de Meta de agro")):
        tok = F.entorno(var)
        if not tok or tok in vistos:
            continue
        vistos.add(tok)
        try:
            info = _con_reintento(lambda: F.meta_token(tok))
        except F.ErrorFuente as x:
            hallazgos.append(A.Hallazgo("FALLA", nombre, f"no se pudo revisar: {x}"))
            continue
        if not info["valido"]:
            hallazgos.append(A.Hallazgo("FALLA", nombre, "Meta dice que ya NO es válido. " + QUE_HACER["Meta"]))
            continue
        _ver(nombre, info["vence"])
        _ver(nombre + ", acceso a datos", info["datos_vencen"])

    for var, nombre in (("YT_TOKEN_JSON", "Token de YouTube de Radio del Centro"),
                        ("YT_SHORTS_TOKEN_JSON", "Token de YouTube del Diario")):
        if F.entorno(var):
            try:
                _con_reintento(lambda: F.yt_acceso(F.entorno(var)))
            except F.ErrorFuente as x:
                hallazgos.append(A.Hallazgo("FALLA", nombre, f"{x}. {QUE_HACER['YouTube']}"))

    if F.entorno("CF_API_TOKEN"):
        try:
            cf = _con_reintento(lambda: F.cloudflare_token(F.entorno("CF_API_TOKEN")))
        except F.ErrorFuente as x:
            hallazgos.append(A.Hallazgo("AVISO", "Token de Cloudflare (imágenes IA)", f"no se pudo revisar: {x}"))
        else:
            if not cf["valido"]:
                hallazgos.append(A.Hallazgo("FALLA", "Token de Cloudflare (imágenes IA)", "Cloudflare dice que no es válido"))
            else:
                _ver("Token de Cloudflare (imágenes IA)", cf["vence"])

    for nombre, iso in VENCIMIENTOS_FIJOS.items():
        _ver(nombre, datetime.combine(date.fromisoformat(iso), datetime.min.time(), F.TZ_AR))


def armar_mail(hallazgos: list, resumen: list, modo: str, dia: date) -> tuple[str, str]:
    fallas = [h for h in hallazgos if h.nivel == "FALLA"]
    avisos = [h for h in hallazgos if h.nivel == "AVISO"]
    cuando = f"hoy {dia:%d/%m} a la mañana" if modo == "mediodia" else f"el {dia:%d/%m}"
    partes = []
    if fallas:
        partes.append(f"{len(fallas)} falla" + ("s" if len(fallas) > 1 else ""))
    if avisos:
        partes.append(f"{len(avisos)} aviso" + ("s" if len(avisos) > 1 else ""))
    asunto = f"Vigía de las redes: {' y '.join(partes)} ({cuando})"
    lineas = [f"El vigía revisó lo publicado {cuando} y encontró esto:", ""]
    if fallas:
        lineas += ["HAY QUE MIRARLO HOY:"] + [f"  • {h.tema}: {h.texto}" for h in fallas] + [""]
    if avisos:
        lineas += ["PARA TENER EN CUENTA:"] + [f"  • {h.tema}: {h.texto}" for h in avisos] + [""]
    if any("GitHub" in h.tema for h in hallazgos):
        lineas += ["Qué hacer con GitHub: " + QUE_HACER["GitHub"], ""]
    lineas += ["«Lo normal» es la mediana de los mismos días de las semanas anteriores (lunes a viernes por",
               "un lado, sábados y domingos por el otro). Si fue feriado o se cambió la grilla a propósito,",
               "puede ser normal: el vigía se acomoda solo en unos días.", "",
               "Lo que vio:"] + [f"  - {r}" for r in resumen]
    return asunto, "\n".join(lineas)


def mandar_mail(asunto: str, cuerpo: str) -> bool:
    de, clave = F.entorno("MAIL_FROM"), F.entorno("MAIL_APP_PASSWORD")
    para = F.entorno("VIGIA_MAIL_A") or de
    if not (de and clave):
        print("Sin MAIL_FROM/MAIL_APP_PASSWORD: no se manda mail.")
        return False
    msg = MIMEText(cuerpo, "plain", "utf-8")
    msg["Subject"], msg["From"], msg["To"] = asunto, f"Vigía del diario <{de}>", para
    try:
        with smtplib.SMTP(F.entorno("SMTP_HOST") or "smtp.gmail.com", int(F.entorno("SMTP_PORT") or 587), timeout=60) as s:
            s.starttls(context=ssl.create_default_context())
            s.login(de, clave)
            s.sendmail(de, [x.strip() for x in para.split(",") if x.strip()], msg.as_string())
        print(f"Mail mandado: {asunto}")
        return True
    except Exception as e:  # noqa: BLE001
        print(f"No pude mandar el mail: {type(e).__name__}: {F._limpio(e)}")
        return False


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--mediodia", action="store_true")
    g.add_argument("--noche", action="store_true")
    p.add_argument("--simular", action="store_true")
    p.add_argument("--probar-mail", action="store_true", help="manda el informe por mail aunque esté todo normal")
    p.add_argument("--dia", help="AAAA-MM-DD (por defecto: hoy a mediodía, ayer a la noche)")
    a = p.parse_args(argv)
    entorno.cargar()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

    modo = "mediodia" if a.mediodia else "noche"
    ahora = datetime.now(F.TZ_AR)
    if a.dia:
        dia = date.fromisoformat(a.dia)
    else:
        # La pasada de la noche corre pasada la medianoche y mira el día que terminó.
        dia = ahora.date() if modo == "mediodia" else ahora.date() - timedelta(days=1)

    memoria = _leer_memoria()
    hallazgos, resumen = [], []
    revisar_publicaciones(dia, modo, ahora, memoria, hallazgos, resumen)
    if modo == "noche":
        revisar_corridas(dia, hallazgos, resumen)
        revisar_vencimientos(ahora, memoria, hallazgos, resumen)

    print(f"Vigía {modo} del {dia:%d/%m/%Y}")
    for r in resumen:
        print("  -", r)
    for h in hallazgos:
        print(h.linea())
    if not hallazgos:
        print("Todo normal: no se manda mail.")

    resultado = 0
    if a.probar_mail and not hallazgos and not a.simular:
        mandar_mail(f"Vigía de las redes: mail de prueba, todo normal ({dia:%d/%m})",
                    "Este es un mail de prueba del vigía: si lo recibís, los avisos van a llegar acá.\n\n"
                    "Lo que vio:\n" + "\n".join(f"  - {r}" for r in resumen))
    if hallazgos:
        asunto, cuerpo = armar_mail(hallazgos, resumen, modo, dia)
        resumen_md = os.environ.get("GITHUB_STEP_SUMMARY")
        if resumen_md:
            with open(resumen_md, "a", encoding="utf-8") as f:
                f.write(f"## {asunto}\n\n```\n{cuerpo}\n```\n")
        if a.simular:
            print("\n--- MAIL (simulado, no se manda) ---\n" + asunto + "\n\n" + cuerpo)
        elif not mandar_mail(asunto, cuerpo) and any(h.nivel == "FALLA" for h in hallazgos):
            resultado = 1          # sin mail, que por lo menos GitHub avise que la corrida falló
    if not a.simular:
        memoria["ultima"] = {"modo": modo, "dia": dia.isoformat(), "hallazgos": [h.linea() for h in hallazgos]}
        _guardar_memoria(memoria)
    return resultado


if __name__ == "__main__":
    sys.exit(main())
