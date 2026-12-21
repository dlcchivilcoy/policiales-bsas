# -*- coding: utf-8 -*-
"""LOS 11 REELS DE PRUEBA DEL DÍA de @diarioyradioagro (14/12/2026).

Pedido del editor: «que se activen los reels de prueba, seguramente de policiales nacionales, conurbano, interior que
tengan que ver con agro» y «necesito que se usen los 11 por día» (el tope de la API de Instagram por cuenta).

Desde el 25/11/2026 los virales del campo de la grilla salen como reels COMUNES (agro/virales.como_prueba), así que la
cuenta no usaba ninguno de los 11 reels de prueba. Ahora, aparte de la grilla, salen 11 reels de PRUEBA por día (los
ven solo los que no siguen la cuenta: no cargan el feed ni cuentan para el margen entre posteos):

- Cuándo: 11 turnos «prueba» dentro de las corridas de siempre (no hace falta ninguna tarea nueva en cron-job.org). Los
  elige el aprendiz de agro (aprendiz/agro.horas_prueba) entre los LUGARES libres del día (lejos de los posteos del
  feed); sin modelo, los HORAS_DEFECTO. La lista del día queda fija en estado/agro.json («prueba_horas») la primera vez
  que corre una corrida: si el modelo cambia a mitad del día, los turnos no se mueven.
- Qué: la misma búsqueda que los virales del campo (agro/virales.candidatas), con MÁS FUENTES (los portales de
  nacionales y sus policiales, los diarios de Santa Fe, Córdoba y Entre Ríos, y además todas las de agro: los medios
  del campo, las oficiales y los diarios de la zona). Primero los policiales del campo (abigeato, robos en campos,
  silobolsas, maquinaria, hacienda, faena clandestina), después los virales del campo, después lo demás del campo.
  Dentro de cada nivel, lo que más portales cuentan y lo que el aprendiz aprendió que rinde (tema, medio, lugar).
- Con qué: el video propio de la nota (con el control de que sea de esa nota); si ninguna trae, la foto original (nunca
  IA). Los filtros de siempre: solo del campo (palabras + juez de IA), nada de la competencia de Chivilcoy, lo
  económico afuera, sin repetir lo que ya salió en la cuenta (feed o prueba).

AGRO_PRUEBA_CUANTOS (9; "0" los apaga) · AGRO_PRUEBA_HORAS («07:20,09:00,…» fija los horarios a mano).

21/12/2026 (informe semanal, pedido del usuario): de 11 a 9 por día. Instagram no deja publicar más de ~10 reels de
prueba por API en 24 h corridas: con 11 turnos, el 18/12 rechazó 3 («Alcanzaste el número máximo de reels de prueba…
[9/2207078]») y salieron 6. Y los temas técnicos o institucionales sin gancho quedan afuera (agro/virales.tecnica):
~110 vistas de mediana contra ~290 de los que tienen conflicto, alarma o récord. AGRO_PRUEBA_SIN_TECNICAS=0 los vuelve
a dejar entrar.
"""
from __future__ import annotations

import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

CUANTOS_DEFECTO = 9
# Sin modelo: uno por hueco de la grilla del día, lejos de los posteos del feed (± MARGEN_FEED_MIN).
HORAS_DEFECTO = "07:20,09:00,09:30,11:10,12:25,14:40,15:20,17:10,18:55,20:25,22:40"
DESDE, HASTA = (7, 10), (23, 30)        # la ventana de los reels de prueba
PASO_LUGARES_MIN = 5
MARGEN_FEED_MIN = 12                    # lejos de un posteo del feed (no salen dos cosas juntas)
SEPARACION_MIN = 35                     # entre dos reels de prueba
ESPERA_MAX_MIN = 80                     # como los demás turnos: ninguna corrida espera más de 80 min


def cuantos() -> int:
    try:
        return max(0, min(11, int((os.environ.get("AGRO_PRUEBA_CUANTOS") or str(CUANTOS_DEFECTO)).strip())))
    except ValueError:
        return CUANTOS_DEFECTO


def sin_tecnicas() -> bool:
    return (os.environ.get("AGRO_PRUEBA_SIN_TECNICAS") or "1").strip() != "0"


def _horas(crudo: str) -> list[tuple[int, int]]:
    from agro import virales as V
    return sorted(set(V._horas(crudo)))


def _ocupados() -> list[int]:
    """Los minutos del día con algo en el feed o en un workflow propio (la zona 11:25, la Provincia 12:40, el informe
    20:05)."""
    from agro import agenda as AG
    ocupados = [h * 60 + m for h, m in AG._grilla("noticia") + AG._grilla("viral")]
    datos = AG.hora_reel_datos()
    if datos:
        ocupados.append(datos[0] * 60 + datos[1])
    return sorted(ocupados + [11 * 60 + 25, 12 * 60 + 40, 20 * 60 + 5])


