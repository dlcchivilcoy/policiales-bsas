# -*- coding: utf-8 -*-
"""AGRO / AgTech (@diarioyradioagro) — una corrida de la agenda: con --publicar, publica todo lo de la
corrida (reel, una hora después el carrusel, y las historias si tocan), esperando cada horario.

    venv\\Scripts\\python.exe -m agro.pasada --publicar               # PUBLICA la corrida (estado/agro.json)
    venv\\Scripts\\python.exe -m agro.pasada --tipo reel              # simula un reel
    venv\\Scripts\\python.exe -m agro.pasada --tipo carrusel          # simula un carrusel
    venv\\Scripts\\python.exe -m agro.pasada --tipo historias --bloque cierre   # simula una tanda de historias
    venv\\Scripts\\python.exe -m agro.pasada --olvidar                # borra la memoria de la simulación

La agenda (agro/agenda.py, pedido del editor del 19/10/2026): 6 corridas por día (7, 10, 13, 16, 18 y 21 h),
cada una con 1 reel y 1 carrusel intercalados y 1 h entre posteo y posteo, + 3 tandas de historias.

REEL y CARRUSEL (documento «Proyecto Agro», 13/10/2026, y «ideas agro», 17/10/2026):
  CAPTURA (RSS) → DUPLICADOS (URL/título/huella + parecido + IA) → SCORE IA (título y bajada) →
  SELECCIÓN (≥ AGRO_SCORE_MIN, AGRO_MAX_DIA por día, urgentes primero, temas fundamentales, mezcla) →
  TEXTO COMPLETO solo de la elegida → REDACCIÓN (título, bajada, Instagram, web, guion) → IMAGEN (foto
  oficial con crédito, foto de medio RECREADA con IA, o IA) → REEL 4:5 o CARRUSEL «deslizá e informate».
  Los sábados, el primer carrusel es «Los números de la semana» (solo datos).
HISTORIAS: datos de granos, dólar, Chicago y clima (agro/mercado.py), sin IA (agro/historias.py).

Sin --publicar NO publica. Una pieza retenida para revisión NO se publica: su lugar lo toma la siguiente.
Memorias separadas: la real en estado/agro.json (la commitea la nube), la de la simulación en
salida_agro/memoria_sim.json (fuera de git).
"""
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import entorno  # noqa: E402
from agro import agenda as AG  # noqa: E402
from agro import banco_video as BV  # noqa: E402
from agro import captura as CA  # noqa: E402
from agro import dedup as DD  # noqa: E402
from agro import diseno as DIS  # noqa: E402
from agro import fuentes as FU  # noqa: E402
from agro import guion as GU  # noqa: E402
from agro import imagen as IMG  # noqa: E402
from agro import informe as INF  # noqa: E402
from agro import portada as POR  # noqa: E402
from agro import repetidos as RP  # noqa: E402
from agro import reel_clima as RC  # noqa: E402
from agro import scoring as SC  # noqa: E402
from agro import seleccion as SE  # noqa: E402
from reels import web as WEB  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "salida_agro"
MEMORIA = SALIDA / "memoria_sim.json"
MEMORIA_REAL = RAIZ / "estado" / "agro.json"
TZ_AR = timezone(timedelta(hours=-3))
DIAS_MEMORIA = 7
DIAS_INDICE = 10                  # lo visto se recuerda 10 días (más que la ventana más larga, la de la Bolsa: 7)
DIAS_REPETIDA = 3                 # contra lo elegido estos días se busca la misma noticia
PENDIENTE_HORAS = 36              # una buena que no entró espera a las corridas siguientes este tiempo
MAX_PENDIENTES = 120              # 20/10/2026: con 5 sitios por corrida hace falta más reserva (eran 40)
MAX_REEMPLAZOS = 4                # piezas frenadas (copia, IA) que se reponen con la siguiente, por turno

# Tableros automáticos («Precio del maíz en Rosario hoy 13 octubre 2026», «Dólar blue hoy…», «Clima
# en San Luis hoy…», «Riesgo país hoy 9 de octubre»): no son noticias, se descartan antes de gastar IA.
TABLERO = re.compile(r"\b(hoy|cotiza\w*|precio\w*)\b.*\b\d{1,2}\s+(de\s+)?(enero|febrero|marzo|abril|mayo|junio|"
                     r"julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre)\b", re.I)


