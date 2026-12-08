# Panel editorial — Diario y Radio
Actualizado: 07/12/2026 23:47 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-07)

### 22:30 — 4 de 6 hechos policiales
Notas policiales leídas: 72 · fuera del radio: 24 · ubicación pendiente: 0 · repetidas: 0 · armadas: 8

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Alerta en Chacabuco por dengue: ya se notificaron 148 casos en territo | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |
| Junín: varios detenidos y secuestros tras una serie de operativos poli | Junín (91.2 km) | ✅ | ✅ | ✅ | ✅ |
| Motociclista hospitalizado tras violento choque contra una camioneta e | Bragado (49.3 km) | ✅ | ✅ | ✅ | ✅ |
| Una pelea callejera dejó un herido y una motociclista hospitalizada en | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Pidió auxilio por un atrevido intruso en Chacabuco — no apta: No es del temario de policiales (según la IA): Es un caso menor de intromisión sin delito grave, no encuadra en los hechos policiales de alto impacto solicitados
- Nuevo accidente de tránsito en Chacabuco — no apta: No es del temario de policiales (según la IA): Falta información del hecho, texto vacío
- Cruce político en Bragado por los incendios en el basural — no apta: No es del temario de policiales (según la IA): El hecho central es un cruce político entre dirigentes por la gestión de residuos y los incendios en el basural, sin tratarse de un delito, siniestro o alerta m
- Dos jóvenes heridos en un choque entre motos en Bragado — no apta: El nota_web copia 32 palabras seguidas de la nota original («las circunstancias del accidente son materia de investigacion ya que la hipotesis de una c»), aun después de pedir que lo reescriba.

**Fuera del radio de 100 km:**
- Pergamino (122.9 km) ×7 · Pehuajó (198.5 km) ×4 · Cañuelas (115.9 km) ×3 · General Villegas (273.4 km) ×3 · Las Flores (149.6 km) ×3 · Carlos Casares (146.5 km) ×2 · Trenque Lauquen (273.4 km) ×2

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 28 | 28 | 17 | 11 | 28 | 0 |
| Nacionales | 17 | 354 | 0 | 0 | 0 | 49 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 43 piezas · mediana vistas 107 · mediana likes 0

- **Por categoría:** policiales: 27, vistas 175, likes 0 · virales: 16, vistas 19, likes 0
- **Por franja:** madrugada (0-6): 21, vistas 54, likes 0 · noche (18-24): 22, vistas 120.5, likes 0
- **Por día:** domingo: 6, vistas 11, likes 0 · jueves: 8, vistas 145, likes 0 · martes: 9, vistas 208, likes 1 · miércoles: 5, vistas 329, likes 1 · sábado: 7, vistas 20, likes 0 · viernes: 8, vistas 89.5, likes 0
- **Por distancia:** 50 a 100 km: 22, vistas 145, likes 0 · hasta 50 km: 5, vistas 208, likes 0

### Instagram — 27 piezas · mediana vistas s/d · mediana likes 6

- **Por categoría:** policiales: 27, likes 6
- **Por franja:** madrugada (0-6): 5, likes 8 · noche (18-24): 22, likes 6
- **Por día:** domingo: 4, likes 3.5 ⚠️muestra chica · jueves: 5, likes 9 · martes: 6, likes 9 · miércoles: 4, likes 4 ⚠️muestra chica · sábado: 4, likes 7 ⚠️muestra chica · viernes: 4, likes 5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 22, likes 6 · hasta 50 km: 5, likes 6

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
