# Panel editorial — Diario y Radio
Actualizado: 23/12/2026 00:06 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-23)

_Todavía no hay pasadas registradas hoy._

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 16 | 16 | 16 | 0 | 16 | 0 |
| Nacionales | 65 | 353 | 0 | 0 | 0 | 44 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 76 piezas · mediana vistas 149.5 · mediana likes 1

- **Por categoría:** policiales: 57, vistas 156, likes 1 · virales: 19, vistas 44, likes 1
- **Por franja:** madrugada (0-6): 21, vistas 44, likes 1 · noche (18-24): 37, vistas 166, likes 1 · tarde (12-18): 18, vistas 70, likes 2
- **Por día:** domingo: 14, vistas 616.5, likes 3 · jueves: 17, vistas 16, likes 0 · lunes: 7, vistas 550, likes 5 · miércoles: 17, vistas 38, likes 1 · sábado: 11, vistas 482, likes 1 · viernes: 10, vistas 295, likes 1
- **Por distancia:** 50 a 100 km: 14, vistas 256.5, likes 0 · hasta 50 km: 3, vistas 53, likes 0 ⚠️muestra chica

### Instagram — 17 piezas · mediana vistas s/d · mediana likes 4

- **Por categoría:** policiales: 17, likes 4
- **Por franja:** madrugada (0-6): 2, likes 11 ⚠️muestra chica · noche (18-24): 15, likes 4
- **Por día:** domingo: 1, likes 11 ⚠️muestra chica · jueves: 5, likes 4 · lunes: 1, likes 19 ⚠️muestra chica · miércoles: 4, likes 1.5 ⚠️muestra chica · sábado: 4, likes 5.5 ⚠️muestra chica · viernes: 2, likes 4 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 14, likes 3.5 · hasta 50 km: 3, likes 5 ⚠️muestra chica

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 82 · subido, se verifica en la pasada siguiente: 11

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
