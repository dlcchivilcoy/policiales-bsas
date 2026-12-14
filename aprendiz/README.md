# Aprendiz de los reels de prueba policiales

Desde el 11/12/2026, a pedido del editor: «un sistema de aprendizaje para evaluar los reels que fueron más virales y
detectar el horario más óptimo, las mejores temáticas, los mejores medios para scrappear y las ciudades con mejor
alcance, con autonomía para aprender por sí mismo».

## El circuito, todos los días

1. **Junta.** `aprendiz.yml` corre a las 12:00. Suma a `estado/aprendizaje.json` cada reel publicado:
   - los de prueba nacionales (corridas de las 16 y las 20) y los extra de la noche;
   - los policiales de la zona (las 23).

   Cada reel queda con sus rasgos: medio, temas, ámbito, ciudad, hora, día y si salió de prueba.

   La primera vez recorre toda la historia de git de `estado/nacionales.json`, porque esa memoria se poda a los pocos días.
2. **Mide.** A las 72 h de publicado, pide los números de cada reel:
   - en Instagram: vistas, alcance, compartidos, guardados, me gusta, comentarios y tiempo medio visto;
   - en YouTube: las vistas del Short, contando desde la hora en que salió al público;
   - de la cuenta, los seguidores nuevos de cada día.
3. **Aprende.** `modelo.py` ajusta una regresión bayesiana sobre log(vistas), una para Instagram y otra para YouTube.
   - Cada rasgo tiene un efecto: cuántas veces multiplica las vistas frente al promedio de su grupo, y con cuánta duda.
   - Se estiman todos juntos, para que el efecto de una hora no se mezcle con el de los temas que suelen salir a esa hora.
   - Con pocos datos, cada efecto queda cerca de ×1. Un solo reel que explotó no cambia nada.
   - Lo aprendido queda en `estado/aprendiz_modelo.json`.
4. **Decide.** `decidir.py` se usa en las corridas de prueba (`nacionales/prueba.py`). Usa muestreo de Thompson: en cada corrida sortea los efectos cerca de lo medido, con la duda de cada uno. Con ese sorteo:
   - **ordena las candidatas** con un bonus de medio, tema, ámbito y ciudad. A medida que mide más reels nacionales, las reglas a mano (`GANCHOS`, `MEDIO_RINDE`) pesan menos, hasta un mínimo del 30 %;
   - **elige la hora de cada reel de Instagram** dentro de la ventana de su corrida: tarde de 16:00 a 19:15, noche de 20:00 a 22:45 (desde el 14/12; los extra de la noche que no entran antes de las 22:58 salen solo como Short);
   - **elige la hora de cada Short** de YouTube, entre las 20:00 y las 00:50 (de 12 a 20 h los Shorts del canal sacaban ~30 vistas). Desde el 14/12, prueba: los Shorts 3.º y 6.º del día salen a las 9:00 y 9:20 de la mañana siguiente (`NAC_PRUEBA_YT_MANANA=0` la apaga).

   Lo que rinde y está probado sale casi siempre. Lo poco probado (una hora, un medio nuevo) a veces sale sorteado arriba y se prueba. Así aprende solo sin dejar de aprovechar lo que ya sabe.
5. **Cuenta.** Los lunes manda por mail lo que aprendió (`estado/aprendiz_informe.md`):
   - los mejores de la semana;
   - tablas por hora, tema, medio, ciudad, ámbito y día;
   - seguidores estimados por cada 1.000 vistas;
   - las horas que eligió para ese día.

## Lo que NO puede hacer

Los límites los pone el código; lo aprendido no puede cambiarlos:
- **No salta filtros.** Solo reordena las candidatas que ya pasaron todos: video propio, control del video, competencia de Chivilcoy y zona permitida.
- **No cambia cantidades ni horarios de disparo.** No toca cuántos reels salen por día ni a qué hora los dispara cron-job.org. Las ventanas están en `VENTANAS_IG` y `VENTANA_YT`.
- **No toca los policiales de las 23.** Aprende de ellos (ciudades, medios locales, temas), pero no cambia ni su orden ni su hora.

## Interruptores (variables del repo)

- `APRENDIZ=0`: apaga todo. No corre el workflow y las corridas vuelven a las reglas a mano.
- `APRENDIZ_HORAS=0`: sigue ordenando las notas, pero las horas vuelven a las de siempre.

## Comandos

```
python -m aprendiz.run --informe --simular   # aprende e imprime el informe, sin guardar ni mandar
python tools/test_aprendiz.py                # pruebas sin red
```
