# Panel editorial — Diario y Radio
Actualizado: 15/12/2026 23:35 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-15)

### 22:30 — 3 de 6 hechos policiales
Notas policiales leídas: 42 · fuera del radio: 27 · ubicación pendiente: 0 · repetidas: 0 · armadas: 7

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Una nena de 2 años y su mamá hospitalizadas tras caer de una moto | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |
| Hallaron sin vida a un vecino de 33 años en una vivienda de Chacabuco | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |
| Robaron una moto de un garaje en la zona céntrica | Chacabuco (50.1 km) | — ese hecho ya está en el canal de YouTube («Robaron una moto | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Pesar en Chacabuco por la muerte de una kinesióloga — no apta: No es del temario de policiales (según la IA): Es un aviso fúnebre o necrológica, la cual no forma parte del temario policial o periodístico de hechos de alto impacto.
- Reprogramaron el Baile del Egresado 2026 en Chacabuco tras la suspensión por llu — no apta: No es del temario de policiales (según la IA): Información sobre la reprogramación del Baile del Egresado 2026 y sus horarios por lluvia
- Otorgaron un subsidio millonario a una cooperativa apícola local — no apta: No es del temario de policiales (según la IA): La nota trata sobre la entrega de un subsidio económico a una cooperativa apícola por parte de un ministerio provincial, lo cual corresponde a gestión y anuncio
- Citación a herederos y acreedores en Chacabuco — no apta: No es del temario de policiales (según la IA): Avisos de edictos judiciales y citaciones a herederos y acreedores

**Fuera del radio de 100 km:**
- Junín (91.2 km) ×6 · San Carlos de Bolívar (178.3 km) ×4 · Pehuajó (198.5 km) ×3 · Rojas (101.6 km) ×3 · 9 de Julio (99.4 km) ×2 · Lincoln (137.8 km) ×2 · Pergamino (122.9 km) ×2 · Luján (90.1 km) ×2 · Arrecifes (92.6 km) ×1 · San Miguel del Monte (126.0 km) ×1 · Trenque Lauquen (273.4 km) ×1

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 18 | 20 | 20 | 0 | 20 | 0 |
| Nacionales | 53 | 356 | 0 | 0 | 0 | 53 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 66 piezas · mediana vistas 98.5 · mediana likes 0

- **Por categoría:** policiales: 47, vistas 108, likes 0 · virales: 19, vistas 25, likes 0
- **Por franja:** madrugada (0-6): 22, vistas 50.5, likes 0 · noche (18-24): 30, vistas 105.5, likes 0 · tarde (12-18): 14, vistas 51, likes 1
- **Por día:** domingo: 12, vistas 126, likes 1 · jueves: 6, vistas 163, likes 0.5 · lunes: 14, vistas 42, likes 0 · martes: 1, vistas 121, likes 0 ⚠️muestra chica · miércoles: 6, vistas 481, likes 0 · sábado: 12, vistas 94, likes 0 · viernes: 15, vistas 38, likes 1
- **Por distancia:** 50 a 100 km: 15, vistas 163, likes 0 · hasta 50 km: 7, vistas 108, likes 0

### Instagram — 23 piezas · mediana vistas s/d · mediana likes 7

- **Por categoría:** policiales: 23, likes 7
- **Por franja:** madrugada (0-6): 3, likes 9 ⚠️muestra chica · noche (18-24): 20, likes 7
- **Por día:** domingo: 5, likes 5 · jueves: 4, likes 12 ⚠️muestra chica · lunes: 3, likes 10 ⚠️muestra chica · martes: 1, likes 7 ⚠️muestra chica · miércoles: 4, likes 4.5 ⚠️muestra chica · sábado: 4, likes 6.5 ⚠️muestra chica · viernes: 2, likes 13.5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 16, likes 7 · hasta 50 km: 7, likes 7

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 62 · subido, se verifica en la pasada siguiente: 11

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
