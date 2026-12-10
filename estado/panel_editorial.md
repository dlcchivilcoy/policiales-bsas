# Panel editorial — Diario y Radio
Actualizado: 10/12/2026 00:18 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-10)

_Todavía no hay pasadas registradas hoy._

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 27 | 27 | 13 | 14 | 28 | 0 |
| Nacionales | 17 | 344 | 0 | 0 | 0 | 47 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 39 piezas · mediana vistas 46 · mediana likes 0

- **Por categoría:** policiales: 24, vistas 69, likes 0 · virales: 15, vistas 20, likes 0
- **Por franja:** madrugada (0-6): 18, vistas 20.5, likes 0 · noche (18-24): 21, vistas 72, likes 0
- **Por día:** domingo: 6, vistas 11, likes 0 · jueves: 6, vistas 82.5, likes 0.5 · lunes: 7, vistas 66, likes 0 · martes: 5, vistas 575, likes 2 · sábado: 7, vistas 20, likes 0 · viernes: 8, vistas 89.5, likes 0
- **Por distancia:** 50 a 100 km: 20, vistas 55, likes 0 · hasta 50 km: 4, vistas 324.5, likes 0 ⚠️muestra chica

### Instagram — 25 piezas · mediana vistas s/d · mediana likes 5

- **Por categoría:** policiales: 25, likes 5
- **Por franja:** madrugada (0-6): 3, likes 5 ⚠️muestra chica · noche (18-24): 22, likes 5.5
- **Por día:** domingo: 4, likes 3.5 ⚠️muestra chica · jueves: 3, likes 9 ⚠️muestra chica · lunes: 6, likes 5 · martes: 4, likes 3.5 ⚠️muestra chica · sábado: 4, likes 7 ⚠️muestra chica · viernes: 4, likes 5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 21, likes 5 · hasta 50 km: 4, likes 9 ⚠️muestra chica

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 37 · subido, se verifica en la pasada siguiente: 8

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
