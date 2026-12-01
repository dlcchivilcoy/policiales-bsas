# Panel editorial — Diario y Radio
Actualizado: 01/12/2026 00:18 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-01)

_Todavía no hay pasadas registradas hoy._

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 28 | 29 | 22 | 7 | 30 | 0 |
| Nacionales | 17 | 351 | 0 | 0 | 0 | 46 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 44 piezas · mediana vistas 202 · mediana likes 0.5

- **Por categoría:** policiales: 27, vistas 179, likes 0 · virales: 17, vistas 367, likes 2
- **Por franja:** madrugada (0-6): 23, vistas 338, likes 1 · noche (18-24): 21, vistas 179, likes 0
- **Por día:** domingo: 4, vistas 123, likes 0 ⚠️muestra chica · jueves: 8, vistas 387, likes 0.5 · lunes: 2, vistas 88.5, likes 1 ⚠️muestra chica · martes: 5, vistas 408, likes 1 · miércoles: 9, vistas 131, likes 1 · sábado: 8, vistas 438, likes 0 · viernes: 8, vistas 352.5, likes 0.5
- **Por distancia:** 50 a 100 km: 22, vistas 147.5, likes 0 · hasta 50 km: 5, vistas 184, likes 0

### Instagram — 29 piezas · mediana vistas s/d · mediana likes 4

- **Por categoría:** policiales: 29, likes 4
- **Por franja:** madrugada (0-6): 6, likes 7.5 · noche (18-24): 23, likes 3
- **Por día:** domingo: 5, likes 8 · jueves: 4, likes 8.5 ⚠️muestra chica · lunes: 2, likes 3.5 ⚠️muestra chica · martes: 4, likes 1.5 ⚠️muestra chica · miércoles: 4, likes 6.5 ⚠️muestra chica · sábado: 6, likes 4.5 · viernes: 4, likes 5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 23, likes 5 · hasta 50 km: 6, likes 3

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 39 · subido, se verifica en la pasada siguiente: 6

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