def cargar(ruta: Path = None) -> dict:
    try:
        return json.loads((ruta or MEMORIA).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def guardar(mem: dict, ahora: datetime, ruta: Path = None):
    ruta = ruta or MEMORIA
    mem["actualizado"] = datetime.now(TZ_AR).isoformat(timespec="seconds")   # tools/guardar_estado.combinar_agro
    limite = (ahora - timedelta(days=DIAS_MEMORIA)).isoformat()
    mem["elegidas"] = [p for p in mem.get("elegidas", []) if p.get("cuando", "") >= limite]
    mem["historias"] = {k: v for k, v in (mem.get("historias") or {}).items() if k >= limite}
    DD.olvidar_viejas(mem, (ahora - timedelta(days=DIAS_INDICE)).strftime("%Y-%m-%d"))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(mem, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def es_tablero(n: dict) -> bool:
    return bool(TABLERO.search(n["titulo"]))


def turno(ahora: datetime):
    """(horario, tipo, en_horario) de la agenda (agro/agenda.py)."""
    return AG.turno(ahora)


def corrida(ahora: datetime):
    """(inicio, en_horario, [(horario, tipo), …]) de la corrida de `ahora` (agro/agenda.py)."""
    return AG.corrida(ahora)


def _ahora() -> datetime:
    return datetime.now(TZ_AR)


_dormir = time.sleep


def _esperar(hasta: datetime, log=print):
    """Duerme hasta `hasta` (la corrida espera el horario de su segundo posteo)."""
    falta = (hasta - _ahora()).total_seconds()
    if falta > 0:
        log(f"Esperando hasta las {hasta:%H:%M} ({falta / 60:.0f} min)…")
        _dormir(falta)


def _guardar_en_la_nube(log=print):
    """En la nube, entre un posteo y el siguiente, la memoria se sube al repo: si la máquina se cae
    mientras espera, el respaldo de 20 min después ya sabe lo que salió y no lo repite."""
    import os
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    for k, v in (("GIT_AUTHOR_NAME", "github-actions[bot]"), ("GIT_COMMITTER_NAME", "github-actions[bot]"),
                 ("GIT_AUTHOR_EMAIL", "41898282+github-actions[bot]@users.noreply.github.com"),
                 ("GIT_COMMITTER_EMAIL", "41898282+github-actions[bot]@users.noreply.github.com")):
        os.environ.setdefault(k, v)
    try:
        from tools import guardar_estado as GE
        msg = f"Agro de {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC [skip ci]"
        log(f"   memoria: {GE.guardar(msg, solo=['agro.json'])}")
    except Exception as e:                             # noqa: BLE001 — el paso final de la corrida la guarda igual
        log(f"   memoria: no se pudo subir ahora ({type(e).__name__}: {str(e)[:120]})")


def tema_siguiente(mem: dict) -> str:
    """El bloque del próximo posteo 4:5 (blanco o grafito): el otro del último que salió."""
    return DIS.tema_siguiente(mem.get("tema_ultimo", ""))


def un_sitio_por_corrida() -> bool:
    """20/10/2026 (pedido del editor): «cada reel tiene que provenir de una web distinta» dentro de la
    corrida. AGRO_UN_SITIO_POR_CORRIDA=0 lo apaga."""
    return (os.environ.get("AGRO_UN_SITIO_POR_CORRIDA") or "1").strip() != "0"


def aprendido(candidatos: list, ahora, log=print) -> None:
    """21/12/2026: suma a cada candidata lo aprendido de las vistas (score["aprendido"]) y deja en la selección lo
    aprendido del formato. Sin modelo, apagado (AGRO_FEED_APRENDIDO=0) o con un error, todo en 0: nunca frena."""
    SE.APRENDIDO_FORMATO = {}
    try:
        from aprendiz import agro as AA
        dia = ahora.strftime("%Y-%m-%d")
        SE.APRENDIDO_FORMATO = AA.bono_formato(dia)
        for c in candidatos:
            r = c.get("rep") or {}
            puntos, razones = AA.bonus_feed({"titulo": r.get("titulo"), "resumen": r.get("descripcion"),
                                             "fuente": r.get("fuente"), "url": r.get("url")}, dia)
            c["score"] = dict(c["score"], aprendido=puntos)
            if razones and abs(puntos) >= 5:
                log(f"   {razones[0]} · {(r.get('titulo') or '')[:60]}")
        if SE.APRENDIDO_FORMATO:
            log("   aprendido del formato: " + ", ".join(f"{k} {v:+.0f}" for k, v in SE.APRENDIDO_FORMATO.items()))
    except Exception as e:  # noqa: BLE001
        SE.APRENDIDO_FORMATO = {}
        for c in candidatos:
            c["score"] = dict(c["score"], aprendido=0)
        log(f"   lo aprendido no se pudo sumar ({type(e).__name__}): sigue sin eso")


def sitios_de_la_corrida(mem: dict, horario: datetime) -> set:
    """Las fuentes que ya salieron (o están saliendo) en la corrida de `horario`, antes de él."""
    inicio = AG.inicio_corrida(horario)
    if inicio is None:
        return set()
    usadas = set()
    for p in mem.get("elegidas", []):
        if not p.get("publicado") or p.get("revision") or not p.get("apta", True):
            continue
        try:
            t = datetime.fromisoformat(p.get("turno") or p.get("cuando") or "")
        except ValueError:
            continue
        try:
            if inicio <= t < horario:
                usadas.add(p.get("fuente"))
        except TypeError:                              # una fecha sin zona horaria: no se compara
            continue
    return usadas


def con_youtube(horario: datetime) -> bool:
    """El Short de YouTube, solo del PRIMER reel de cada corrida: el cupo diario de la API lo comparten
    policiales y nacionales (6 por día, como antes; con 30 los dejaría sin Shorts)."""
    inicio = AG.inicio_corrida(horario)
    return inicio is None or horario <= inicio


def ya_publicado(mem: dict, horario: datetime, tipo: str):
    """Lo que ya salió (o está saliendo) en ese horario, o None."""
    iso = horario.isoformat()
    if tipo in AG.FUERA_DEL_FEED:
        h = (mem.get("historias") or {}).get(iso)
        return h if h and h.get("publicado") else None
    if tipo == "reel_datos":
        h = (mem.get("reel_datos") or {}).get(iso)
        return h if h and h.get("publicado") else None
    return next((p for p in mem.get("elegidas", []) if p.get("turno") == iso and p.get("publicado")), None)


def _informe_vacio(carpeta: Path, ahora: datetime, motivo: str, publicar: bool, horas: int = 48) -> Path:
    inf = {"cuando": f"{ahora:%d/%m/%Y %H:%M}", "conteos": {"No se publicó": motivo}, "fuentes": [],
           "piezas": [], "descartadas": [], "grupos_duplicados": [], "publicar": publicar,
           "config": {"score_min": SE.score_min(), "max_dia": SE.max_dia(), "horas": horas}}
    (carpeta / "informe.json").write_text(json.dumps(inf, ensure_ascii=False, indent=1), encoding="utf-8")
    return INF.escribir(inf, carpeta)


def correr(publicar: bool = False, tipo: str = "", bloque: str = "", momento: datetime = None, log=print,
           publicador=None, fuera_de_cupo: bool = False, max_piezas: int = 0, con_reel: bool = True,
           horas: int = 48) -> Path:
    """La corrida del horario: con --publicar, todo lo de la corrida (correr_corrida); si no, una pieza
    de lo que toca a esta hora o de lo que pida `tipo` (simulación, o fuera de cupo)."""
    entorno.cargar()
    ahora = momento or _ahora()
    if publicar and not fuera_de_cupo:
        return correr_corrida(log=log, publicador=publicador, ahora=ahora, max_piezas=max_piezas,
                              con_reel=con_reel, horas=horas)
    carpeta = SALIDA / ahora.strftime("%Y-%m-%d_%H%M")
    carpeta.mkdir(parents=True, exist_ok=True)
    horario, tipo_ag, en_horario = turno(ahora)
    tipo = tipo or tipo_ag
    if not en_horario:
        horario = ahora.replace(second=0, microsecond=0)
    return _un_turno(publicar, tipo, horario, ahora, carpeta, bloque=bloque, log=log, publicador=publicador,
                     fuera_de_cupo=fuera_de_cupo, max_piezas=max_piezas, con_reel=con_reel, horas=horas)


ESPERA_MAX_MIN = 120      # el paso «Pasada agro» se corta a los 150 min: 30 para publicar el último


def espera_max_min() -> int:
    try:
        return int((os.environ.get("AGRO_ESPERA_MAX_MIN") or "").strip() or ESPERA_MAX_MIN)
    except ValueError:
        return ESPERA_MAX_MIN


def correr_corrida(log=print, publicador=None, ahora: datetime = None, max_piezas: int = 0,
                   con_reel: bool = True, horas: int = 48) -> list:
    """Publica la corrida de `ahora`, horario por horario y esperando cada uno (19/10/2026: reel, una
    hora después el carrusel; las historias en su horario). Lo que ya salió no se repite: el respaldo
    de 20 min después o un doble disparo no publican dos veces. Fuera de horario no publica nada (a
    mano: --fuera-de-cupo). Devuelve las rutas de los informes."""
    ahora = ahora or _ahora()
    inicio, en_horario, turnos = corrida(ahora)
    if not en_horario:
        carpeta = SALIDA / ahora.strftime("%Y-%m-%d_%H%M")
        carpeta.mkdir(parents=True, exist_ok=True)
        log(f"No se publica: fuera de horario (la próxima corrida: {inicio:%d/%m %H:%M})")
        return [_informe_vacio(carpeta, ahora, f"fuera de horario: la próxima corrida es la de las "
                                               f"{inicio:%d/%m %H:%M}", True, horas)]
    if any(tipo == "prueba" for _, tipo in turnos):
        from agro import prueba as PR
        PR.fijar_hoy(inicio)                           # 14/12/2026: los horarios de prueba del día quedan fijos
    log(f"[agro] CORRIDA de las {inicio:%H:%M}: " + ", ".join(f"{t:%H:%M} {tipo}" for t, tipo in turnos))
    # 17/11/2026: la máquina corta el paso a los 150 min. La corrida de las 18 esperó el viral de las 20:45 y la
    # mataron a las 20:30 (falló sin avisar qué faltaba). Lo que no llega a tiempo se saltea y se avisa.
    limite = ahora + timedelta(minutes=espera_max_min())
    rutas, errores, ultimo_feed, quedan = [], [], None, len(turnos)
    for horario, tipo in turnos:
        quedan -= 1
        if horario > limite:
            log(f"{horario:%H:%M} {tipo}: SALTEADO, no llega antes del corte de la máquina ({limite:%H:%M})")
            errores.append(f"{horario:%H:%M} {tipo}: salteado (más de {espera_max_min()} min de espera)")
            continue
        ya = ya_publicado(cargar(MEMORIA_REAL), horario, tipo)
        if ya:
            que = ya.get("titular") or f"{len(ya.get('items') or [])} historias"
            log(f"{horario:%H:%M} {tipo}: ya publicó ({que})")
            if AG.cuenta_para_el_margen(tipo):
                ultimo_feed = horario
            continue
        objetivo = horario
        if AG.cuenta_para_el_margen(tipo) and ultimo_feed:
            # El intervalo entre posteo y posteo del feed (20 min), aunque el primero haya salido tarde.
            objetivo = max(objetivo, ultimo_feed + timedelta(minutes=AG.intervalo_min()))
        _esperar(objetivo, log)
        momento = _ahora()
        if AG.cuenta_para_el_margen(tipo):
            ultimo_feed = momento
        carpeta = SALIDA / f"{momento:%Y-%m-%d_%H%M}_{tipo}"
        carpeta.mkdir(parents=True, exist_ok=True)
        try:
            rutas.append(_un_turno(True, tipo, horario, momento, carpeta, log=log, publicador=publicador,
                                   max_piezas=max_piezas, con_reel=con_reel, horas=horas))
        except Exception as e:                         # noqa: BLE001 — una falla no se lleva el resto de la corrida
            log(f"{horario:%H:%M} {tipo}: FALLÓ ({type(e).__name__}: {str(e)[:200]})")
            errores.append(f"{horario:%H:%M} {tipo}: {type(e).__name__}: {str(e)[:200]}")
            continue
        if quedan:
            _guardar_en_la_nube(log)
    if errores:                                        # al final: que la corrida avise (issue)
        raise RuntimeError("; ".join(errores))
    if not rutas:
        carpeta = SALIDA / ahora.strftime("%Y-%m-%d_%H%M")
        carpeta.mkdir(parents=True, exist_ok=True)
        rutas.append(_informe_vacio(carpeta, ahora, f"la corrida de las {inicio:%H:%M} ya publicó todo", True, horas))
    return rutas


def _un_turno(publicar: bool, tipo: str, horario: datetime, ahora: datetime, carpeta: Path, bloque: str = "",
              log=print, publicador=None, fuera_de_cupo: bool = False, max_piezas: int = 0,
              con_reel: bool = True, horas: int = 48) -> Path:
    """Una cosa de la agenda: una tanda de historias, el carrusel de los números o una pieza."""
    if tipo == "historias":
        return pasada_historias(publicar=publicar, horario=horario, bloque=bloque or AG.bloque(horario), log=log,
                                publicador=publicador, carpeta=carpeta, ahora=ahora)
    if tipo == "reel_datos":
        from agro import reel_datos as RD
        return RD.pasada(publicar=publicar, horario=horario, log=_con_reloj(log), publicador=publicador,
                         carpeta=carpeta, ahora=ahora)
    if tipo == "viral":
        from agro import virales as VI
        # El publicador de las piezas no sirve acá: el viral va como reel de PRUEBA (VI.publicar_prueba).
        return VI.pasada(publicar=publicar, horario=horario, log=_con_reloj(log), carpeta=carpeta, ahora=ahora)
    if tipo == "prueba":
        from agro import prueba as PR
        return PR.pasada(publicar=publicar, horario=horario, log=_con_reloj(log), carpeta=carpeta, ahora=ahora)
    if tipo == "participa":
        from agro import participa as PT
        return PT.pasada(publicar=publicar, horario=horario, log=_con_reloj(log), publicador=publicador,
                         carpeta=carpeta, ahora=ahora)
    if tipo == "numeros" or (tipo == "carrusel" and AG.es_primer_carrusel_del_sabado(horario) and not max_piezas):
        return pasada_numeros(publicar=publicar, horario=horario, log=log, publicador=publicador,
                              carpeta=carpeta, ahora=ahora)
    return pasada(max_piezas, con_reel, horas, log=log, publicar=publicar, publicador=publicador,
                  fuera_de_cupo=fuera_de_cupo, formato=tipo or "reel", horario=horario, ahora=ahora, carpeta=carpeta)


def _con_reloj(log):
    t_ini = time.time()

    def _log(msg):                                     # con los segundos desde que arrancó
        log(f"[{time.time() - t_ini:5.0f} s] {msg}")
    return _log


def pasada(max_piezas: int = 0, con_reel: bool = True, horas: int = 48, log=print, publicar: bool = False,
           publicador=None, fuera_de_cupo: bool = False, formato: str = "reel", horario: datetime = None,
           ahora: datetime = None, carpeta: Path = None) -> Path:
    """Un reel o un carrusel de una noticia (por defecto 1, AGRO_POR_PASADA)."""
    entorno.cargar()
    log = _con_reloj(log)
    ahora = ahora or datetime.now(TZ_AR)
    horario = horario or ahora.replace(second=0, microsecond=0)
    carpeta = carpeta or SALIDA / ahora.strftime("%Y-%m-%d_%H%M")
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta_mem = MEMORIA_REAL if publicar else MEMORIA
    mem = cargar(ruta_mem)
    mem.setdefault("scores", {})
    carrusel = formato == "carrusel"
    if publicar:
        con_reel = True                                # sin reel no hay qué publicar
        if publicador is None:
            from agro import publicar as PUB
            publicador = PUB.publicar
    conteos, descartadas = {}, []

    def descartar(n, motivo, s=None):
        descartadas.append({"fuente": n["fuente"], "titulo": n["titulo"], "url": n["url"], "motivo": motivo,
                            "score": (s or {}).get("ai_score", ""), "subtema": (s or {}).get("subtema", ""),
                            "explicacion": (s or {}).get("explicacion", ""), "dobles": (s or {}).get("dobles")})

    log(f"[agro] {formato.upper()} {'REAL' if publicar else 'SIMULADO'} {ahora:%d/%m %H:%M} → {carpeta}")
    log("1) Captura")
    notas, inf_fuentes = CA.capturar(FU.activas(), ahora, horas_max=horas, log=log)
    conteos["Capturadas"] = len(notas)

    log("2) Duplicados exactos y tableros automáticos")
    nuevas = []
    for n in notas:
        motivo = DD.ya_vista(n, mem)
        if motivo:
            continue                                   # ya pasó por el circuito: ni se informa
        if n.get("url") and n["url"] in (mem.get("virales") or {}):
            continue                                   # 17/11/2026: ya salió como reel de prueba
        if es_tablero(n):
            descartar(n, "tablero automático (cotización, clima o dólar del día): no es una noticia")
            DD.anotar(n, mem)
            continue
        nuevas.append(n)
        DD.anotar(n, mem)
    conteos["Nuevas"] = len(nuevas)

    log(f"3) Agrupando {len(nuevas)} nuevas (palabras + IA)")
    limite = (ahora - timedelta(days=DIAS_REPETIDA)).isoformat()
    if RP.activo():                                    # 16/12/2026: también contra los virales y los de prueba
        previas = RP.de_noticias(mem, ahora, DIAS_REPETIDA) + RP.de_virales(mem, ahora, DIAS_REPETIDA)
    else:
        previas = [{"id": p["id"], "titulo": p["titulo_original"], "descripcion": p.get("descripcion", ""),
                    "fuente": p.get("fuente", ""), "url": p.get("url", "")}
                   for p in mem.get("elegidas", []) if p.get("cuando", "") >= limite and p.get("formato") != "clima"]
    # Las pendientes (buenas que no entraron en una corrida anterior) también cuentan: si una nueva
    # cuenta lo mismo, ya está representada y espera su turno.
    lim_pend = (ahora - timedelta(hours=PENDIENTE_HORAS)).isoformat()
    ya_elegidas = {p["id"] for p in mem.get("elegidas", [])}
    # Sin «historia_concreta» es una pendiente puntuada con los pesos de antes del 06/11/2026: no compite.
    pendientes = [p for p in mem.get("pendientes", []) if p.get("cuando", "") >= lim_pend and p["id"] not in ya_elegidas
                  and "historia_concreta" in (p.get("score") or {})]
    if pendientes and previas:
        # Una pendiente pudo quedar afuera de su grupo cuando se capturó: se la vuelve a comparar con lo
        # elegido estos días (17/10/2026: casi sale dos veces la noticia de los chips del Senasa).
        rp = DD.agrupar([p["rep"] for p in pendientes], previas)
        for p in [p for p in pendientes if p["rep"]["id"] in rp["repetidas"]]:
            descartar(p["rep"], f"pendiente que repite una ya elegida: «{rp['repetidas'][p['rep']['id']]['titulo'][:80]}»",
                      p["score"])
            pendientes.remove(p)
    previas += [{"id": p["id"], "titulo": p["rep"]["titulo"], "descripcion": p["rep"].get("descripcion", ""),
                 "fuente": p["rep"].get("fuente", ""), "url": p["rep"].get("url", "")} for p in pendientes]
    ag = DD.agrupar(nuevas, previas) if nuevas else {"grupos": [], "repetidas": {}, "como": {}, "ia": None}
    if ag["ia"] is not True and ag["ia"] is not None:
        log(f"   la IA no agrupó ({ag['ia']}): quedan solo los grupos por palabras")
    for n in nuevas:
        if n["id"] in ag["repetidas"]:
            descartar(n, f"misma noticia que una ya elegida o pendiente: «{ag['repetidas'][n['id']]['titulo'][:80]}»")
    grupos = ag["grupos"]
    conteos["Noticias distintas"] = len(grupos)
    conteos["Agrupadas como duplicado"] = sum(len(g) - 1 for g in grupos) + len(ag["repetidas"])

    log(f"4) Puntaje de {len(grupos)} noticias (IA, título y bajada)")
    reps = [DD.representante(g) for g in grupos]
    puntajes = SC.puntuar(reps, mem["scores"], log=log) if reps else {}
    candidatos = []
    for g, r in zip(grupos, reps):
        s = puntajes.get(r["id"])
        if not s:
            descartar(r, "la IA no le puso puntaje (se reintenta la próxima corrida)")
            for n in g:                                # que vuelva a entrar la próxima vez
                mem.setdefault("indice", {"url": {}, "titulo": {}, "hash": {}})["url"].pop(n["canonical_url"], None)
                mem["indice"]["titulo"].pop(n["titulo_norm"], None)
                mem["indice"]["hash"].pop(n["hash"], None)
            continue
        texto_r = f"{r['titulo']}. {r.get('descripcion') or ''}"
        if FU.policial_fuera_del_campo(texto_r):       # 24/11/2026: un robo de motos o un choque en la ciudad
            descartar(r, "policial que no pasó en el campo (agro solo publica los del campo)", s)
            continue
        candidatos.append({"id": r["id"], "rep": r, "grupo": g,
                           "score": dict(s, de_zona=FU.nombra_la_zona(texto_r),
                                         policial_rural=FU.es_policial_rural(texto_r),
                                         suceso=bool(FU.POLICIAL.search(texto_r)),
                                         empresa_agro=FU.es_empresa_agro(texto_r)),
                           "cuando": ahora.isoformat(timespec="minutes")})
    conteos["Puntuadas"] = len(candidatos)
    candidatos += [dict(p, pendiente=True) for p in pendientes
                   if not FU.policial_fuera_del_campo(f"{p['rep'].get('titulo', '')}. {p['rep'].get('descripcion') or ''}")]
    aprendido(candidatos, ahora, log)                   # 21/12/2026: lo que aprendió el aprendiz de agro
    SE.FRANJA = SE.franja_de(horario)                   # 24/11/2026: mañana informativa, tarde análisis, noche sucesos
    log(f"   franja: {SE.FRANJA}")
    conteos["Pendientes de corridas anteriores"] = len(pendientes)
    conteos[f"Con ≥ {SE.score_min()}"] = sum(1 for c in candidatos if c["score"]["ai_score"] >= SE.score_min())

    log(f"5) Selección editorial ({formato})")
    # Un sitio distinto por reel dentro de la corrida (20/10/2026): las de un sitio que ya salió en
    # esta corrida esperan a la siguiente (siguen pendientes, no se descartan).
    usadas = sitios_de_la_corrida(mem, horario) if un_sitio_por_corrida() else set()
    elegibles = [c for c in candidatos if c["rep"].get("fuente") not in usadas]
    # 20/11/2026: el formato del turno lo decide el tema de la mejor nota (agro/seleccion.py, formato_turno). Para
    # saber quién trae video se miran las candidatas también en los turnos de carrusel.
    if SE.formato_tema() and AG.grilla() and con_reel and not max_piezas:
        sin_video = mem.setdefault("sin_video", {})
        marcar_videos(elegibles, carpeta, log, vistas=sin_video)
        hoy_f = ahora.strftime("%Y-%m-%d")
        ultimos = [p.get("formato") for p in mem.get("elegidas", []) if (p.get("cuando") or "").startswith(hoy_f)
                   and p.get("publicado") and p.get("formato") in ("reel", "carrusel") and not p.get("fuera_de_cupo")]
        nuevo, motivo = SE.formato_turno(elegibles, formato, ultimos)
        log(f"   formato del turno: {nuevo} ({motivo}; la agenda decía {formato})")
        formato, carrusel = nuevo, nuevo == "carrusel"
    if formato == "reel" and con_reel:
        sin_video = mem.setdefault("sin_video", {})
        lim_sv = (ahora - timedelta(hours=PENDIENTE_HORAS + 12)).isoformat()[:16]
        for k_sv in [k for k, v in sin_video.items() if v < lim_sv]:
            sin_video.pop(k_sv)
        marcar_videos(elegibles, carpeta, log, vistas=sin_video)
        # 16/11/2026: un turno de reel de la tarde sin noticia con video, con lluvia prevista, es el reel del clima
        # (agro/reel_clima.py, una vez por día). Las noticias esperan al turno siguiente.
        hay_video = any(c["score"].get("con_video") and c["score"]["ai_score"] >= SE.minimo_de(
            c["score"], SE.score_min(), "reel") for c in elegibles)
        if AG.grilla() and not hay_video and not fuera_de_cupo and RC.toca(mem, horario):
            datos_clima = clima_si_llueve(ahora, log)
            if datos_clima:
                mem["pendientes"] = [{k: c[k] for k in ("id", "rep", "grupo", "score", "cuando")} for c in candidatos
                                     if c["score"]["ai_score"] >= SE.score_min() - SE.video_tolerancia()
                                     ][:MAX_PENDIENTES]
                guardar(mem, ahora, ruta_mem)
                return pasada_clima(datos_clima, publicar, horario, ahora, carpeta, ruta_mem, log, publicador)
    if usadas:
        log(f"   ya salieron en esta corrida: {', '.join(sorted(usadas))}")
    hoy = ahora.strftime("%Y-%m-%d")
    # Las frenadas (NO APTA) y las retenidas para revisión no ocupan lugar en el cupo del día.
    de_hoy = [p for p in mem.get("elegidas", []) if p.get("cuando", "").startswith(hoy)
              and p.get("apta", True) and not p.get("revision") and not p.get("fuera_de_cupo")]
    elegidos, desc = SE.elegir(elegibles, de_hoy, formato=formato)
    if not elegidos and any("tope de" in m for _, m in desc):
        # Antes que dejar el horario vacío, se repite subtema con una que pase el mínimo.
        elegidos, desc = SE.elegir(elegibles, de_hoy, formato=formato, relajar=True)
        if elegidos:
            log(f"   sin variedad de temas: entra igual la mejor ({elegidos[0]['score']['subtema']})")
    for c, motivo in desc:
        descartar(c["rep"], motivo, c["score"])
    por_cli = bool(max_piezas)
    max_piezas = max_piezas or SE.por_pasada()
    if len(elegidos) > max_piezas:
        for c in elegidos[max_piezas:]:
            descartar(c["rep"], f"límite de prueba de esta corrida (--piezas {max_piezas})" if por_cli else
                      f"queda pendiente para la próxima corrida ({max_piezas} por corrida)", c["score"])
        elegidos = elegidos[:max_piezas]
    conteos["Elegidas"] = len(elegidos)

    piezas, cola, probadas, reemplazos = [], list(elegidos), set(), 0

    def reponer(motivo_caida):
        """Si una pieza se frenó, su lugar lo toma la mejor de las que quedaron afuera, con las
        mismas reglas (score, mezcla, temas). Hasta MAX_REEMPLAZOS por corrida."""
        nonlocal reemplazos
        if reemplazos >= MAX_REEMPLAZOS:
            return
        ocupados = de_hoy + [{"score": p["score"]} for p in piezas
                             if p["guion"]["apta"] and not p["guion"]["requires_review"]] + \
            [{"score": x["score"]} for x in cola]
        pool = [x for x in elegibles if x["id"] not in probadas and all(x["id"] != y["id"] for y in cola)]
        nuevo, _ = SE.elegir(pool, ocupados, formato=formato)
        if not nuevo:
            nuevo, _ = SE.elegir(pool, ocupados, formato=formato, relajar=True)
        if not nuevo:
            return
        reemplazos += 1
        cola.append(nuevo[0])
        descartadas[:] = [d for d in descartadas if d["url"] != nuevo[0]["rep"]["url"]]
        log(f"   reemplazo ({motivo_caida}): entra {nuevo[0]['score']['ai_score']} · {nuevo[0]['rep']['titulo'][:60]}")

    k = -1
    while cola:
        c = cola.pop(0)
        k += 1
        probadas.add(c["id"])
        rep, s = c["rep"], c["score"]
        otras = [n for n in c["grupo"] if n["id"] != rep["id"]]
        log(f"6) [{k + 1}/{k + 1 + len(cola)}] {s['ai_score']} · {s['subtema']} · {rep['titulo'][:70]}")
        completo = c.get("completo") or CA.completar(rep)
        # 16/11/2026: nada copiado de los medios de la competencia de Chivilcoy (la misma regla que policiales,
        # reels/competencia.py): ahora agro también toma policiales del campo.
        from reels import competencia as COMP
        rival = COMP.de_la_nota({**rep, "resumen": rep.get("descripcion", ""), "cuerpo": completo.get("cuerpo", ""),
                                 "imagen": completo.get("imagen", "")})
        if rival:
            descartar(rep, COMP.motivo(rival), s)
            reponer("de la competencia")
            continue
        base_previa = carpeta / f"{k + 1:02d}_previa"
        imagen_previa = None
        if not IMG.ia_activa():
            # Con AGRO_IMAGEN_IA=0 la foto se mira ANTES del guion: sin la original la pieza no sale.
            carpeta.mkdir(parents=True, exist_ok=True)
            imagen_previa = IMG.elegir(rep, completo.get("imagen", ""), "", base_previa.with_name(
                base_previa.name + "_imagen.jpg"), subtema=s.get("subtema", ""))
            if not imagen_previa.get("archivo") and c.get("clip") and Path(c["clip"]).is_file():
                # 17/11/2026: la nota que trae SU video no se pierde por la foto: la tapa es un cuadro del video.
                cuadro = _cuadro_del_video(Path(c["clip"]), base_previa.with_name(base_previa.name + "_cuadro.jpg"))
                if cuadro:
                    imagen_previa = {"archivo": str(cuadro), "origen": "fuente", "credito": rep.get("fuente", ""),
                                     "url_original": imagen_previa.get("url_original", ""),
                                     "motivo": f"cuadro del video de la nota ({imagen_previa.get('motivo')})"}
            if not imagen_previa.get("archivo"):
                descartar(rep, imagen_previa.get("motivo") or "sin foto real", s)
                reponer("sin foto real")
                continue
        try:
            g = GU.generar(rep, completo.get("cuerpo", ""), otras, s)
        except Exception as e:                         # noqa: BLE001
            descartar(rep, f"la IA no pudo redactar ({type(e).__name__})", s)
            reponer("la IA no redactó")
            continue
        if not g["apta"]:
            reponer(g.get("motivo") or "no apta")
        elif publicar and g["requires_review"]:
            reponer("retenida para revisión")
        base = carpeta / f"{k + 1:02d}_{WEB.slugify(g['titular'] or rep['titulo'], 40)}"
        pieza = {"id": rep["id"], "rep": rep, "grupo": c["grupo"], "score": s, "guion": g, "formato": formato,
                 "youtube": con_youtube(horario)}
        from agro import publicar as _PUB
        pieza["colab_diario"] = _PUB.colab_sucesos(s)      # 28/11/2026: colab solo en sucesos rurales
        pieza["fb_foto"] = _PUB.toca_foto_facebook(s, _PUB.fotos_facebook_de(mem, ahora), ahora,
                                                         rep.get("titulo") or "")                  # 26/12/2026
        tema = tema_siguiente(mem)
        clip = None
        carrusel_pieza = carrusel
        if g["apta"] and con_reel and not carrusel:
            clip = (Path(c["clip"]) if c.get("clip") and Path(c["clip"]).is_file()
                    else _clip_de_la_fuente(rep, completo, base))
            if not clip and formato == "reel" and AG.grilla() and not SE.noticia_reel():   # 26/12: va SU foto
                ilustrativo = video_ilustrativo(g, rep, s, mem, ahora, base, log)
                if ilustrativo:
                    clip, pieza["ilustrativo"] = ilustrativo
                    g = pieza["guion"] = con_credito_ilustrativo(g, pieza["ilustrativo"])
            carrusel_pieza = formato_segun_video(formato, clip) == "carrusel"
            pieza["formato"] = "carrusel" if carrusel_pieza else "reel"
            if clip and not pieza.get("ilustrativo"):
                pieza["youtube"] = True                # los reels con video son pocos: entran en el cupo
            elif not clip and SE.noticia_reel():
                pieza["youtube"] = False               # 26/12: el reel con foto no gasta el cupo de Shorts (como antes)
            pieza["con_video"] = bool(clip)
        if g["apta"]:
            pieza["imagen"] = imagen_previa or IMG.elegir(rep, completo.get("imagen", ""), g["prompt_imagen"],
                                                          base.with_name(base.name + "_imagen.jpg"),
                                                          subtema=s.get("subtema", ""))
            origen = pieza["imagen"]["origen"]
            credito = pieza["imagen"].get("credito", "")
            leyenda = DIS.texto_leyenda(origen, credito)
            if carrusel_pieza:
                from agro import carrusel as CAR
                try:
                    cont = CAR.contenido(g, rep, completo.get("cuerpo", ""), log=log)
                    pieza["carrusel"] = {"contenido": cont, "archivos": CAR.armar(
                        g, cont, pieza["imagen"].get("archivo"), carpeta, base.name, tema, leyenda),
                        "caption": CAR.caption(g), "tema": tema}
                    pieza["portada"] = pieza["carrusel"]["archivos"][0]
                    log(f"   carrusel: {len(pieza['carrusel']['archivos'])} diapositivas ({cont.get('via')})")
                except Exception as e:                 # noqa: BLE001
                    pieza["carrusel"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
                    log(f"   el carrusel falló: {pieza['carrusel']['error']}")
                    if publicar:
                        reponer("el carrusel falló")
            else:
                pieza["portada"] = str(POR.armar(g, pieza["imagen"].get("archivo"),
                                                 base.with_name(base.name + "_portada.jpg"),
                                                 credito=credito, origen=origen, tema=tema))
                if con_reel:
                    try:
                        t0 = time.time()
                        ilu = pieza.get("ilustrativo")
                        pieza["reel"] = GU_reel(g, pieza["imagen"].get("archivo"), base.with_suffix(".mp4"),
                                                "ilustrativo" if ilu else origen, BV.credito(ilu) if ilu else credito,
                                                clip=clip, tema=tema)
                        if ilu:
                            BV.anotar(mem.setdefault("banco_usados", {}), ilu, ahora)
                        que = ("con un video ilustrativo, " if ilu else "con el video de la fuente, ") if clip else ""
                        log(f"   reel {pieza['reel']['duracion']:.0f} s, {pieza['reel']['peso_kb']} KB "
                            f"({que}{time.time() - t0:.0f} s)")
                    except Exception as e:             # noqa: BLE001 — la portada queda igual
                        pieza["reel"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
                        log(f"   el reel falló: {pieza['reel']['error']}")
                        if publicar:
                            reponer("el reel falló")
        slug = WEB.slugify(g.get("titulo_web") or g["titular"], 70)
        url_web = f"https://{WEB.SITIO}/n/{slug}"
        if carrusel_pieza:
            from agro import carrusel as CAR
            pieza["textos"] = {"Instagram (carrusel)": CAR.caption(g),
                               "Facebook (fotos + link)": GU.texto_red(g, "facebook", url_web),
                               f"Web: {g.get('titulo_web')}": g.get("nota_web", "")}
        else:
            pieza["textos"] = {"Instagram (reel)": GU.texto_red(g, "instagram"),
                               "Facebook (reel)": GU.texto_red(g, "facebook", url_web),
                               "YouTube Shorts": f"{g['titular']}\n\n{GU.texto_red(g, 'youtube', url_web)}",
                               f"Web: {g.get('titulo_web')}": g.get("nota_web", "")}
        listo = (bool((pieza.get("carrusel") or {}).get("archivos")) if carrusel_pieza
                 else bool((pieza.get("reel") or {}).get("archivo")))
        if g["requires_review"] or not g["apta"]:
            estado = "RETENIDA para revisión" if g["requires_review"] else "NO APTA"
            pieza["plan"] = {"Estado": estado, "Motivo": g.get("motivo_revision") or g.get("motivo")}
        elif carrusel_pieza:
            pieza["plan"] = {"Hora": f"{horario:%d/%m %H:%M}", "Web (sección Agro)": url_web,
                             "Instagram @diarioyradioagro": f"carrusel de {len((pieza.get('carrusel') or {}).get('archivos') or [])} diapositivas + texto + hashtags",
                             "Facebook @diarioyradioagro": "las diapositivas como fotos + texto + link a la nota",
                             "Publicación automática": "SÍ" if publicar else "APAGADA (simulación)"}
        else:
            pieza["plan"] = {"Hora": f"{horario:%d/%m %H:%M}", "YouTube Shorts": "reel 4:5 + título + link a la nota",
                             "Web (sección Agro)": url_web, "Facebook @diarioyradioagro": "reel + texto + link",
                             "Instagram @diarioyradioagro": "reel 4:5 + texto + 5 hashtags",
                             "Publicación automática": "SÍ" if publicar else "APAGADA (simulación)"}
        piezas.append(pieza)
        anotada = {
            "id": rep["id"], "cuando": ahora.isoformat(timespec="minutes"), "titulo_original": rep["titulo"],
            "descripcion": rep.get("descripcion", "")[:300], "fuente": rep["fuente"], "url": rep["url"],
            "titular": g["titular"], "volanta": g.get("volanta", ""), "score": s, "apta": g["apta"],
            "revision": g["requires_review"], "fuera_de_cupo": fuera_de_cupo, "formato": pieza["formato"],
            "turno": horario.isoformat() if publicar else ""}
        mem.setdefault("elegidas", []).append(anotada)
        if "Hora" in pieza["plan"] and listo:
            mem["tema_ultimo"] = tema
        if publicar and "Hora" in pieza["plan"] and listo:
            # Se anota ANTES de publicar: si la corrida se corta en el medio, la próxima no la repite.
            anotada["publicado"] = {"estado": "publicando"}
            guardar(mem, ahora, ruta_mem)
            log("   publicando…")
            res = publicador(pieza, log=log)
            anotada["portada_url"] = res.pop("portada_url", "") if isinstance(res, dict) else ""
            anotada["publicado"] = pieza["publicado"] = res
            ok = [r for r, v in res.items() if isinstance(v, dict) and not v.get("error")]
            pieza["plan"]["Publicado en"] = ", ".join(ok) or "ninguna red"
            for r, v in res.items():
                if isinstance(v, dict) and v.get("error"):
                    pieza["plan"][f"Falló {r}"] = v["error"]
            guardar(mem, ahora, ruta_mem)
    conteos["Piezas armadas"] = sum(1 for p in piezas if p["guion"]["apta"])
    conteos["Reemplazos"] = reemplazos
    conteos["Retenidas para revisión"] = sum(1 for p in piezas if p["guion"]["requires_review"])

    # Las buenas que no se probaron esperan a las corridas siguientes (hasta PENDIENTE_HORAS).
    mem["pendientes"] = [{k: c[k] for k in ("id", "rep", "grupo", "score", "cuando")}
                         for c in candidatos
                         if c["score"]["ai_score"] >= SE.score_min() and c["id"] not in probadas][:MAX_PENDIENTES]
    conteos["Quedan pendientes"] = len(mem["pendientes"])
    if publicar:
        conteos["Publicadas"] = sum(1 for p in piezas if p.get("publicado"))
    guardar(mem, ahora, ruta_mem)
    inf = {"cuando": f"{ahora:%d/%m/%Y %H:%M}", "formato": formato, "conteos": conteos, "fuentes": inf_fuentes,
           "piezas": piezas,
           "descartadas": sorted(descartadas, key=lambda d: -(d["score"] or 0) if isinstance(d["score"], int) else 0),
           "grupos_duplicados": [{"notas": g, "como": ag["como"]} for g in grupos if len(g) > 1],
           "config": {"score_min": SE.score_min(), "max_dia": SE.max_dia(), "horas": horas},
           "publicar": publicar}
    (carpeta / "informe.json").write_text(json.dumps(inf, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    ruta = INF.escribir(inf, carpeta)
    log(f"Listo: {ruta}")
    return ruta


def formato_segun_video(formato: str, clip) -> str:
    """6/11/2026 (pedido del editor: «cambiar los reels a carrusel y mantener el reel solo si hay video»):
    en un turno de reel, la nota sin video propio sale en carrusel. AGRO_FORMATO=reel vuelve a hacer reel
    con todas."""
    # 26/12/2026: desde ahora, con la foto original también es reel (agro/seleccion.noticia_reel).
    if (formato != "reel" or clip or SE.noticia_reel()
            or (os.environ.get("AGRO_FORMATO") or "").strip().lower() == "reel"):
        return formato
    return "carrusel"


def clima_si_llueve(ahora: datetime, log=print, chivilcoy=None, grilla=None):
    """Los datos del reel del clima si en Chivilcoy se esperan al menos RC.minimo_mm() en 72 h, o None."""
    try:
        mm = (chivilcoy or RC.lluvia_chivilcoy)(ahora)
    except Exception:                                  # noqa: BLE001
        mm = None
    if mm is None or mm < RC.minimo_mm():
        log(f"   reel del clima: no ({'sin pronóstico' if mm is None else f'{mm:.0f} mm previstos en Chivilcoy'})")
        return None
    log(f"   reel del clima: {mm:.0f} mm previstos en Chivilcoy en 72 h")
    try:
        return (grilla or RC.datos)(ahora, log=log)
    except Exception as e:                             # noqa: BLE001
        log(f"   reel del clima: falló el pronóstico ({type(e).__name__})")
        return None


def pasada_clima(datos_clima: dict, publicar: bool, horario: datetime, ahora: datetime, carpeta: Path, ruta_mem: Path,
                 log=print, publicador=None) -> Path:
    """Arma (y con --publicar publica) el reel del clima en el turno de `horario` y lo anota en la memoria."""
    mem = cargar(ruta_mem)
    pieza = RC.pieza(datos_clima, horario, carpeta, tema_siguiente(mem))
    log(f"   reel del clima: {pieza['reel']['duracion']:.0f} s, {pieza['reel']['peso_kb']} KB")
    anotada = {"id": pieza["id"], "cuando": ahora.isoformat(timespec="minutes"), "titulo_original": pieza["rep"]["titulo"],
               "descripcion": "", "fuente": "MET Norway", "url": "", "titular": pieza["guion"]["titular"],
               "volanta": "Clima", "score": pieza["score"], "apta": True, "revision": False, "fuera_de_cupo": True,
               "formato": "clima", "turno": horario.isoformat() if publicar else ""}
    mem.setdefault("elegidas", []).append(anotada)
    plan = {"Hora": f"{horario:%d/%m %H:%M}", "Instagram @diarioyradioagro": "reel del clima + historia",
            "Facebook @diarioyradioagro": "reel del clima + historia",
            "Publicación automática": "SÍ" if publicar else "APAGADA (simulación)"}
    if publicar:
        if publicador is None:
            from agro import publicar as PUB
            publicador = PUB.publicar
        anotada["publicado"] = {"estado": "publicando"}
        guardar(mem, ahora, ruta_mem)
        res = publicador(pieza, log=log)
        anotada["portada_url"] = res.pop("portada_url", "") if isinstance(res, dict) else ""
        anotada["publicado"] = res
        plan["Publicado en"] = ", ".join(r for r, v in res.items() if isinstance(v, dict) and not v.get("error")) or "ninguna red"
    guardar(mem, ahora, ruta_mem)
    inf = {"cuando": f"{ahora:%d/%m/%Y %H:%M}", "formato": "reel del clima",
           "conteos": {"Reel del clima": f"{datos_clima.get('chivilcoy_total') or 0:.0f} mm previstos en Chivilcoy",
                       **plan},
           "fuentes": [], "piezas": [], "descartadas": [], "grupos_duplicados": [], "publicar": publicar,
           "config": {"score_min": SE.score_min(), "max_dia": SE.max_dia(), "horas": 72}}
    (carpeta / "informe.json").write_text(json.dumps(inf, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    (carpeta / "texto_clima.txt").write_text(pieza["guion"]["descripcion"], encoding="utf-8")
    return INF.escribir(inf, carpeta)


def video_ilustrativo(g: dict, rep: dict, s: dict, mem: dict, ahora: datetime, base: Path, log=print):
    """(clip, video del banco) para un turno de reel cuya nota no trae video (agro/banco_video.py), o None."""
    from agro import banco_video as BVI
    texto = " ".join(str(x or "") for x in (g.get("titular"), g.get("volanta"), g.get("bajada"), rep.get("titulo"),
                                             rep.get("descripcion")))
    video = BVI.elegir(texto, s.get("subtema", ""), mem.get("banco_usados") or {}, ahora)
    if not video:
        return None
    clip = BVI.bajar(video, base.with_name(base.name + "_ilustrativo.mp4"))
    if not clip:
        log(f"   el video ilustrativo {video['archivo']} no se pudo bajar")
        return None
    log(f"   sin video propio: va el ilustrativo {video['archivo']} ({video.get('tag')}: {video.get('describe', '')[:60]})")
    return clip, video


def _cuadro_del_video(clip: Path, destino: Path, mirar=None):
    """Un cuadro del video de la nota sin letras (zócalos, placas) para la tapa, o None. Prueba tres momentos."""
    import subprocess
    if mirar is None:
        from archivo import imagen as IM
        mirar = IM.tiene_texto
    for i, seg in enumerate((1.5, 4, 8)):
        sal = destino.with_name(f"{destino.stem}_{i}.jpg")
        try:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(seg), "-i", str(clip), "-frames:v", "1",
                            "-q:v", "2", str(sal)], check=True, capture_output=True, timeout=60)
        except Exception:                                  # noqa: BLE001
            continue
        if sal.is_file() and sal.stat().st_size > 5000 and not mirar(str(sal)):
            return sal
    return None


def con_credito_ilustrativo(g: dict, video: dict) -> dict:
    """El guion con el crédito del video ilustrativo al final del texto (la licencia pide autor y licencia)."""
    from agro import banco_video as BVI
    linea = BVI.linea_caption(video)
    if linea in (g.get("descripcion") or ""):
        return g
    return dict(g, descripcion=(g.get("descripcion") or "").rstrip() + "\n\n" + linea)


def video_max_seg() -> float:
    """El video más largo que entra en un reel de agro: 90 s (31/10/2026, pedido del editor: «videos cortos
    de máximo 1 minuto y medio»). AGRO_VIDEO_MAX_SEG."""
    try:
        return float(os.environ.get("AGRO_VIDEO_MAX_SEG") or 90)
    except ValueError:
        return 90.0


def _clip_de_la_fuente(rep: dict, completo: dict, base: Path):
    """El video PROPIO de la nota (el que el medio aloja en su página; los de YouTube no se pueden bajar),
    de 4 s a video_max_seg(). None si no hay o no sirve. Hasta el 31/10/2026 solo se usaban los de fuentes
    oficiales o de prensa; el editor pidió usar los de todos los medios."""
    url = completo.get("video") or ""
    if not url or float(completo.get("video_seg") or 0) > video_max_seg():   # el medio dice que es largo
        return None
    try:
        from reels.flujo import _bajar_video
        clip = _bajar_video(url, base.with_name(base.name + "_clip.mp4"))
    except Exception:                                  # noqa: BLE001
        return None
    if not clip:
        return None
    try:
        from reels import reel_bot as R
        dur = float(R.motor().duration_seconds(clip) or 0)
    except Exception:                                  # noqa: BLE001
        dur = 0
    if not 4 <= dur <= video_max_seg():
        Path(clip).unlink(missing_ok=True)
        return None
    # 10/12/2026, el editor: «que tengan sentido: si habla de abigeato o robos no pongas una cosechadora». La página del medio trae también los videos de OTRAS notas (el reproductor de «relacionados»): el
    # mismo control que @diarioyradio y los virales de agro (reels/control_video.py; VIDEO_CONTROL=0 lo apaga).
    from reels import control_video as CV
    control = CV.controlar(clip, rep.get("titulo") or "", completo.get("bajada") or rep.get("resumen") or "",
                           completo.get("cuerpo") or "", completo.get("video_nombre") or "", carpeta=Path(clip).parent)
    if not control.get("ok"):
        print(f"   video descartado en «{(rep.get('titulo') or '')[:60]}»: {control.get('motivo')}", flush=True)
        Path(clip).unlink(missing_ok=True)
        return None
    # 10/12/2026: sin la placa de cierre del medio que lo publicó (reels/placa_medio.py; VIDEO_SIN_PLACA_MEDIO=0).
    from reels import placa_medio as PM
    sin = PM.quitar(clip, rep.get("medio") or rep.get("fuente") or "", rep.get("titulo") or "")
    if sin.get("cortado"):
        print(f"   sin la placa del medio ({sin.get('placa_seg')} s): «{(rep.get('titulo') or '')[:60]}»", flush=True)
    return clip


def videos_a_revisar() -> int:
    """Cuántas candidatas (las mejores) se abren antes de elegir para ver si traen video. AGRO_VIDEO_REVISAR."""
    try:
        return max(0, int(os.environ.get("AGRO_VIDEO_REVISAR") or 25))
    except ValueError:
        return 25


def marcar_videos(candidatos: list, carpeta: Path, log=print, completar=None, bajar=None, vistas=None) -> int:
    """PRIORIZAR LAS NOTAS CON VIDEO (31/10/2026). Antes de la selección se abren las mejores candidatas (por
    prioridad, con puntaje suficiente) y se baja el video de las que lo traen: la que tiene uno de hasta
    video_max_seg() queda marcada (score «con_video», que suma AGRO_BONO_VIDEO al ordenar) y guarda el clip
    y la nota leída para no volver a bajarlos. Devuelve cuántas quedaron con video."""
    completar = completar or CA.completar
    bajar = bajar or _clip_de_la_fuente
    # 16/11/2026: se abren más notas (25) y también las que quedan hasta VIDEO_TOLERANCIA debajo del mínimo (con
    # video entran igual en un turno de reel). Las que ya se abrieron sin video no se vuelven a abrir
    # (mem["sin_video"], `vistas`): así cada corrida mira notas nuevas.
    minimo = SE.score_min() - SE.video_tolerancia()
    # 17/11/2026: los policiales del campo se abren con su tolerancia propia (entran con video aunque puntúen menos).
    minimo_pol = SE.score_min() - max(SE.video_tolerancia(), SE.policial_video_tolerancia())
    vistas = vistas if vistas is not None else {}
    orden = sorted((c for c in candidatos if c["id"] not in vistas and not c.get("clip")   # ya bajado en este turno
                    and c["score"].get("ai_score", 0) >= (
                        minimo_pol if c["score"].get("policial_rural") else minimo)),
                   key=lambda c: SE.prioridad(c["score"]), reverse=True)[:videos_a_revisar()]
    con = 0
    for c in orden:
        try:
            completo = completar(c["rep"])
        except Exception:                              # noqa: BLE001 — se vuelve a leer al armarla
            continue
        if not completo.get("ok", True):
            continue
        c["completo"] = completo
        clip = None
        if completo.get("video"):
            carpeta.mkdir(parents=True, exist_ok=True)
            clip = bajar(c["rep"], completo, carpeta / f"video_{c['id']}")
        if clip:
            c["clip"] = str(clip)
            c["score"] = dict(c["score"], con_video=True)
            con += 1
        else:
            vistas[c["id"]] = (c.get("cuando") or "")[:16]
            if c["score"].get("con_video"):
                c["score"] = {k: v for k, v in c["score"].items() if k != "con_video"}
    if orden:
        log(f"   videos: {con} de las {len(orden)} mejores traen uno de hasta {video_max_seg():.0f} s")
    return con


def GU_reel(g, imagen, salida, origen="ia", credito="", clip=None, tema="blanco"):
    from agro import reel as RE
    return RE.armar(g, imagen, salida, origen=origen, credito=credito, clip=clip, tema=tema)


# ─────────────────────────────────────────────────────────────────────────────────────────────
# Historias y el carrusel de los números de la semana
# ─────────────────────────────────────────────────────────────────────────────────────────────
def _publicadas(mem: dict, desde: datetime) -> list:
    """Lo nuestro publicado desde `desde`, de lo más nuevo a lo más viejo."""
    lim = desde.isoformat(timespec="minutes")
    sal = [p for p in mem.get("elegidas", []) if p.get("cuando", "") >= lim and p.get("apta", True)
           and not p.get("revision") and p.get("publicado") and p["publicado"].get("estado") != "publicando"
           and any(isinstance(v, dict) and not v.get("error") for v in p["publicado"].values())]
    return sorted(sal, key=lambda p: p.get("turno") or p.get("cuando", ""), reverse=True)


def _bajar(url: str, destino: Path) -> str:
    if not url:
        return ""
    try:
        from reels.flujo import _bajar_foto
        return str(destino) if _bajar_foto(url, destino) else ""
    except Exception:                                  # noqa: BLE001
        return ""


def pasada_historias(publicar: bool, horario: datetime, bloque: str, log=print, publicador=None,
                     carpeta: Path = None, ahora: datetime = None) -> Path:
    from agro import historias as HI
    from agro import mercado as M
    log = _con_reloj(log)
    ahora = ahora or datetime.now(TZ_AR)
    carpeta = carpeta or SALIDA / ahora.strftime("%Y-%m-%d_%H%M")
    ruta_mem = MEMORIA_REAL if publicar else MEMORIA
    mem = cargar(ruta_mem)
    log(f"[agro] HISTORIAS «{bloque}» {'REALES' if publicar else 'SIMULADAS'} {ahora:%d/%m %H:%M} → {carpeta}")
    datos = M.leer_todo(mem, momento=ahora, log=log)
    hechas = _publicadas(mem, ahora - timedelta(hours=24))
    recientes = []
    for i, p in enumerate(hechas[:4]):
        recientes.append({"titular": p["titular"], "volanta": p.get("volanta", ""),
                          "imagen": _bajar(p.get("portada_url", ""), carpeta / f"reciente_{i}.jpg")})
    hoy = [p for p in hechas if (p.get("turno") or p.get("cuando", ""))[:10] == ahora.date().isoformat()]
    novedad = None
    if hoy:
        n = hoy[0]
        novedad = {"titular": n["titular"], "formato": n.get("formato", "reel"),
                   "portada": _bajar(n.get("portada_url", ""), carpeta / "novedad.jpg")}
    if bloque == "cierre" and ahora.weekday() >= 5:
        recientes = [r for r, p in zip(recientes, hechas) if p in hoy] or recientes
    alertas_ya = {i.get("clave") for h in (mem.get("historias") or {}).values()
                  if h.get("dia") == ahora.date().isoformat() for i in h.get("items") or []}
    tanda = HI.armar_tanda(bloque, datos, mem, carpeta, ahora, recientes, novedad, alertas_ya)
    log(f"   {len(tanda)} historias: {', '.join(t['tipo'] for t in tanda)}")
    registro = {"dia": ahora.date().isoformat(), "bloque": bloque, "items": [dict(t) for t in tanda]}
    mem.setdefault("historias", {})
    if publicar and tanda:
        if publicador is None:
            from agro import publicar as PUB
            publicador = PUB.publicar_historias
        registro["publicado"] = {"estado": "publicando"}
        mem["historias"][horario.isoformat()] = registro
        guardar(mem, ahora, ruta_mem)
        res = publicador(tanda, log=log)
        registro["publicado"] = {"estado": "listo", "resultado": res}
        for item, r in zip(registro["items"], res.get("items") or []):
            item["publicado"] = r
        # 23/10/2026: las de datos (clima, alertas, granos, dólar, Chicago) también en @diarioyradio.
        from agro import publicar as PUB
        if publicador is PUB.publicar_historias and PUB.historias_al_diario():
            al_diario = [t for t in tanda if t["tipo"] in PUB.TIPOS_AL_DIARIO]
            if al_diario:
                registro["diario"] = PUB.publicar_historias_diario(al_diario, log=log)
    else:
        mem["historias"][horario.isoformat()] = dict(registro, simulado=True) if not publicar else registro
    for it in registro["items"]:
        it.pop("archivo", None) if publicar else None
    guardar(mem, ahora, ruta_mem)
    inf = {"cuando": f"{ahora:%d/%m/%Y %H:%M}", "formato": "historias", "bloque": bloque,
           "conteos": {"Historias": len(tanda),
                       "Publicadas": sum(1 for t in registro["items"] if t.get("publicado") and not
                                         any((v or {}).get("error") for v in t["publicado"].values()))
                       if publicar else 0},
           "historias": tanda, "fuentes": [], "piezas": [], "descartadas": [], "grupos_duplicados": [],
           "config": {"score_min": SE.score_min(), "max_dia": SE.max_dia(), "horas": 0}, "publicar": publicar,
           "resultado": registro.get("publicado")}
    (carpeta / "informe.json").write_text(json.dumps(inf, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return INF.escribir(inf, carpeta)


def pasada_numeros(publicar: bool, horario: datetime, log=print, publicador=None, carpeta: Path = None,
                   ahora: datetime = None) -> Path:
    """Sábado: el carrusel «Los números de la semana» (solo datos, sin IA)."""
    from agro import carrusel as CAR
    from agro import mercado as M
    log = _con_reloj(log)
    ahora = ahora or datetime.now(TZ_AR)
    carpeta = carpeta or SALIDA / ahora.strftime("%Y-%m-%d_%H%M")
    ruta_mem = MEMORIA_REAL if publicar else MEMORIA
    mem = cargar(ruta_mem)
    log(f"[agro] CARRUSEL «Los números de la semana» {'REAL' if publicar else 'SIMULADO'} {ahora:%d/%m %H:%M}")
    datos = M.leer_todo(mem, momento=ahora, log=log)
    tema = tema_siguiente(mem)
    # 21/11/2026 (el editor: «dejá el carrusel para lo que es noticias»): es un REEL animado, sin foto (arranca con
    # los datos). AGRO_SEMANA_FORMATO=carrusel vuelve al carrusel, cuya tapa es una imagen IA del banco (con
    # AGRO_IMAGEN_IA=0 ese carrusel no sale y va uno de noticia).
    es_reel = (os.environ.get("AGRO_SEMANA_FORMATO") or "").strip().lower() != "carrusel"
    imagen = "" if es_reel else (IMG.del_banco("mercados", ahora.date().isoformat()) if IMG.ia_activa() else "")
    r = CAR.numeros_semana(mem, datos, carpeta, ahora.date(), imagen, tema, reel=es_reel) if (imagen or es_reel) else None
    if not r:
        log("   sin foto real para la tapa o sin datos suficientes: va un carrusel de noticia")
        guardar(mem, ahora, ruta_mem)
        return pasada(log=log, publicar=publicar, publicador=publicador, formato="carrusel", horario=horario,
                      ahora=ahora, carpeta=carpeta)
    g = {"titular": r["titular"], "volanta": "Los números de la semana", "bajada": "", "descripcion": r["caption"],
         "hashtags": [], "titulo_web": "", "nota_web": "", "apta": True, "requires_review": False}
    pieza = {"id": f"semana-{ahora:%Y%m%d}", "rep": {"url": "", "fuente": "datos", "titulo": r["titular"]},
             "grupo": [], "score": {"ai_score": "", "subtema": "mercados", "tema": "números de la semana"},
             "guion": g, "formato": "reel" if es_reel else "carrusel", "datos": True,
             "portada": r["reel"]["vista"] if es_reel else r["archivos"][0],
             "carrusel": {"archivos": r["archivos"], "caption": r["caption"], "contenido": r["contenido"], "tema": tema},
             "plan": {"Hora": f"{horario:%d/%m %H:%M}",
                      "Instagram": "reel de datos animado" if es_reel else "carrusel de datos",
                      "Facebook": "el reel" if es_reel else "las diapositivas como fotos"}}
    if es_reel:
        pieza.update(reel=r["reel"], redes=("facebook", "instagram"), youtube=False)
    anotada = {"id": pieza["id"], "cuando": ahora.isoformat(timespec="minutes"), "titulo_original": r["titular"],
               "fuente": "datos", "url": "", "titular": r["titular"], "volanta": "Los números de la semana",
               "score": pieza["score"], "apta": True, "revision": False, "fuera_de_cupo": True,
               "formato": pieza["formato"],
               "turno": horario.isoformat() if publicar else ""}
    mem.setdefault("elegidas", []).append(anotada)
    mem["tema_ultimo"] = tema
    if publicar:
        if publicador is None:
            from agro import publicar as PUB
            publicador = PUB.publicar
        anotada["publicado"] = {"estado": "publicando"}
        guardar(mem, ahora, ruta_mem)
        res = publicador(pieza, log=log)
        anotada["portada_url"] = res.pop("portada_url", "") if isinstance(res, dict) else ""
        anotada["publicado"] = pieza["publicado"] = res
    guardar(mem, ahora, ruta_mem)
    inf = {"cuando": f"{ahora:%d/%m/%Y %H:%M}", "formato": "carrusel", "conteos": {"Diapositivas": len(r["archivos"])},
           "fuentes": [], "piezas": [], "carrusel_datos": pieza, "descartadas": [], "grupos_duplicados": [],
           "config": {"score_min": SE.score_min(), "max_dia": SE.max_dia(), "horas": 0}, "publicar": publicar}
    (carpeta / "informe.json").write_text(json.dumps(inf, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return INF.escribir(inf, carpeta)


def main():
    entorno.consola_utf8()
    ap = argparse.ArgumentParser(description="Agro: la corrida del horario; con --publicar, la publica")
    ap.add_argument("--publicar", action="store_true", help="publica de verdad (memoria estado/agro.json)")
    ap.add_argument("--tipo", choices=AG.TIPOS + ("numeros",), default="",
                    help="qué armar (simulación o --fuera-de-cupo); «numeros» = el carrusel «Los números de la semana»")
    ap.add_argument("--bloque", choices=AG.BLOQUES, default="", help="qué tanda de historias (simulación)")
    ap.add_argument("--fuera-de-cupo", action="store_true",
                    help="una corrida a mano que no ocupa lugar en la agenda del día")
    ap.add_argument("--piezas", type=int, default=0, help="arma como mucho N piezas (0 = las que elija)")
    ap.add_argument("--sin-reel", action="store_true", help="solo portadas")
    ap.add_argument("--horas", type=int, default=48, help="antigüedad máxima de las notas")
    ap.add_argument("--olvidar", action="store_true", help="borra la memoria de la simulación y sale")
    a = ap.parse_args()
    if a.olvidar:
        MEMORIA.unlink(missing_ok=True)
        print("Memoria de la simulación borrada.")
        return 0
    if a.fuera_de_cupo and not a.tipo:
        ap.error("--fuera-de-cupo necesita --tipo")
    if a.publicar:
        # Lo del campo que publica @diarioyradio llega como invitación a colaborar (reels/colab_agro.py,
        # 27/10/2026): acá se aceptan las que no se pudieron aceptar al momento (las del bot del diario).
        from reels import colab_agro
        colab_agro.aceptar_pendientes()
    ruta = correr(publicar=a.publicar, tipo=a.tipo, bloque=a.bloque, fuera_de_cupo=a.fuera_de_cupo,
                  max_piezas=a.piezas, con_reel=not a.sin_reel, horas=a.horas)
    fallas = []
    for r in (ruta if isinstance(ruta, list) else [ruta]):
        inf = json.loads((r.parent / "informe.json").read_text(encoding="utf-8"))
        fallas += [f"{p['guion']['titular']}: {red}" for p in inf["piezas"]
                   for red, v in (p.get("publicado") or {}).items() if isinstance(v, dict) and v.get("error")]
        for h in (inf.get("resultado") or {}).get("resultado", {}).get("items", []) if inf.get("resultado") else []:
            fallas += [f"historia: {red}: {v['error']}" for red, v in (h or {}).items()
                       if isinstance(v, dict) and v.get("error")]
    if fallas:
        print("FALLARON:\n- " + "\n- ".join(fallas))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
