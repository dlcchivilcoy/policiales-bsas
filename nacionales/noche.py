# -*- coding: utf-8 -*-
"""LA CORRIDA ÚNICA DE REELS DE PRUEBA DE @diarioyradio (31/12/2026, pedido del editor).

«Revisá la falla de las 20 y proponé arreglo; luego me interesaría que hagas una corrida a las 20 para que se vayan
publicando a partir de las 21, cada media hora, todos los reels de prueba, es decir los 11.»

LA FALLA. Instagram rechazaba el primero de la noche con «Alcanzaste el número máximo de reels de prueba [9/2207078]»
(9 veces entre el 23 y el 30/12). El sistema daba por hecho un tope fijo de 11 por día y, al primer rechazo, cortaba la
corrida entera. Medido con 154 intentos de las dos cuentas: no hay tope fijo que lo explique (el 28/12 aceptó 9 y el
30/12 cortó en 4; hasta mediados de diciembre pasaron 13 en 24 horas) y Meta no lo documenta. Pero no es «por hoy»: en
@diarioyradioagro, después de un rechazo, el siguiente intento unas horas más tarde muchas veces entró. Además se
buscaba dos veces por día en 18 horas de notas y casi siempre se terminaban los videos antes que los turnos.

EL ARREGLO.
- UNA búsqueda a las 20 con las notas de las últimas 24 horas. Los reels se arman de entrada, del que más promete al
  que menos, y quedan en FILA (el video en el Release de GitHub, que dura 24 h).
- Turnos fijos: 21:00, 21:30 … 02:00 (11). Si faltan videos, antes de cada turno se vuelve a buscar.
- Un rechazo por tope NO corta la noche ni gasta el reel: se prueba de nuevo a los 10 minutos y, si no, en el turno que
  sigue, con el MISMO reel. Así, si Instagram acepta 6, son los 6 mejores. Cada rechazo queda anotado (`rechazos`).
- Facebook recibe el suyo en los turnos de 21:00 a 23:30 (a las 00 empiezan los policiales de la zona), lo acepte o no
  Instagram. Los Shorts se programan al armar cada reel, como antes.

GitHub corta un trabajo a las 6 horas y de 20:00 a 02:00 hay más: el workflow la corre en dos PARTES, una detrás de la
otra. La primera busca, arma y publica hasta la medianoche; la segunda retoma la fila de la memoria.

`python -m nacionales.prueba --grupo policiales --parte 1|2 [--publicar]`. NAC_PRUEBA_NOCHE_UNICA=0 vuelve a las dos
corridas de antes (16 y 20 h). NOCHE_PRUEBA_HORA (21:00), NOCHE_PRUEBA_PASO (30), NAC_PRUEBA_TOTAL (11).
"""
from __future__ import annotations

import hashlib
import os
from datetime import datetime, timedelta

from nacionales import pasada as PA
from nacionales import prueba as PR
from reels import publicador as PUB

HORA_DEFAULT = "21:00"
PASO_DEFAULT = 30
HORAS_NOTAS = 24              # se busca una vez por día: hay que mirar el día entero
INTENTOS = 80                 # notas que se abren en la búsqueda grande (la IA, solo con video)
INTENTOS_REPASO = 15          # …y en cada búsqueda de repaso
REPASO_ANTES_MIN = 8          # cuánto antes del turno se vuelve a buscar
REINTENTO_MIN = 10            # después de un rechazo por tope
MARGEN_ARMAR_MIN = 4
TOLERANCIA_MIN = 15           # un turno que empezó hace menos que esto todavía se usa
MINUTOS_PARTE = 250           # lo que publica la primera parte (de 20:00 a 00:10)
FB_FIN = "23:45"              # a las 00:00 arrancan en Facebook los policiales de la zona
HECHOS = ("ok", "sin_confirmar")
# Se subió el 31/12/2026 con la corrida vieja de las 19:45 ya en marcha: un respaldo de GitHub atrasado (llegan hasta 4 h
# tarde) habría sumado otra tanda esa misma noche.
PRIMERA_NOCHE = "2027-01-01"


def activa() -> bool:
    return (os.environ.get("NAC_PRUEBA_NOCHE_UNICA") or "1").strip() != "0"


def cuantos() -> int:
    return PR._entero("NAC_PRUEBA_TOTAL", PR.TOTAL_DIA_DEFAULT)


