# -*- coding: utf-8 -*-
"""La AGENDA del día de @diarioyradioagro: qué sale y a qué hora.

Pedido del editor (19/10/2026): «6 corridas por día (7, 10, 13, 16, 18 y 21 h); en cada una se scrapean
todas las fuentes, se arma y se publica: 1 reel y 1 carrusel intercalados, con 1 h entre posteo y
posteo». Las historias siguen en sus horarios de siempre (07:00, 14:00 y 19:00), dentro de la corrida que
las contiene:

    corrida 07   07:00 historias «El campo hoy» + reel     08:00 carrusel
    corrida 10   10:00 reel                                 11:00 carrusel
    corrida 13   13:00 reel                                 14:00 carrusel + historias del mediodía
    corrida 16   16:00 reel                                 17:00 carrusel
    corrida 18   18:00 reel                                 19:00 carrusel + historias «Así cerró el mercado»
    corrida 21   21:00 reel                                 22:00 carrusel

= 6 reels + 6 carruseles + 3 tandas de historias por día, reel y carrusel alternados todo el día.

20/10/2026 (pedido del editor: «en cada corrida necesito 5 reels publicados cada 20 minutos, y cada reel
tiene que provenir de una web distinta; en total deberían ser 30 reels por día»): cada corrida publica
POR_CORRIDA reels (5), uno cada INTERVALO_MIN (20), sin carruseles; las historias, igual que antes:

    corrida 07   07:00 historias + reel · 07:20 · 07:40 · 08:00 · 08:20
    corrida 10   10:00 · 10:20 · 10:40 · 11:00 · 11:20
    corrida 13   13:00 · 13:20 · 13:40 · 14:00 (+ historias del mediodía) · 14:20
    corrida 16   16:00 · 16:20 · 16:40 · 17:00 · 17:20
    corrida 18   18:00 · 18:20 · 18:40 · 19:00 (+ historias «Así cerró el mercado») · 19:20
    corrida 21   21:00 · 21:20 · 21:40 · 22:00 · 22:20

= 30 reels + 3 tandas de historias. Cada reel de la corrida viene de un sitio distinto (agro/pasada.py).
AGRO_POR_CORRIDA y AGRO_INTERVALO_MIN los cambian; AGRO_AGENDA sigue pisando todo.

06/11/2026 (propuesta aceptada por el editor tras mirar las métricas): de 30 a 9 noticias por día, más el
posteo de datos de las 05 = 10. Con 25 posteos diarios, el reel típico llegaba a 76 personas y en 6 de 6
corridas lo de la segunda hora rendía menos. Mismas 6 corridas, así que cron-job.org no cambia:

    07:00 · 10:00 y 11:30 · 13:00 y 14:30 · 16:00 · 18:00 y 19:30 · 21:00

AGRO_POR_CORRIDA=5 + AGRO_INTERVALO_MIN=20 vuelve a lo anterior.

Cada corrida es UNA corrida en la nube (cron-job.org a la hora exacta, con un respaldo 20 min después)
que publica lo suyo y espera hasta el horario siguiente (agro/pasada.py, correr_corrida). Entre dos
posteos del feed de la misma corrida hay siempre intervalo_min(): si el primero salió tarde, el segundo
también se corre. La memoria (estado/agro.json) frena al respaldo: lo que ya salió no se repite.

25/11/2026 — LA GRILLA DEL DÍA (pedido del editor: «tratá de tener un buen margen óptimo de tiempo entre cada posteo en
la totalidad del día»). Con los virales ya como reels comunes (al feed), un día de agro son 26 posteos: 12 noticias,
11 virales, «El campo hoy», el reel de la zona y el de la Provincia (o el perfil, martes y viernes). Antes salían
amontonados (14:21, 14:35 y 14:41) y con huecos de más de una hora. Ahora van en GRILLA_DIA, uno cada 35-40 minutos de
07:00 a 22:50, noticia y viral alternados; cada corrida lleva 2 o 3 (así nunca espera más de 80 minutos y no la corta
la máquina), y los que tienen su propio workflow caen en los huecos que les deja la grilla:

    07:00 noticia   07:40 viral                                       corrida 07:00
    08:15 El campo hoy   08:55 noticia   09:30 viral                  corrida 08:15
    10:10 noticia   10:50 viral   (11:00 historia)                    corrida 10:10
    11:25 reel de la zona (agro_zona.yml)
    12:05 noticia                                                     corrida 12:05
    12:40 reel de la Provincia (agro_pba.yml) · mar y vie: perfil productivo (agro_perfil.yml)
    13:20 viral                                                       (corrida 12:05)
    14:00 noticia   14:35 viral   15:15 noticia                       corrida 14:00
    15:50 viral   16:30 noticia   17:10 viral                         corrida 15:50
    17:45 noticia   18:25 viral   19:00 noticia                       corrida 17:45
    19:40 viral   20:20 noticia   20:55 viral                         corrida 19:40
    21:35 noticia   22:10 viral   22:50 noticia                       corrida 21:35

Las noticias siguen alternando reel y carrusel y respetan las franjas (4 de mañana, 4 de tarde, 4 de noche). El vigía
del tiempo sale cuando hay algo y espera a que pasen 20 minutos del último posteo (agro/publicar.esperar_margen).
AGRO_GRILLA_DIA=0 vuelve a lo de antes (corridas de 2 noticias cada 90 minutos y virales en tandas).

Se cambia sin tocar código con las variables del repo AGRO_AGENDA («07:00 historias, 07:00 reel, …») y
AGRO_CORRIDAS («07:00,10:00,…»).
"""
import os
from datetime import datetime, timedelta

