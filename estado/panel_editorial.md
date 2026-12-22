# Panel editorial — Diario y Radio
Actualizado: 21/12/2026 23:03 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-21)

### 22:30 — 1 de 6 hechos policiales
Notas policiales leídas: 74 · fuera del radio: 40 · ubicación pendiente: 1 · repetidas: 0 · armadas: 3

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Dos motociclistas graves tras un violento choque en Chacabuco | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Distinguieron a policías y entidades de Navarro por su labor comunitaria — no apta: No es del temario de policiales (según la IA): reconocimiento municipal a efectivos policiales e instituciones locales en su día
- El día que Luis Landriscina ayudó al hospital de Bragado tras un incendio — no apta: No es del temario de policiales (según la IA): Anécdota histórica y homenaje al fallecimiento de Luis Landriscina

**Fuera del radio de 100 km:**
- Junín (91.2 km) ×12 · Pergamino (122.9 km) ×8 · General Arenales (135.1 km) ×4 · General Villegas (273.4 km) ×4 · Pehuajó (198.5 km) ×4 · Trenque Lauquen (273.4 km) ×3 · Arrecifes (92.6 km) ×2 · Rojas (101.6 km) ×1 · Las Flores (149.6 km) ×1 · Lobos (89.8 km) ×1

**Ubicación sin resolver (no salen solas):**
- Alerta naranja: temporales de lluvia, viento y granizo en distritos bonaerenses — pendiente, ubicación sin resolver: «Buenos Aires» no está en el catálogo de Georef de la provincia

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 17 | 17 | 17 | 0 | 17 | 0 |
| Nacionales | 68 | 371 | 0 | 0 | 0 | 47 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 82 piezas · mediana vistas 79.5 · mediana likes 0.5

- **Por categoría:** policiales: 62, vistas 84.5, likes 0 · virales: 20, vistas 36.5, likes 1
- **Por franja:** madrugada (0-6): 22, vistas 36.5, likes 0.5 · noche (18-24): 40, vistas 135, likes 0.5 · tarde (12-18): 20, vistas 39, likes 0.5
- **Por día:** domingo: 13, vistas 562, likes 4 · jueves: 17, vistas 16, likes 0 · lunes: 3, vistas 81, likes 0 ⚠️muestra chica · martes: 11, vistas 49, likes 0 · miércoles: 17, vistas 38, likes 1 · sábado: 11, vistas 482, likes 1 · viernes: 10, vistas 295, likes 1
- **Por distancia:** 50 a 100 km: 15, vistas 159, likes 0 · hasta 50 km: 5, vistas 53, likes 0

### Instagram — 21 piezas · mediana vistas s/d · mediana likes 5

- **Por categoría:** policiales: 21, likes 5
- **Por franja:** madrugada (0-6): 2, likes 11 ⚠️muestra chica · noche (18-24): 19, likes 5
- **Por día:** jueves: 5, likes 4 · lunes: 3, likes 10 ⚠️muestra chica · martes: 3, likes 8 ⚠️muestra chica · miércoles: 4, likes 1.5 ⚠️muestra chica · sábado: 4, likes 5.5 ⚠️muestra chica · viernes: 2, likes 4 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 16, likes 4.5 · hasta 50 km: 5, likes 10

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 90 · subido, se verifica en la pasada siguiente: 7

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
