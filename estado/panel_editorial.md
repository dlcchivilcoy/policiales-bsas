# Panel editorial — Diario y Radio
Actualizado: 10/12/2026 23:18 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-10)

### 22:30 — 2 de 6 hechos policiales
Notas policiales leídas: 62 · fuera del radio: 39 · ubicación pendiente: 0 · repetidas: 1 · armadas: 6

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Denunció que rescatistas le robaron su gato para castrarlo y el animal | Mercedes (60.3 km) | ✅ | ✅ | ✅ | ✅ |
| Secuestraron 12 motos en controles de tránsito durante el fin de seman | Roque Pérez (61.1 km) | ✅ | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Vecina de Chacabuco pide ayuda para encontrar tres lechones que se escaparon — no apta: No es del temario de policiales (según la IA): Es un aviso de animales perdidos, no corresponde al temario policial o de emergencias.
- Chacabuco: Baile del Egresado con 630 protagonistas y 1200 sillas vendidas — no apta: No es del temario de policiales (según la IA): Agenda de eventos locales y sociales sin relevancia policial ni judicial
- Vecino de Rawson viajó 1200 kilómetros en una moto de baja cilindrada — no apta: No es del temario de policiales (según la IA): El hecho central es un viaje en moto de un vecino y no constituye un delito, accidente, operativo ni causa penal.
- Difundieron el registro de precipitaciones caídas en Chacabuco y la zona — no apta: No es del temario de policiales (según la IA): El registro de precipitaciones es información meteorológica de rutina, no un delito, accidente ni alerta oficial.

**Fuera del radio de 100 km:**
- Junín (91.2 km) ×10 · Arrecifes (92.6 km) ×5 · Trenque Lauquen (273.4 km) ×5 · Pergamino (122.9 km) ×5 · Pehuajó (198.5 km) ×3 · Saladillo (85.3 km) ×2 · 9 de Julio (99.4 km) ×1 · San Carlos de Bolívar (178.3 km) ×1 · Cañuelas (115.9 km) ×1 · Carlos Casares (146.5 km) ×1 · General Pinto (171.5 km) ×1 · General Villegas (273.4 km) ×1 · Luján (90.1 km) ×1 · Villanueva (167.9 km) ×1 · Balcarce (364.0 km) ×1

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 24 | 24 | 15 | 9 | 25 | 0 |
| Nacionales | 16 | 340 | 0 | 0 | 0 | 59 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 39 piezas · mediana vistas 72 · mediana likes 0

- **Por categoría:** policiales: 25, vistas 119, likes 0 · virales: 14, vistas 50, likes 0
- **Por franja:** madrugada (0-6): 17, vistas 46, likes 0 · noche (18-24): 22, vistas 120, likes 0
- **Por día:** domingo: 6, vistas 11, likes 0 · jueves: 2, vistas 358, likes 0.5 ⚠️muestra chica · lunes: 7, vistas 66, likes 0 · martes: 5, vistas 575, likes 2 · miércoles: 4, vistas 481, likes 0 ⚠️muestra chica · sábado: 7, vistas 20, likes 0 · viernes: 8, vistas 89.5, likes 0
- **Por distancia:** 50 a 100 km: 22, vistas 69, likes 0 · hasta 50 km: 3, vistas 359, likes 0 ⚠️muestra chica

### Instagram — 26 piezas · mediana vistas s/d · mediana likes 5

- **Por categoría:** policiales: 26, likes 5
- **Por franja:** madrugada (0-6): 3, likes 5 ⚠️muestra chica · noche (18-24): 23, likes 5
- **Por día:** domingo: 4, likes 3.5 ⚠️muestra chica · jueves: 2, likes 14.5 ⚠️muestra chica · lunes: 6, likes 5 · martes: 4, likes 3.5 ⚠️muestra chica · miércoles: 2, likes 4.5 ⚠️muestra chica · sábado: 4, likes 7 ⚠️muestra chica · viernes: 4, likes 5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 23, likes 5 · hasta 50 km: 3, likes 9 ⚠️muestra chica

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 39 · subido, se verifica en la pasada siguiente: 4

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