HISTORIAS_DEFECTO = ((7, 0), (14, 0), (19, 0))
# 01/11/2026 («sacá las historias que venías cargando y cargá como historia los reels que subís»): las tandas
# de historias de DATOS (granos, dólar, clima…) quedan APAGADAS; cada reel sale como historia
# (agro/publicar.py, AGRO_REEL_HISTORIA). AGRO_HISTORIAS_DATOS=1 las vuelve a la agenda.


def historias_datos() -> bool:
    return (os.environ.get("AGRO_HISTORIAS_DATOS") or "0").strip() == "1"

CORRIDAS_DEFECTO = "07:00,10:00,13:00,16:00,18:00,21:00"
# 25/11/2026: la grilla del día (ver arriba). «noticia» = reel o carrusel, alternados.
# 28/11/2026 (métricas 14-27/11: la franja de 18 a 21 h es la que más rinde; las 15 h, de las peores): sale nada a las
# 15 y la noche va más cargada (7 posteos entre las 18 y las 21 en vez de 5), cada 25-35 minutos. Mismas corridas.
# 10/12/2026 (análisis de @diarioyradioagro del 14/11 al 8/12, 573 posteos): pasar de 14 a 18,5 posteos por día no
# sumó vistas (la mediana por posteo bajó de 256 a 229 y las vistas por día también); lo que sobraba eran noticias de
# ganadería, granos y mercados (120-195 vistas). De 12 noticias y 10 virales a 7 y 7, uno por corrida y bien
# separados: con la zona (2), la Provincia y el informe, unos 18 posteos en el feed. El campo hoy (08:15) sigue en la
# grilla pero en Instagram va como historia (agro/reel_datos.ig_feed).
GRILLA_DIA = ("07:00 noticia, 07:40 viral, 08:15 reel_datos, 10:10 noticia, 10:50 viral, "
              "12:05 noticia, 13:20 viral, 14:00 noticia, 16:20 viral, "
              "17:45 noticia, 18:25 viral, 19:40 noticia, 20:40 viral, 21:35 noticia, 22:10 viral")
# 28/11/2026 (el editor: «1 informe por día en diarioyradioagro, en un horario óptimo entre las 18 y las 21»): el viral
# de las 20:05 se fue; a esa hora sale el reel del informe del día (informes/monitor.py, workflow informes.yml).
CORRIDAS_GRILLA = "07:00,10:10,12:05,14:00,15:50,17:45,19:40,21:35"
REEL_DATOS_GRILLA = "08:15"
PARTICIPA_GRILLA = "11:00,14:00,19:00,21:45"
INTERVALO_GRILLA = 22        # si un posteo salió tarde, el siguiente de la corrida espera al menos esto (28/11: 30→22)


def grilla_dia() -> bool:
    return (os.environ.get("AGRO_GRILLA_DIA") or "1").strip() != "0"


def _grilla(tipo: str) -> list:
    """[(hora, minuto)] de la grilla del día para ese tipo («noticia», «viral», «reel_datos»)."""
    salida = []
    for parte in GRILLA_DIA.split(","):
        hora, _, t = parte.strip().partition(" ")
        if t == tipo:
            h, _, m = hora.partition(":")
            salida.append((int(h), int(m)))
    return salida


def horas_virales_grilla() -> list:
    return _grilla("viral")
