# -*- coding: utf-8 -*-
"""Los policiales se juntan a las 23:30 y se leen AL OTRO DÍA (31/12/2026, pedido del editor: «que scrappees las noticias
de ese día para que se vean al otro»). Un «hoy» o un «esta madrugada» pasaría a decir otro día: acá se cambia por el
nombre del día («este martes», «en la madrugada del martes»), y se frena la alerta del tiempo que ya venció.
POL_DIA_NOMBRE=0 lo apaga.
"""
from __future__ import annotations

import os
import re
from datetime import date, datetime, timedelta, timezone

TZ_AR = timezone(timedelta(hours=-3))
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
_D = r"(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)"
# Lo que está entre comillas lo dijo alguien: no se toca.
_CITA = re.compile(r"(«[^»]*»|“[^”]*”|\"[^\"]*\")")


def activo() -> bool:
    return (os.environ.get("POL_DIA_NOMBRE") or "1").strip() != "0"


def jornada(ahora: datetime = None) -> date:
    """El día de las noticias de esta corrida: pasada la medianoche sigue siendo el que terminó."""
    return ((ahora or datetime.now(TZ_AR)).astimezone(TZ_AR) - timedelta(hours=5)).date()


def dia_de(nota: dict, ahora: datetime = None) -> date:
    """El día en que el medio publicó la nota, en hora argentina."""
    from reels import frescura
    d = frescura.momento(nota.get("publicado"))
    return d.astimezone(TZ_AR).date() if d else jornada(ahora)


def _como(original: str, nuevo: str) -> str:
    return nuevo[:1].upper() + nuevo[1:] if original[:1].isupper() else nuevo


def _tramo(t: str, dia: date) -> str:
    hoy, ayer = DIAS[dia.weekday()], DIAS[(dia - timedelta(days=1)).weekday()]

    def parte(m):
        prep, momento, sigue = m.group(1), m.group(2).lower(), m.group(3) or ""
        return _como(m.group(0), f"{(prep or 'en').lower()} la {momento}" + (sigue or f" del {hoy}"))
    t = re.sub(rf"\b(?:(en|durante|de|por|desde|hasta|para)\s+)?esta\s+(mañana|tarde|noche|madrugada)\b(\s+(?:del?|de este)\s+{_D}\b)?",
               parte, t, flags=re.I)
    t = re.sub(r"\b(?:(durante|desde|hasta|para)\s+)?este mediod[ií]a\b(?! (?:del?|de este) )", lambda m: _como(
        m.group(0), f"{m.group(1).lower() + ' el' if m.group(1) else 'al'} mediodía del {hoy}"), t, flags=re.I)
    t = re.sub(rf"\bhoy,?\s+({_D})\b", lambda m: _como(m.group(0), f"este {m.group(1).lower()}"), t, flags=re.I)
    t = re.sub(r"\bde hoy\b(?! en)", f"del {hoy}", t)
    t = re.sub(r"\b(para|desde) hoy\b", rf"\1 el {hoy}", t)
    t = re.sub(r"(?<!hasta )(?<!por )\bhoy\b(?! en d[ií]a| por hoy)(?: mismo\b)?", lambda m: _como(m.group(0), f"este {hoy}"),
               t, flags=re.I)
    t = re.sub(rf"\bayer,?\s+({_D})\b", lambda m: _como(m.group(0), f"el {m.group(1).lower()}"), t, flags=re.I)
    t = re.sub(r"\bde ayer\b", f"del {ayer}", t)
    t = re.sub(r"\bantes de anoche\b|\banteanoche\b|\banteayer\b", lambda m: m.group(0).replace("ayer", "\0"), t)
    t = re.sub(r"\bayer\b", lambda m: _como(m.group(0), f"el {ayer}"), t, flags=re.I).replace("\0", "ayer")
    t = re.sub(r"\bde anoche\b", f"de la noche del {ayer}", t)
    return re.sub(r"(?<!antes de )\banoche\b", lambda m: _como(m.group(0), f"el {ayer} a la noche"), t, flags=re.I)


MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
         "diciembre")


