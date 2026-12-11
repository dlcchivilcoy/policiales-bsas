# -*- coding: utf-8 -*-
"""Las cuentas del vigía, sin red: comparar lo publicado con lo normal de cada cuenta.

Lo «normal» no está escrito a mano: es la MEDIANA de los mismos días de las semanas anteriores
(lun-vie contra lun-vie de las últimas 2 semanas; sáb/dom contra los findes de las últimas 4).
Así, cuando se cambia una grilla, el vigía se acomoda solo en unos días y no hay que tocarlo.

Umbrales calibrados el 11/12/2026 contra 4 semanas reales (13/11 → 10/12) de las cuatro cuentas:
con estos números ninguno de esos días habría disparado un aviso (ver tools/test_vigia.py).
"""
import statistics
from dataclasses import dataclass
from datetime import date, datetime, timedelta

FRANJAS = [(0, 6, "madrugada"), (6, 12, "mañana"), (12, 18, "tarde"), (18, 24, "noche")]

# Día completo: por debajo de esta fracción de lo normal se avisa; por debajo de la otra, es falla.
TOTAL_AVISO = 0.65
TOTAL_FALLA = 0.40
# Franja de 6 horas: si lo normal son 4 o más y no salió nada, falla. Si salió menos de un tercio, aviso.
FRANJA_MIN_PARA_FALLA = 4
FRANJA_AVISO = 0.35
FRANJA_MIN_PARA_AVISO = 6
# Corridas de GitHub: solo se miran los flujos que corren seguido (si lo normal es 4+ por día).
CORRIDAS_MIN = 4
FALLAS_CORRIDAS_AVISO = 3
# Vencimientos: se avisa desde 15 días antes, una vez por semana, y todos los días la última semana.
VENCE_AVISO_DIAS = 15
VENCE_FALLA_DIAS = 7


@dataclass
class Hallazgo:
    nivel: str      # "FALLA" (hay que hacer algo hoy) o "AVISO" (mirarlo)
    tema: str       # cuenta o sistema
    texto: str

    def linea(self) -> str:
        return f"[{self.nivel}] {self.tema}: {self.texto}"


def tipo_dia(d: date) -> str:
    return "finde" if d.weekday() >= 5 else "semana"


def franja(hora: int) -> str:
    return next(n for a, b, n in FRANJAS if a <= hora < b)


def dias_de_referencia(dia: date) -> list[date]:
    """Los días contra los que se compara `dia`: mismo tipo, antes de él."""
    if tipo_dia(dia) == "semana":
        rango = [dia - timedelta(days=i) for i in range(1, 15)]
    else:
        rango = [dia - timedelta(days=i) for i in range(1, 29)]
    return [d for d in rango if tipo_dia(d) == tipo_dia(dia)]


def contar(fechas: list[datetime], tz) -> dict:
    """{fecha: {'total': n, 'madrugada': n, ...}} en hora argentina."""
    out: dict = {}
    for f in fechas:
        t = f.astimezone(tz)
        c = out.setdefault(t.date(), {"total": 0, **{n: 0 for *_, n in FRANJAS}})
        c["total"] += 1
        c[franja(t.hour)] += 1
    return out


def _mediana(valores: list[int]) -> float:
    return statistics.median(valores) if valores else 0.0


