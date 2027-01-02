# Panel editorial — Diario y Radio
Actualizado: 02/01/2027 01:35 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2027-01-02)

_Todavía no hay pasadas registradas hoy._

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 22 | 22 | 22 | 0 | 22 | 0 |
| Nacionales | 53 | 169 | 8 | 0 | 0 | 29 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 78 piezas · mediana vistas 288.5 · mediana likes 1

- **Por categoría:** policiales: 68, vistas 405, likes 1 · virales: 10, vistas 79.5, likes 1
- **Por franja:** madrugada (0-6): 18, vistas 94, likes 1 · noche (18-24): 39, vistas 160, likes 1 · tarde (12-18): 21, vistas 640, likes 3
- **Por día:** domingo: 12, vistas 121, likes 0 · jueves: 8, vistas 161, likes 2.5 · lunes: 16, vistas 218, likes 0.5 · martes: 10, vistas 282, likes 2 · miércoles: 13, vistas 368, likes 1 · sábado: 15, vistas 893, likes 2 · viernes: 4, vistas 857.5, likes 2.5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 18, vistas 788.5, likes 1 · hasta 50 km: 7, vistas 442, likes 1

### Instagram — 24 piezas · mediana vistas s/d · mediana likes 8

- **Por categoría:** policiales: 24, likes 8
- **Por franja:** madrugada (0-6): 8, likes 7 · noche (18-24): 16, likes 11
- **Por día:** domingo: 3, likes 6 ⚠️muestra chica · jueves: 2, likes 5 ⚠️muestra chica · lunes: 5, likes 4 · martes: 2, likes 11.5 ⚠️muestra chica · miércoles: 4, likes 16.5 ⚠️muestra chica · sábado: 4, likes 12 ⚠️muestra chica · viernes: 4, likes 8 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 17, likes 8 · hasta 50 km: 7, likes 8

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 86 · subido, se verifica en la pasada siguiente: 4

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