def noche_de(ahora: datetime):
    """El día de la noche en curso: la 01:30 del viernes es todavía la noche del jueves."""
    return (ahora - timedelta(hours=12)).date()


def turnos(dia) -> list[datetime]:
    try:
        t0 = PR._a_las(dia, (os.environ.get("NOCHE_PRUEBA_HORA") or "").strip() or HORA_DEFAULT)
    except ValueError:
        t0 = PR._a_las(dia, HORA_DEFAULT)
    paso = max(PR.PASO_MIN_TARDE, PR._entero("NOCHE_PRUEBA_PASO", PASO_DEFAULT))
    return [t0 + timedelta(minutes=paso * k) for k in range(cuantos())]


def subir(pieza: dict, caption: str) -> dict:
    """El reel (con el crédito del medio en el video) y su portada al Release: queda listo para su turno."""
    marca = hashlib.sha1(pieza["url_original"].encode()).hexdigest()[:10]
    mp4, texto, credito = PR.para_instagram(pieza, caption)
    r = PA._resultado(PA.dejar_reel_prueba, mp4, texto, marca, (pieza.get("video") or {}).get("portada") or "")
    return dict(r, credito=credito)


def publicar_ig(pend: dict) -> dict:
    return PA._resultado(PA.publicar_reel_prueba_url, pend["video_url"], pend.get("caption") or "",
                         pend.get("portada_url") or "", pend.get("ubicacion") or "")


def _short(pieza: dict, mem: dict, dia: str, ahora: datetime) -> dict:
    """El Short del reel, programado con las horas de siempre; pasada la medianoche, sale en el momento."""
    if not PR.prueba_a_youtube():
        return {}
    if PA._shorts_hoy(mem, dia) >= PUB.tope_youtube():
        return {"estado": "cupo", "detalle": f"ya van {PUB.tope_youtube()} Shorts hoy"}
    ya = ahora.date().isoformat() != dia
    return PR.publicar_short(pieza, ahora, PR.shorts_de_prueba_hoy(mem, dia), ya=ya)


def _de_la_noche(mem: dict, dia: str, estados: tuple) -> list:
    """[(url, pieza)] de los reels de prueba de esa noche en esos estados, en el orden de la fila."""
    return sorted(((u, p) for u, p in mem["piezas"].items()
                   if p.get("prueba") and p.get("dia") == dia and (p.get("ig_prueba") or {}).get("estado") in estados),
                  key=lambda x: ((x[1]["ig_prueba"]).get("orden") or 0, x[1].get("cuando") or ""))


