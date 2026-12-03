# Panel editorial — Diario y Radio
Actualizado: 03/12/2026 00:18 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-03)

_Todavía no hay pasadas registradas hoy._

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 31 | 32 | 19 | 13 | 33 | 0 |
| Nacionales | 15 | 355 | 0 | 0 | 0 | 49 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 43 piezas · mediana vistas 220 · mediana likes 0

- **Por categoría:** policiales: 29, vistas 184, likes 0 · virales: 14, vistas 452, likes 1.5
- **Por franja:** madrugada (0-6): 21, vistas 338, likes 1 · noche (18-24): 22, vistas 182, likes 0
- **Por día:** domingo: 4, vistas 123, likes 0 ⚠️muestra chica · jueves: 8, vistas 387, likes 0.5 · lunes: 6, vistas 88.5, likes 0.5 · martes: 9, vistas 208, likes 1 · sábado: 8, vistas 438, likes 0 · viernes: 8, vistas 352.5, likes 0.5
- **Por distancia:** 50 a 100 km: 23, vistas 188, likes 0 · hasta 50 km: 6, vistas 181.5, likes 0

### Instagram — 31 piezas · mediana vistas s/d · mediana likes 7

- **Por categoría:** policiales: 31, likes 7
- **Por franja:** madrugada (0-6): 7, likes 5 · noche (18-24): 24, likes 7.5
- **Por día:** domingo: 5, likes 8 · jueves: 4, likes 8.5 ⚠️muestra chica · lunes: 6, likes 3.5 · martes: 6, likes 9 · sábado: 6, likes 4.5 · viernes: 4, likes 5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 24, likes 7.5 · hasta 50 km: 7, likes 5

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 44 · subido, se verifica en la pasada siguiente: 7

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