def revisar_cuenta(nombre: str, conteo: dict, dia: date, franjas: list[str], con_total: bool,
                   desde_dato: date | None = None) -> list[Hallazgo]:
    """Compara `dia` con su referencia. `franjas` = las que ya terminaron y se revisan ahora.

    `desde_dato`: primer día con datos completos (lo anterior no cuenta como «0», cuenta como
    «no sé»). Sin al menos 2 días de referencia no se opina."""
    ref = [d for d in dias_de_referencia(dia) if desde_dato is None or d >= desde_dato]
    if len(ref) < 2:
        return []
    hoy = conteo.get(dia, {})
    out = []
    for fr in franjas:
        normal = _mediana([conteo.get(d, {}).get(fr, 0) for d in ref])
        n = hoy.get(fr, 0)
        if normal >= FRANJA_MIN_PARA_FALLA and n == 0:
            out.append(Hallazgo("FALLA", nombre, f"no salió nada a la {fr} (lo normal son {normal:g})"))
        elif normal >= FRANJA_MIN_PARA_AVISO and n < normal * FRANJA_AVISO:
            out.append(Hallazgo("AVISO", nombre, f"a la {fr} salieron {n} y lo normal son {normal:g}"))
    if con_total:
        normal = _mediana([conteo.get(d, {}).get("total", 0) for d in ref])
        n = hoy.get("total", 0)
        if normal >= 3 and n < normal * TOTAL_FALLA:
            out.append(Hallazgo("FALLA", nombre, f"en todo el día salieron {n} y lo normal son {normal:g}"))
        elif normal >= 3 and n < normal * TOTAL_AVISO:
            out.append(Hallazgo("AVISO", nombre, f"en todo el día salieron {n} y lo normal son {normal:g}"))
    return out


def revisar_historias(nombre: str, historial: dict, dia: date, n: int) -> list[Hallazgo]:
    """Historias: Instagram solo muestra las de las últimas 24 h, así que la referencia es lo que
    el mismo vigía fue anotando cada noche en `historial` ({'2026-12-10': 19, ...})."""
    ref = [historial[d.isoformat()] for d in dias_de_referencia(dia) if d.isoformat() in historial]
    if len(ref) < 3:
        return []
    normal = _mediana(ref)
    if normal >= 3 and n == 0:
        return [Hallazgo("FALLA", nombre, f"no hay ninguna historia en las últimas 24 h (lo normal son {normal:g})")]
    if normal >= 4 and n < normal * TOTAL_FALLA:
        return [Hallazgo("AVISO", nombre, f"hay {n} historias en las últimas 24 h y lo normal son {normal:g}")]
    return []


def revisar_corridas(repo: str, corridas: list[dict], dia: date, tz) -> list[Hallazgo]:
    """Flujos que dejaron de correr (cron-job.org o el Apps Script caídos) y flujos que fallan seguido."""
    por: dict = {}
    for c in corridas:
        d = c["cuando"].astimezone(tz).date()
        x = por.setdefault(c["flujo"], {}).setdefault(d, {"n": 0, "fallas": 0})
        x["n"] += 1
        x["fallas"] += c["resultado"] == "failure"
    ref = dias_de_referencia(dia)
    out = []
    for flujo, dias in sorted(por.items()):
        normal = _mediana([dias.get(d, {}).get("n", 0) for d in ref])
        hoy = dias.get(dia, {"n": 0, "fallas": 0})
        if normal >= CORRIDAS_MIN and hoy["n"] < normal * TOTAL_FALLA:
            out.append(Hallazgo("FALLA", f"GitHub {repo}", f"«{flujo}» corrió {hoy['n']} veces y lo normal son "
                                f"{normal:g}: puede ser cron-job.org o el disparador que lo llama"))
        if hoy["fallas"] >= FALLAS_CORRIDAS_AVISO:
            out.append(Hallazgo("AVISO", f"GitHub {repo}", f"«{flujo}» falló {hoy['fallas']} veces"))
    return out


def revisar_vencimiento(nombre: str, vence: datetime | None, ahora: datetime, ultimo_aviso: str | None) -> Hallazgo | None:
    """Aviso de vencimiento, sin repetirlo todos los días hasta la última semana."""
    if vence is None:
        return None
    dias = (vence - ahora).total_seconds() / 86400
    if dias > VENCE_AVISO_DIAS:
        return None
    cuando = vence.astimezone(ahora.tzinfo).strftime("%d/%m/%Y")
    if dias <= 0:
        return Hallazgo("FALLA", nombre, f"VENCIÓ el {cuando}")
    if dias <= VENCE_FALLA_DIAS:
        return Hallazgo("FALLA", nombre, f"vence el {cuando} (faltan {int(dias) + 1} días)")
    if ultimo_aviso:
        try:
            if (ahora.date() - date.fromisoformat(ultimo_aviso)).days < 7:
                return None
        except ValueError:
            pass
    return Hallazgo("AVISO", nombre, f"vence el {cuando} (faltan {int(dias) + 1} días)")