def lugares() -> list[tuple[int, int]]:
    """Los momentos posibles del día para un reel de prueba: dentro de la ventana, lejos del feed y dentro del tiempo
    que espera la corrida que los publica."""
    from agro import agenda as AG
    inicios = sorted(h * 60 + m for h, m in AG.corridas())
    ocupados = _ocupados()
    salida = []
    t = DESDE[0] * 60 + DESDE[1]
    while t <= HASTA[0] * 60 + HASTA[1]:
        previos = [i for i in inicios if i <= t]
        if previos and t - previos[-1] <= ESPERA_MAX_MIN and all(abs(t - o) >= MARGEN_FEED_MIN for o in ocupados):
            salida.append((t // 60, t % 60))
        t += PASO_LUGARES_MIN
    return salida


MEMORIA = Path(__file__).resolve().parent.parent / "estado" / "agro.json"


def _leer_memoria() -> dict:
    """Solo para leer (sin importar agro/pasada, que trae todo lo de las imágenes: el aprendiz corre sin eso)."""
    try:
        return json.loads(MEMORIA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def horas_del_dia(dia: date, guardar: bool = True) -> list[tuple[int, int]]:
    """Los horarios de los reels de prueba de ese día. AGRO_PRUEBA_HORAS manda; si no, los que ya quedaron fijos en la
    memoria; si no, los que elige el aprendiz (o los de siempre). Con `guardar`, la lista queda fija en la memoria."""
    n = cuantos()
    if n == 0:
        return []
    crudo = (os.environ.get("AGRO_PRUEBA_HORAS") or "").strip()
    if crudo:
        return _horas(crudo)[:n]
    clave = dia.isoformat()
    fijas = (_leer_memoria().get("prueba_horas") or {}).get(clave)
    if fijas:
        return [tuple(x) for x in fijas][:n]
    from aprendiz import agro as AA
    elegidas = AA.horas_prueba(dia, lugares(), n, SEPARACION_MIN) or _horas(HORAS_DEFECTO)[:n]
    if guardar:
        from agro import pasada as PA
        mem = PA.cargar(PA.MEMORIA_REAL)
        mem.setdefault("prueba_horas", {})[clave] = [list(x) for x in elegidas]
        limite = (dia - timedelta(days=7)).isoformat()
        mem["prueba_horas"] = {k: v for k, v in mem["prueba_horas"].items() if k >= limite}
        PA.guardar(mem, datetime.now(PA.TZ_AR), PA.MEMORIA_REAL)
    return elegidas


def horas_agenda() -> list[tuple[int, int]]:
    """Para la agenda del día (agro/agenda.py): no escribe nada (la agenda se arma en muchos lugares)."""
    return horas_del_dia(datetime.now(timezone(timedelta(hours=-3))).date(), guardar=False)


def fijar_hoy(ahora: datetime) -> None:
    """La primera corrida del día deja fija la lista (la llama agro/pasada.correr_corrida)."""
    try:
        horas_del_dia(ahora.date(), guardar=True)
    except Exception:  # noqa: BLE001 — sin memoria, quedan los que calcule cada corrida
        pass


def notas(ahora: datetime, log=print) -> list:
    """Las notas de los portales (agro/virales._bajar_todo) más las de todas las fuentes de agro (medios del campo,
    oficiales y diarios de la zona), en el formato de nacionales/portales."""
    from agro import captura as CA
    from agro import fuentes as FU
    from agro import virales as V
    salida = V._bajar_todo(log)
    vistas = {n.get("url") for n in salida}
    try:
        agro, _ = CA.capturar(FU.activas(), ahora, horas_max=V.HORAS_SUCESO if V.prueba_sucesos() else V.HORAS, log=lambda *a: None)
    except Exception as e:  # noqa: BLE001
        log(f"   reels de prueba: las fuentes de agro no anduvieron ({type(e).__name__})")
        agro = []
    for n in agro:
        if not n.get("url") or n["url"] in vistas:
            continue
        vistas.add(n["url"])
        try:
            fecha = datetime.fromisoformat(n["publicado"]).timestamp() if n.get("publicado") else 0
        except ValueError:
            fecha = 0
        salida.append({"titulo": n.get("titulo") or "", "resumen": n.get("descripcion") or "", "url": n["url"],
                       "fuente": n.get("fuente") or "", "imagen": n.get("imagen_url") or "", "fecha": fecha,
                       "categoria": "campo", "localidad_medio": n.get("localidad_medio") or ""})
    log(f"   reels de prueba: {len(salida)} notas ({len(agro)} de las fuentes de agro)")
    return salida


def bonus(ahora: datetime):
    """La función que suma lo aprendido a cada candidata, o None sin modelo."""
    from aprendiz import agro as AA
    if AA.modelo() is None:
        return None
    dia = ahora.date().isoformat()
    return lambda nota: AA.bonus(nota, dia)


def pasada(publicar: bool, horario: datetime, log=print, carpeta=None, ahora: datetime = None, **kw):
    from agro import virales as V
    return V.pasada(publicar=publicar, horario=horario, log=log, carpeta=carpeta, ahora=ahora, modo="prueba", **kw)