def corrida(parte: int, publicar: bool, notas=None, leer_pagina=None, redactar=None, ahora_fn=None, dormir=None,
            subir_fn=None, ig_fn=None, fb_fn=None, short_fn=None, guardia=None) -> dict:
    ahora_fn, dormir = ahora_fn or PA._ahora, dormir or PA._dormir
    subir_fn, ig_fn, fb_fn = subir_fn or subir, ig_fn or publicar_ig, fb_fn or PR.publicar_facebook
    ahora = ahora_fn()
    noche = noche_de(ahora)
    dia = noche.isoformat()
    plan = turnos(noche)
    informe = {"modo": f"prueba_noche {parte}/2", "cuando": ahora.isoformat(timespec="seconds"), "publicar": publicar,
               "piezas": [], "descartadas": [], "fallas": [], "avisos": []}
    mem = PA.cargar()
    # Un turno que ya tuvo su reel no se repite (la segunda parte arranca minutos después del último de la primera).
    usados = {p["ig_prueba"].get("para") for _, p in _de_la_noche(mem, dia, HECHOS)}
    quedan = [t for t in plan if t + timedelta(minutes=TOLERANCIA_MIN) >= ahora and t.strftime("%H:%M") not in usados]
    mios = [t for t in quedan if parte != 1 or t <= ahora + timedelta(minutes=MINUTOS_PARTE)]
    informe["turnos"] = [t.strftime("%H:%M") for t in mios]
    if plan[0] - ahora > timedelta(minutes=PR.anticipo_min()):
        informe["estado"] = "temprano"
        informe["avisos"].append(f"faltan más de {PR.anticipo_min()} minutos para las {plan[0]:%H:%M}: no se hace nada")
        return informe
    if dia < PRIMERA_NOCHE:
        informe["estado"] = "todavia_no"
        informe["avisos"].append(f"la corrida única arranca la noche del {PRIMERA_NOCHE}: no se hace nada")
        return informe
    if not mios:
        informe["estado"] = "fuera_de_hora"
        return informe
    # Una sola por noche y parte: la de cron-job.org o la de respaldo de GitHub, la primera que llega.
    if guardia is None and publicar and os.environ.get("GITHUB_ACTIONS") == "true":
        from reels import turnos as TURNOS
        guardia = TURNOS.Fila(f"prueba-noche{parte}-{noche:%Y%m%d}")
    if guardia is not None and not guardia.tomar(0, "nacionales", f"prueba_noche{parte}"):
        informe["estado"] = "ya_corrio"
        return informe

    paginas, en_mano, contadas = {}, {}, []
    carpeta = PA.SALIDA / f"prueba_noche_{ahora:%Y-%m-%d_%H%M}"
    estado = {"cola": [], "cuenta": [0], "tope": INTENTOS}

    def leer(url):
        if url not in paginas:
            paginas[url] = dict((leer_pagina or PR.CAT.leer_pagina)(url) or {})
        return paginas[url]

    def pendientes():
        return _de_la_noche(mem, dia, ("pendiente",))

    def faltan(turno=None):
        """Cuántos reels hay que armar todavía para llenar los turnos que quedan (de las dos partes)."""
        libres = sum(1 for t in quedan if turno is None or t >= turno)
        del_total = cuantos() - len(_de_la_noche(mem, dia, HECHOS)) - len(pendientes())
        return max(0, min(libres - len(pendientes()), del_total))

    def buscar(intentos):
        cands, avisos = PR.candidatas_policiales(ahora_fn(), notas, horas=HORAS_NOTAS)
        informe["avisos"] += [a for a in avisos if a not in informe["avisos"]]
        informe["candidatas"] = max(informe.get("candidatas") or 0, len(cands))
        estado.update(cola=PA.elegir(cands, mem, len(cands), ahora_fn(), extra=contadas), cuenta=[0], tope=intentos)
        print(f"  búsqueda de las {ahora_fn():%H:%M}: {len(cands)} candidatas, {len(estado['cola'])} nuevas", flush=True)

    def armar_uno() -> bool:
        """Arma el siguiente de la cola y lo deja en la fila. False = no hay más notas con video."""
        pieza, c = PR._siguiente(estado["cola"], contadas, leer, carpeta, redactar, mem, publicar, ahora_fn(), informe,
                                 estado["cuenta"], estado["tope"])
        if pieza is None:
            return False
        contadas.append({"titulo": pieza["guion"]["titular"], "tema": c.get("tema") or []})
        caption = PR.caption_prueba(pieza)
        orden = 1 + max([(p.get("ig_prueba") or {}).get("orden") or 0 for p in mem["piezas"].values()
                         if p.get("prueba") and p.get("dia") == dia] or [0])
        if publicar:
            r = subir_fn(pieza, caption)
            pend = dict(r, estado="pendiente" if r.get("estado") == "ok" else "fallo", orden=orden,
                        formato="reel de prueba")
            if r.get("estado") != "ok":
                informe["fallas"].append(f"no se pudo subir «{pieza['guion']['titular'][:50]}»: {r.get('error')}")
        else:
            pend = {"estado": "simulado", "orden": orden, "texto": caption, "formato": "reel de prueba",
                    "para": plan[min(orden, len(plan)) - 1].strftime("%H:%M")}
        registro = PA._registro(pieza, {"ig_prueba": pend}, dia, "")
        registro["prueba"] = "policiales"
        if publicar and pend["estado"] == "pendiente":
            yt = (short_fn or _short)(pieza, mem, dia, ahora_fn())
            if yt:
                registro["youtube"] = yt
            en_mano[c["url"]] = (pieza, caption)
        mem["piezas"][c["url"]] = registro
        if publicar:
            PA.guardar(mem)
        yt = registro.get("youtube") or {}
        print(f"  [fila {orden}] {ahora_fn():%H:%M} {registro['titular'][:70]}: {pend['estado']}"
              + (f" · YouTube: {yt.get('estado')} (sale {yt.get('sale', '')})" if yt else ""), flush=True)
        return True

    def esperar(hasta):
        s = (hasta - ahora_fn()).total_seconds()
        if s > 0:
            dormir(s)

    def a_facebook(turno):
        """El que sigue de los que están en la mano, aunque Instagram lo haya rechazado."""
        if not PR.prueba_a_facebook("policiales") or turno > PR._a_las(noche, FB_FIN):
            return
        for url, (pieza, caption) in list(en_mano.items()):
            if not mem["piezas"][url].get("facebook"):
                fb = fb_fn(pieza, caption)
                mem["piezas"][url]["facebook"] = fb
                PA.guardar(mem)
                print(f"    Facebook: {fb.get('estado')} {fb.get('id') or fb.get('error') or fb.get('detalle') or ''} "
                      f"«{mem['piezas'][url]['titular'][:50]}»", flush=True)
                return

    def a_instagram(turno) -> str:
        """«ok», «tope» (rechazado: el reel sigue en la fila) o «nada». Si uno falla por otra cosa, va el siguiente."""
        for url, p in pendientes()[:3]:
            lugar = PA._lugar_ig()
            if lugar and lugar[0] <= 0:
                print(f"  {turno:%H:%M} la cuenta ya usó {lugar[1]} de sus {lugar[2]} posteos de 24 h", flush=True)
                return "tope"
            res = ig_fn(p["ig_prueba"])
            cuando = ahora_fn().isoformat(timespec="seconds")
            tope = res.get("estado") == "fallo" and PUB._es_tope_de_prueba(res.get("error"))
            if tope:
                p["ig_prueba"] = dict(p["ig_prueba"], ultimo_error=res.get("error"),
                                      rechazos=(p["ig_prueba"].get("rechazos") or []) + [cuando])
            else:
                p["ig_prueba"] = dict(p["ig_prueba"], **dict(res, cuando=cuando, para=turno.strftime("%H:%M")))
                p["turno"] = turno.strftime("%H:%M")
            PA.guardar(mem)
            print(f"  {turno:%H:%M} {p['titular'][:70]}: "
                  f"{'rechazado por tope, sigue en la fila' if tope else res.get('estado')} "
                  f"{res.get('id') or (res.get('error') or '')[:120]}", flush=True)
            if tope:
                return "tope"
            informe["piezas"].append(p)
            if res.get("estado") in HECHOS:
                return "ok"
            informe["fallas"].append(f"«{p['titular'][:50]}»: {res.get('error')}")
        return "nada"

    print(f"Reels de prueba de la noche, parte {parte}: turnos {', '.join(informe['turnos'])}; "
          f"{len(pendientes())} en la fila, faltan armar {faltan()}", flush=True)
    if parte == 1 or not pendientes():
        buscar(INTENTOS)
        if not publicar:
            while faltan() and len(informe["piezas"]) < faltan() and armar_uno():
                informe["piezas"] = [p for _, p in _de_la_noche(mem, dia, ("simulado",))]
            informe["estado"] = "ok" if informe["piezas"] else "sin_piezas"
            return informe
    for turno in mios:
        margen = timedelta(minutes=MARGEN_ARMAR_MIN)     # con uno listo, no se empieza otro pegado al turno
        while faltan(turno) and (ahora_fn() < turno - margen or not pendientes()) and ahora_fn() < turno and armar_uno():
            pass
        if faltan(turno):                             # no alcanzaron los videos: repaso con lo que se publicó recién
            esperar(turno - timedelta(minutes=REPASO_ANTES_MIN))
            buscar(INTENTOS_REPASO)
            while faltan(turno) and (ahora_fn() < turno or not pendientes()) and armar_uno():
                pass
        esperar(turno)
        r = a_instagram(turno)
        a_facebook(turno)
        if r == "tope":
            esperar(ahora_fn() + timedelta(minutes=REINTENTO_MIN))
            a_instagram(turno)
    # Terminó la noche: lo que Instagram no dejó salir se anota (ya salió como Short y, los primeros, en Facebook).
    if mios[-1] == plan[-1]:
        for _, p in pendientes():
            p["ig_prueba"] = dict(p["ig_prueba"], estado="fallo", cuando=ahora_fn().isoformat(timespec="seconds"),
                                  error=p["ig_prueba"].get("ultimo_error") or "se terminaron los turnos de la noche")
            informe["piezas"].append(p)
        PA.guardar(mem)
    hechos = len(_de_la_noche(mem, dia, HECHOS))
    rechazos = sum(len(p["ig_prueba"].get("rechazos") or []) for p in mem["piezas"].values()
                   if p.get("dia") == dia and p.get("ig_prueba"))
    informe["avisos"].append(f"en la noche van {hechos} reels de prueba en Instagram, {rechazos} rechazos por tope y "
                             f"{len(pendientes())} en la fila")
    informe["estado"] = "ok" if hechos else "sin_piezas"
    return informe
