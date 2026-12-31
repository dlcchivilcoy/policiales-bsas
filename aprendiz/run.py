# -*- coding: utf-8 -*-
"""La corrida diaria del aprendiz: suma los reels nuevos, lee sus números, vuelve a aprender y (los lunes)
manda por mail lo que aprendió.

    python -m aprendiz.run                 # la del día (sin mail)
    python -m aprendiz.run --informe       # además arma el informe y lo manda por mail
    python -m aprendiz.run --informe --simular   # imprime el informe, no manda nada ni guarda

Escribe estado/aprendizaje.json (los reels y sus números), estado/aprendiz_modelo.json (lo aprendido, que leen
las corridas de reels de prueba) y estado/aprendiz_informe.md (el último informe).
"""
from __future__ import annotations

import argparse
import math
import os
import statistics
import sys
from datetime import datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import entorno  # noqa: E402
from aprendiz import datos as D  # noqa: E402
from aprendiz import decidir as DE  # noqa: E402
from aprendiz import modelo as M  # noqa: E402
from aprendiz import rasgos as R  # noqa: E402

INFORME = RAIZ / "estado" / "aprendiz_informe.md"
INFORME_AGRO = RAIZ / "estado" / "aprendiz_agro_informe.md"
VIRAL = 10_000


def _x(f: float) -> str:
    return f"×{f:.2f}"


def _fila_tabla(valor, factor, sd, n) -> str:
    seguro = "firme" if sd < 0.15 else "probable" if sd < 0.3 else "con dudas"
    return f"| {valor} | {_x(factor)} | {n} | {seguro} |"


