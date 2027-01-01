# Panel editorial — Diario y Radio
Actualizado: 01/01/2027 01:33 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2027-01-01)

_Todavía no hay pasadas registradas hoy._

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 22 | 22 | 22 | 0 | 22 | 0 |
| Nacionales | 61 | 208 | 8 | 0 | 0 | 34 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 79 piezas · mediana vistas 368 · mediana likes 1

- **Por categoría:** policiales: 66, vistas 446, likes 1 · virales: 13, vistas 92, likes 1
- **Por franja:** madrugada (0-6): 17, vistas 89, likes 1 · noche (18-24): 41, vistas 368, likes 1 · tarde (12-18): 21, vistas 581, likes 3
- **Por día:** domingo: 12, vistas 121, likes 0 · jueves: 2, vistas 24.5, likes 0 ⚠️muestra chica · lunes: 16, vistas 218, likes 0.5 · martes: 10, vistas 282, likes 2 · miércoles: 13, vistas 368, likes 1 · sábado: 15, vistas 893, likes 2 · viernes: 11, vistas 967, likes 3
- **Por distancia:** 50 a 100 km: 16, vistas 884, likes 1 · hasta 50 km: 8, vistas 446, likes 0.5

### Instagram — 23 piezas · mediana vistas s/d · mediana likes 6

- **Por categoría:** policiales: 23, likes 6
- **Por franja:** madrugada (0-6): 4, likes 6 ⚠️muestra chica · noche (18-24): 19, likes 10
- **Por día:** domingo: 3, likes 6 ⚠️muestra chica · jueves: 2, likes 5 ⚠️muestra chica · lunes: 5, likes 4 · martes: 2, likes 11.5 ⚠️muestra chica · miércoles: 4, likes 16.5 ⚠️muestra chica · sábado: 4, likes 12 ⚠️muestra chica · viernes: 3, likes 6 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 15, likes 12 · hasta 50 km: 8, likes 6

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 81 · subido, se verifica en la pasada siguiente: 10

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