# 20/11/2026 (pedido del editor: «aumentá la cantidad de reels y carruseles por día»): las 6 corridas publican 2, de
# 9 a 12 noticias por día: 07:00 y 08:30 · 10:00 y 11:30 · 13:00 y 14:30 · 16:00 y 17:30 · 18:00 y 19:30 · 21:00 y
# 22:30. Más los de datos (08:00 datos, 11:10 zona, vigía del tiempo, perfil mar/vie). Antes: ((10, 0), (13, 0), (18, 0)).
CON_DOS_POSTEOS = ((7, 0), (10, 0), (13, 0), (16, 0), (18, 0), (21, 0))
INTERVALO_MIN = 90           # entre un posteo y el siguiente de la misma corrida
TIPOS = ("reel", "carrusel", "historias", "reel_datos", "participa", "viral", "prueba")
# 23/10/2026: el REEL DE DATOS de cada mañana (agro/reel_datos.py), con su propia corrida. AGRO_REEL_DATOS
# cambia la hora; "0" lo apaga.
# 06/11/2026: a las 08:00 (a las 5 casi no hay nadie conectado). Hay que mover también la tarea 8709629 de cron-job.org.
REEL_DATOS_DEFECTO = "08:00"
# Lo que no va al feed: no cuenta para los 90 minutos entre posteos.
FUERA_DEL_FEED = ("historias", "participa", "viral", "prueba")   # «prueba»: reel de PRUEBA (agro/prueba.py)
# 06/11/2026: la historia que invita a participar (agro/participa.py). AGRO_PARTICIPA: otras horas, o "0" la apaga.
# 07/11/2026 («más historias interactivas por día»): 4, cada una para un oficio. Todas caen en una corrida que ya
# está esperando su segundo posteo, salvo la de las 21:30, que estira media hora la de las 21.
PARTICIPA_DEFECTO = "11:00,14:00,19:00,21:30"
TOLERANCIA_MIN = 40          # una corrida que arranca hasta 40 min tarde es la de ese horario
ANTES_MIN = 5                # y hasta 5 min antes (el reloj de cron-job.org y el de GitHub)
BLOQUES = ("manana", "mediodia", "cierre")


def _entero(nombre: str, defecto: int) -> int:
    try:
        return max(1, int((os.environ.get(nombre) or "").strip()))
    except ValueError:
        return defecto


def por_corrida(inicio: tuple = None) -> int:
    """Cuántos posteos publica la corrida que arranca en `inicio` (hora, minuto). AGRO_POR_CORRIDA vale para todas."""
    return _entero("AGRO_POR_CORRIDA", 2 if inicio in CON_DOS_POSTEOS else 1)


def intervalo_min() -> int:
    """Entre dos posteos del feed de la misma corrida (si el primero salió tarde, el segundo también se corre)."""
    return _entero("AGRO_INTERVALO_MIN", INTERVALO_GRILLA if grilla_dia() else INTERVALO_MIN)


def cuenta_para_el_margen(tipo: str) -> bool:
    """¿Este posteo va al feed (y cuenta para el intervalo entre posteos)? Las historias no; desde el 25/11/2026 los
    virales sí (salen como reels comunes)."""
    if tipo in ("historias", "participa", "prueba"):      # 14/12/2026: los reels de prueba no van al feed
        return False
    return tipo != "viral" or grilla_dia()


def horas_participa() -> list:
    """[(hora, minuto), …] de las historias para participar, ordenadas. AGRO_PARTICIPA="0" las apaga."""
    crudo = (os.environ.get("AGRO_PARTICIPA") or (PARTICIPA_GRILLA if grilla_dia() else PARTICIPA_DEFECTO)).strip()
    if crudo.lower() in ("0", "no", "off"):
        return []
    salida = []
    for parte in crudo.split(","):
        h, _, m = parte.strip().partition(":")
        try:
            if 0 <= int(h) < 24 and 0 <= int(m or 0) < 60:
                salida.append((int(h), int(m or 0)))
        except ValueError:
            continue
    return sorted(set(salida))