def _seccion(modelo: dict, grupo: str, titulo: str, minimo_n: int = 3, tope: int = 12) -> list[str]:
    filas = M.tabla(modelo, grupo, minimo_n)
    if not filas:
        return []
    if len(filas) > tope:
        filas = filas[: tope // 2] + filas[-(tope // 2):]
    return [f"**{titulo}**", "", "| | rinde | reels | |", "|---|---|---|---|"] + [_fila_tabla(*f) for f in filas] + [""]


def seguidores_por_reel(base: dict) -> tuple[float | None, list]:
    """Meta no da los seguidores por reel: se estiman con los seguidores nuevos de cada día contra las vistas de
    los reels de ese día (pendiente de una recta). Devuelve (seguidores por cada 1.000 vistas, [(reel, estimado)])."""
    por_dia: dict = {}
    for f in base["reels"].values():
        v = M._vistas(f, "ig")
        if v is not None:
            por_dia.setdefault(f["cuando"][:10], []).append((f, v))
    pares = [(sum(v for _, v in por_dia[d]), s) for d, s in (base.get("seguidores") or {}).items()
             if d in por_dia and isinstance(s, (int, float))]
    if len(pares) < 10:
        return None, []
    xs, ys = [p[0] / 1000 for p in pares], [p[1] for p in pares]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    var = sum((x - mx) ** 2 for x in xs)
    if var <= 0:
        return None, []
    pend = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / var
    if pend <= 0:
        return pend, []
    reels = sorted(((f, v * pend / 1000) for d in por_dia.values() for f, v in d), key=lambda t: -t[1])
    return pend, reels[:5]


def informe(base: dict, modelos: dict, ahora: datetime) -> tuple[str, str]:
    ig, yt = modelos.get("ig"), modelos.get("yt")
    semana = (ahora - timedelta(days=7)).isoformat()
    recientes = [f for f in base["reels"].values() if f["cuando"] >= semana and M._vistas(f, "ig") is not None]
    top = sorted(recientes, key=lambda f: -M._vistas(f, "ig"))[:5]
    medidos = [f for f in base["reels"].values() if M._vistas(f, "ig") is not None]
    virales = sum(1 for f in medidos if M._vistas(f, "ig") >= VIRAL)
    L = [f"# Lo que aprendió el sistema de reels de prueba ({ahora:%d/%m/%Y})", ""]
    if not ig:
        L += [f"Todavía hay pocos reels medidos ({len(medidos)}; hacen falta {M.MIN_FILAS}). Sigue con las reglas de "
              "siempre."]
        return L[0].lstrip("# "), "\n".join(L)
    L += [f"Aprendió de **{ig['filas']} reels de Instagram** medidos a las 72 h ({virales} pasaron las {VIRAL:,} vistas; "
          f"mediana {ig['mediana_vistas']:,.0f})".replace(",", ".")
          + (f" y **{yt['filas']} Shorts** de YouTube" if yt else "") + ".",
          "«Rinde ×1,50» = a igualdad de todo lo demás, ese rasgo saca 50 % más vistas que un reel promedio. "
          "«Con dudas» = hay pocos reels y lo va a seguir probando.", ""]
    if top:
        L += ["## Los 5 mejores de la última semana", ""]
        for f in top:
            L.append(f"- **{M._vistas(f, 'ig'):,.0f} vistas** — {f['titular']} ({f['medio']}, {f.get('ciudad') or f['ambito']}, "
                     f"{', '.join(f['temas'])}, {R.hora_ar(f['cuando']):%d/%m %H:%M})".replace(",", ".", 1))
        L.append("")
    L += ["## Instagram", ""]
    L += _seccion(ig, "hora", "Horas de publicación", 1, 24)
    L += _seccion(ig, "tema", "Temas", 3, 16)
    L += _seccion(ig, "medio", "Medios (los 4 nacionales y los diarios de la zona)", 5, 14)
    L += _seccion(ig, "ciudad", "Ciudades", 3, 14)
    L += _seccion(ig, "ambito", "Ámbito del hecho", 3)
    L += _seccion(ig, "dia", "Día", 3)
    if yt:
        L += ["## YouTube (Shorts)", ""]
        L += _seccion(yt, "hora", "Horas de publicación", 1, 24)
        L += _seccion(yt, "tema", "Temas", 3, 16)
    pend, mejores = seguidores_por_reel(base)
    if pend:
        L += ["## Seguidores", "", f"Cada 1.000 vistas de los reels de prueba trajeron unos **{pend:.1f} seguidores** "
              "(estimado con los seguidores nuevos de cada día). Los que más trajeron:", ""]
        L += [f"- ~{s:.0f} — {f['titular']} ({f['medio']})" for f, s in mejores] + [""]
    hoy = ahora.date()
    plan = []
    # 31/12/2026: los de Instagram salen a hora fija (nacionales/noche.py; no se importa: acá no están sus librerías).
    fija = (os.environ.get("NAC_PRUEBA_NOCHE_UNICA") or "1").strip() != "0"
    if fija:
        plan.append("Instagram: 11 reels a hora fija, de 21:00 a 02:00, uno cada 30 minutos; el sistema elige cuáles")
    for grupo, n in () if fija else (("tarde", 3), ("policiales", 2)):
        hs = DE.horas_ig(grupo, datetime.combine(hoy, datetime.min.time(), R.TZ_AR), n, 25)
        if hs:
            plan.append(f"{grupo}: {', '.join(h.strftime('%H:%M') for h in hs)}")
    hs = DE.horas_yt(hoy, 5, 20)
    if hs:
        plan.append(f"Shorts: {', '.join(h.strftime('%H:%M') for h in hs)}")
    if plan:
        L += ["## Lo que va a hacer hoy (sorteo del día)", "", *[f"- {p}" for p in plan], ""]
    L += ["Cómo decide: en cada corrida sortea cada efecto cerca de lo medido y con la dispersión de su duda. Lo que "
          "anda bien sale casi siempre; lo poco probado a veces sale arriba y se prueba. Nunca saltea los filtros "
          "(video propio, control del video, competencia de Chivilcoy). APRENDIZ=0 lo apaga."]
    asunto = f"Lo que aprendió el sistema de reels de prueba ({ahora:%d/%m})"
    return asunto, "\n".join(L)


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--informe", action="store_true")
    p.add_argument("--simular", action="store_true", help="no guarda ni manda mail")
    p.add_argument("--sin-medir", action="store_true", help="no pide números a las redes (solo reaprende)")
    a = p.parse_args(argv)
    entorno.cargar()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    ahora = datetime.now(R.TZ_AR)
    base = D.cargar()
    if not base.get("cargado_de_git"):
        print(f"Primera carga: historia de git → {D.desde_git(base)} reels nacionales")
        base["cargado_de_git"] = ahora.isoformat(timespec="seconds")
    print(f"Reels nuevos de las memorias: {D.desde_memorias(base)} (total {len(base['reels'])})")
    if not a.sin_medir:
        from vigia import fuentes as F
        tok = D.env("INSTAGRAM_ACCESS_TOKEN")
        if tok:
            print("Instagram:", D.medir_instagram(base, tok, ahora))
            if D.env("INSTAGRAM_USER_ID"):
                print("Seguidores (días):", D.medir_seguidores(base, D.env("INSTAGRAM_USER_ID"), tok))
        if D.env("YT_TOKEN_JSON"):
            try:
                print("YouTube:", D.medir_youtube(base, D.env("YT_TOKEN_JSON"), ahora))
            except F.ErrorFuente as e:
                print(f"YouTube: {e}")
    filas = list(base["reels"].values())
    modelos = {red: m for red in ("ig", "yt") if (m := M.ajustar(filas, red, ahora))}
    for red, m in modelos.items():
        print(f"Modelo {red}: {m['filas']} reels, R² {m['r2']}, mediana {m['mediana_vistas']:.0f} vistas")
    if not a.simular:
        D.guardar(base)
        previo = M.cargar()
        historial = previo.get("historial") or []
        if modelos.get("ig") and (not historial or historial[-1]["dia"] <= (ahora - timedelta(days=7)).date().isoformat()):
            historial.append({"dia": ahora.date().isoformat(), "efectos": {k: e["mu"] for k, e in modelos["ig"]["efectos"].items()}})
        M.guardar(dict(modelos, historial=historial[-26:]))
        DE._cache.clear()
    if a.informe or a.simular:
        if a.simular:
            DE._cache["modelos"] = modelos
        asunto, cuerpo = informe(base, modelos, ahora)
        print("\n" + cuerpo)
        if not a.simular:
            INFORME.write_text(cuerpo, encoding="utf-8")
            if a.informe:
                from vigia.run import mandar_mail
                mandar_mail(asunto, cuerpo)
    # 14/12/2026: el aprendiz de @diarioyradioagro (aprendiz/agro.py), con su base y su modelo. Una falla no frena
    # lo del diario (que ya quedó guardado).
    try:
        from aprendiz import agro as AA
        sal = AA.correr(ahora, simular=a.simular, medir=not a.sin_medir, con_informe=a.informe)
        if sal.get("informe"):
            asunto_a, cuerpo_a = sal["informe"]
            print("\n" + cuerpo_a)
            if not a.simular:
                INFORME_AGRO.write_text(cuerpo_a, encoding="utf-8")
                if a.informe:
                    from vigia.run import mandar_mail
                    mandar_mail(asunto_a, cuerpo_a)
    except Exception as e:  # noqa: BLE001
        print(f"Agro: el aprendiz falló ({type(e).__name__}: {str(e)[:200]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
