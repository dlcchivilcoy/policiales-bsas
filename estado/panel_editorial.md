# Panel editorial — Diario y Radio
Actualizado: 13/12/2026 00:02 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-13)

_Todavía no hay pasadas registradas hoy._

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 22 | 22 | 13 | 9 | 23 | 0 |
| Nacionales | 30 | 339 | 0 | 0 | 0 | 59 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 45 piezas · mediana vistas 121 · mediana likes 0

- **Por categoría:** policiales: 31, vistas 119, likes 0 · virales: 14, vistas 148, likes 1
- **Por franja:** madrugada (0-6): 18, vistas 148, likes 0 · noche (18-24): 22, vistas 120, likes 0 · tarde (12-18): 5, vistas 38, likes 1
- **Por día:** domingo: 6, vistas 11, likes 0 · jueves: 6, vistas 163, likes 0.5 · lunes: 7, vistas 66, likes 0 · martes: 5, vistas 575, likes 2 · miércoles: 6, vistas 481, likes 0 · viernes: 15, vistas 38, likes 1
- **Por distancia:** 50 a 100 km: 19, vistas 121, likes 0 · hasta 50 km: 4, vistas 406, likes 0 ⚠️muestra chica

### Instagram — 24 piezas · mediana vistas s/d · mediana likes 5.5

- **Por categoría:** policiales: 24, likes 5.5
- **Por franja:** madrugada (0-6): 4, likes 7 ⚠️muestra chica · noche (18-24): 20, likes 5.5
- **Por día:** domingo: 4, likes 3.5 ⚠️muestra chica · jueves: 4, likes 12 ⚠️muestra chica · lunes: 6, likes 5 · martes: 4, likes 3.5 ⚠️muestra chica · miércoles: 4, likes 4.5 ⚠️muestra chica · viernes: 2, likes 13.5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 20, likes 5 · hasta 50 km: 4, likes 9.5 ⚠️muestra chica

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 42 · subido, se verifica en la pasada siguiente: 13

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
