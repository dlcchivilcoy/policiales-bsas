# Panel editorial — Diario y Radio
Actualizado: 28/12/2026 00:20 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-28)

_Todavía no hay pasadas registradas hoy._

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 25 | 25 | 25 | 0 | 25 | 0 |
| Nacionales | 58 | 334 | 5 | 0 | 0 | 31 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 70 piezas · mediana vistas 598.5 · mediana likes 2

- **Por categoría:** policiales: 58, vistas 598.5, likes 2 · virales: 12, vistas 674, likes 5
- **Por franja:** madrugada (0-6): 13, vistas 471, likes 5 · noche (18-24): 35, vistas 742, likes 2 · tarde (12-18): 22, vistas 265.5, likes 2
- **Por día:** jueves: 11, vistas 904, likes 2 · lunes: 7, vistas 550, likes 5 · martes: 10, vistas 590.5, likes 1.5 · miércoles: 16, vistas 102, likes 1 · sábado: 15, vistas 893, likes 2 · viernes: 11, vistas 967, likes 3
- **Por distancia:** 50 a 100 km: 13, vistas 710, likes 2 · hasta 50 km: 7, vistas 826, likes 1

### Instagram — 20 piezas · mediana vistas s/d · mediana likes 14

- **Por categoría:** policiales: 20, likes 14
- **Por franja:** madrugada (0-6): 1, likes 25 ⚠️muestra chica · noche (18-24): 19, likes 12
- **Por día:** jueves: 3, likes 20 ⚠️muestra chica · lunes: 1, likes 19 ⚠️muestra chica · martes: 4, likes 4 ⚠️muestra chica · miércoles: 5, likes 18 · sábado: 4, likes 12 ⚠️muestra chica · viernes: 3, likes 6 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 13, likes 19 · hasta 50 km: 7, likes 10

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 82 · subido, se verifica en la pasada siguiente: 14

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