def agenda_texto_defecto() -> str:
    """Por cada corrida, por_corrida() reels cada intervalo_min(), sin pasarse de la corrida siguiente;
    más las historias de siempre."""
    inicios = [h * 60 + m for h, m in corridas_noticias()]
    partes = [f"{h:02d}:{m:02d} historias" for h, m in HISTORIAS_DEFECTO] if historias_datos() else []
    if grilla_dia() and not os.environ.get("AGRO_CORRIDAS"):
        datos = hora_reel_datos()
        if datos:
            partes.append(f"{datos[0]:02d}:{datos[1]:02d} reel_datos")
        partes += [f"{h:02d}:{m:02d} participa" for h, m in horas_participa()]
        from agro import virales as VI
        partes += [f"{h:02d}:{m:02d} viral" for h, m in VI.horas_virales()]
        partes += _prueba()
        noticias = [h * 60 + m for h, m in _grilla("noticia")]
        partes += [f"{t // 60:02d}:{t % 60:02d} {tipo}" for t, tipo in tipos_intercalados(
            noticias, datos[0] * 60 + datos[1] if datos else None)]
        return ", ".join(partes)
    datos = hora_reel_datos()
    if datos:
        partes.append(f"{datos[0]:02d}:{datos[1]:02d} reel_datos")
    partes += [f"{h:02d}:{m:02d} participa" for h, m in horas_participa()]
    from agro import virales as VI
    partes += [f"{h:02d}:{m:02d} viral" for h, m in VI.horas_virales()]
    noticias = []
    for i, ini in enumerate(inicios):
        fin = inicios[i + 1] if i + 1 < len(inicios) else 24 * 60
        noticias += [t for t in (ini + k * intervalo_min() for k in range(por_corrida((ini // 60, ini % 60))))
                     if t < fin]
    partes += [f"{t // 60:02d}:{t % 60:02d} {tipo}" for t, tipo in tipos_intercalados(
        noticias, datos[0] * 60 + datos[1] if datos else None)]
    return ", ".join(partes)


def _prueba() -> list:
    """14/12/2026: los 11 reels de prueba del día (agro/prueba.py)."""
    try:
        from agro import prueba as PR
        return [f"{h:02d}:{m:02d} prueba" for h, m in PR.horas_agenda()]
    except Exception:  # noqa: BLE001 — la agenda de siempre no se cae por los de prueba
        return []


def grilla() -> bool:
    """16/11/2026 (pedido del editor: «un ecosistema de publicaciones lo más intercalado posible: un reel, un carrusel»):
    los turnos de noticias se alternan reel / carrusel en todo el día, contando el posteo de datos de las 08 (es un
    carrusel). El turno de reel siempre es reel: con el video de la nota, el reel del clima o un video ilustrativo
    (agro/pasada.py). AGRO_GRILLA=0 vuelve a lo de antes: todos «reel», y sin video salía carrusel."""
    return (os.environ.get("AGRO_GRILLA") or "1").strip() != "0"


def tipos_intercalados(minutos: list, datos: int = None) -> list:
    """[(minuto del día, «reel» | «carrusel»)]: arranca con reel y alterna con el posteo anterior del feed."""
    if not grilla():
        return [(t, "reel") for t in sorted(minutos)]
    salida, anterior = [], None
    for t in sorted(set(minutos) | ({datos} if datos is not None else set())):
        if t == datos and t not in minutos:
            anterior = "carrusel"
            continue
        tipo = "carrusel" if anterior == "reel" else "reel"
        salida.append((t, tipo))
        anterior = tipo
    return salida


def agenda() -> list:
    """[(hora, minuto, tipo), …] ordenada. Lo que no se entiende se saltea."""
    salida = []
    for parte in (os.environ.get("AGRO_AGENDA") or agenda_texto_defecto()).split(","):
        bits = parte.split()
        if len(bits) != 2 or bits[1].lower() not in TIPOS:
            continue
        h, _, m = bits[0].partition(":")
        try:
            if 0 <= int(h) < 24 and 0 <= int(m or 0) < 60:
                salida.append((int(h), int(m or 0), bits[1].lower()))
        except ValueError:
            continue
    return sorted(set(salida)) or agenda_defecto()


def agenda_defecto() -> list:
    viejo = os.environ.pop("AGRO_AGENDA", None)
    try:
        return agenda()
    finally:
        if viejo is not None:
            os.environ["AGRO_AGENDA"] = viejo


def hora_reel_datos():
    """(hora, minuto) del reel de datos, o None si está apagado (AGRO_REEL_DATOS="0")."""
    crudo = (os.environ.get("AGRO_REEL_DATOS") or (REEL_DATOS_GRILLA if grilla_dia() else REEL_DATOS_DEFECTO)).strip()
    if crudo.lower() in ("0", "no", "off"):
        return None
    h, _, m = crudo.partition(":")
    try:
        if 0 <= int(h) < 24 and 0 <= int(m or 0) < 60:
            return int(h), int(m or 0)
    except ValueError:
        pass
    return 8, 0


def corridas() -> list:
    """Las corridas del día: las de noticias y, si está prendido, la del reel de datos."""
    datos = hora_reel_datos()
    return sorted(set(corridas_noticias() + ([datos] if datos else [])))


def corridas_noticias() -> list:
    """[(hora, minuto), …] de AGRO_CORRIDAS, ordenadas. Lo que no se entiende se saltea."""
    salida = []
    for parte in (os.environ.get("AGRO_CORRIDAS") or (CORRIDAS_GRILLA if grilla_dia() else CORRIDAS_DEFECTO)).split(","):
        h, _, m = parte.strip().partition(":")
        try:
            if 0 <= int(h) < 24 and 0 <= int(m or 0) < 60:
                salida.append((int(h), int(m or 0)))
        except ValueError:
            continue
    return sorted(set(salida)) or [(7, 0), (10, 0), (13, 0), (16, 0), (18, 0), (21, 0)]


def inicio_corrida(horario: datetime):
    """El inicio de la corrida a la que pertenece `horario` (la última que arrancó ese día), o None."""
    previos = [horario.replace(hour=h, minute=m, second=0, microsecond=0) for h, m in corridas()]
    previos = [t for t in previos if t <= horario]
    return previos[-1] if previos else None


def _orden(item):
    """Mismo horario: primero las historias (no son del feed), después el reel o el carrusel."""
    t, tipo = item
    return t, tipo not in FUERA_DEL_FEED


def corrida(ahora: datetime):
    """(inicio, en_horario, turnos): la corrida que corresponde a `ahora` y lo que publica, en orden:
    [(horario, tipo), …] = los horarios de la agenda desde su inicio hasta el de la corrida siguiente.
    Fuera de horario: la próxima corrida, con en_horario False."""
    inicios = [ahora.replace(hour=h, minute=m, second=0, microsecond=0) for h, m in corridas()]
    elegido, en_horario = None, False
    for t in inicios:
        if t - timedelta(minutes=ANTES_MIN) <= ahora <= t + timedelta(minutes=TOLERANCIA_MIN):
            elegido, en_horario = t, True
            break
    if elegido is None:
        futuros = [t for t in inicios if t > ahora]
        elegido = futuros[0] if futuros else inicios[0] + timedelta(days=1)
    dia = elegido.replace(hour=0, minute=0)
    del_dia = [dia.replace(hour=h, minute=m) for h, m in corridas()]
    siguiente = next((t for t in del_dia if t > elegido), dia + timedelta(days=1))
    turnos = sorted(((dia.replace(hour=h, minute=m), tipo) for h, m, tipo in agenda()
                     if elegido <= dia.replace(hour=h, minute=m) < siguiente), key=_orden)
    return elegido, en_horario, turnos


def turno(ahora: datetime):
    """(horario, tipo) de la corrida que corresponde a `ahora`, o (próximo horario, tipo, ) con
    `en_horario` False. Devuelve (datetime, tipo, en_horario)."""
    hoy = [(ahora.replace(hour=h, minute=m, second=0, microsecond=0), t) for h, m, t in agenda()]
    for t, tipo in hoy:
        if t - timedelta(minutes=ANTES_MIN) <= ahora <= t + timedelta(minutes=TOLERANCIA_MIN):
            return t, tipo, True
    futuros = [(t, tipo) for t, tipo in hoy if t > ahora]
    t, tipo = futuros[0] if futuros else (hoy[0][0] + timedelta(days=1), hoy[0][1])
    return t, tipo, False


def bloque(horario: datetime) -> str:
    """«manana», «mediodia» o «cierre»: cuál de las tandas de historias del día es la de `horario`."""
    horas = sorted((h, m) for h, m, t in agenda() if t == "historias")
    try:
        i = horas.index((horario.hour, horario.minute))
    except ValueError:
        i = 0 if horario.hour < 11 else 1 if horario.hour < 17 else 2
    return BLOQUES[min(i, len(BLOQUES) - 1)]


def cuantos(tipo: str) -> int:
    return sum(1 for *_, t in agenda() if t == tipo)


def es_primer_carrusel_del_sabado(horario: datetime) -> bool:
    """El carrusel de datos «Los números de la semana» sale en el primer horario de carrusel del sábado."""
    if horario.weekday() != 5:
        return False
    # 16/11/2026: con la grilla intercalada vuelve a haber carruseles en la agenda; «Los números de la semana» no
    # salía desde el 20/10 y no se prende solo: AGRO_NUMEROS_SEMANA=1.
    if grilla() and (os.environ.get("AGRO_NUMEROS_SEMANA") or "0").strip() != "1":
        return False
    carr = sorted((h, m) for h, m, t in agenda() if t == "carrusel")
    return bool(carr) and (horario.hour, horario.minute) == carr[0]