def _almanaque(t: str, dia: date) -> str:
    """«lunes 30 de diciembre» cuando el 30 fue miércoles: manda el número (31/12/2026, una nota de Salto)."""
    def cambio(m):
        mes = MESES.index(m.group(4).lower().replace("setiembre", "septiembre")) + 1
        anios = [int(m.group(5))] if m.group(5) else [dia.year - 1, dia.year, dia.year + 1]
        try:
            f = min((date(a, mes, int(m.group(3))) for a in anios), key=lambda x: abs((x - dia).days))
        except ValueError:
            return m.group(0)
        return _como(m.group(1), DIAS[f.weekday()]) + m.group(0)[len(m.group(1)):]
    return re.sub(rf"\b({_D})(,?\s+)(\d{{1,2}})\s+de\s+({'|'.join(MESES)}|setiembre)\b(?:\s+del?\s+(20\d\d))?", cambio, t, flags=re.I)


def con_nombre(texto: str, dia: date) -> str:
    """El texto con «hoy», «ayer», «anoche» y «esta mañana/tarde/noche/madrugada» cambiados por el nombre del día."""
    return "".join(x if _CITA.fullmatch(x) else _almanaque(_tramo(x, dia), dia) for x in _CITA.split(str(texto or "")))


CAMPOS = ("titular", "portada", "bajada", "pie", "descripcion", "titulo_web", "nota_web")


def aplicar(guion: dict, nota: dict, ahora: datetime = None) -> dict:
    if not activo():
        return guion
    dia = dia_de(nota, ahora)
    g = dict(guion)
    for k in CAMPOS:
        if isinstance(g.get(k), str):
            g[k] = con_nombre(g[k], dia)
    if g.get("datos_clave"):
        g["datos_clave"] = [con_nombre(x, dia) for x in g["datos_clave"]]
    if g.get("laminas"):
        g["laminas"] = [dict(l, titulo=con_nombre(l.get("titulo"), dia), texto=con_nombre(l.get("texto"), dia))
                        for l in g["laminas"]]
    return g


def pedido(nota: dict, ahora: datetime = None) -> str:
    """La línea del material que le explica a la IA qué día es la noticia."""
    if not activo():
        return ""
    d = dia_de(nota, ahora)
    antes = [d - timedelta(days=i) for i in (1, 2)]
    return (f"\nDía de la noticia: {DIAS[d.weekday()]} {d:%d/%m/%Y} (el día anterior fue {DIAS[antes[0].weekday()]} "
            f"{antes[0]:%d/%m} y el otro, {DIAS[antes[1].weekday()]} {antes[1]:%d/%m}). Si el material no dice qué día pasó, NO "
            f"pongas ninguno. El texto se va a leer AL DÍA SIGUIENTE: no escribas «hoy», "
            f"«ayer», «anoche», «mañana», «este mediodía» ni «esta mañana/tarde/noche/madrugada»; nombrá el día («este {DIAS[d.weekday()]}», "
            f"«en la madrugada del {DIAS[d.weekday()]}»)")


_ALERTA = re.compile(r"\b(alertas?|aviso|advertencia|pron[oó]stic\w+)\b", re.I)
_DANO = re.compile(r"\b(evacuad\w+|heridos?|ca[ií]d[oa]s?|cay[oó]|cayeron|da[ñn]os?|destroz\w+|inundad\w+|vol[oó]|volaron|cortes?|"
                   r"dej[oó]|sin luz|anegad\w+|tras el|milímetros)\b", re.I)
_SIGUE = re.compile(r"(?<!la )(?<!esta )(?<!de )\bmañana\b|\b(?:24|48|72) horas\b|pr[oó]ximos d[ií]as|toda la semana", re.I)


def alerta_vencida(guion: dict, material: str = "", ahora: datetime = None) -> str:
    """El motivo si es una alerta del tiempo que al otro día ya no corre; "" si sigue vigente, si cuenta los daños de un
    temporal o si no es una alerta. Ante la duda (no nombra el día siguiente) no sale: avisar tarde es peor."""
    from reels import escala
    titular = guion.get("titular") or ""
    if not activo() or escala.subcategoria(titular) != "clima" or not _ALERTA.search(titular) or _DANO.search(titular):
        return ""
    sigue = jornada(ahora) + timedelta(days=1)
    texto = f"{titular} {guion.get('bajada') or ''} {guion.get('nota_web') or ''} {material}"
    nombre = DIAS[sigue.weekday()].replace("é", "[eé]").replace("á", "[aá]")
    if re.search(rf"\b{nombre}\b|\b0?{sigue.day}(?:/| de )", texto, re.I) or _SIGUE.search(texto):
        return ""
    if sigue.weekday() >= 5 and re.search(r"fin de semana", texto, re.I):
        return ""
    return "alerta del tiempo vencida: se leería al otro día y la nota no dice que siga"
