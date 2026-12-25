# Reserva sintética #21 · protocolo previo

Desarrollo: solo los seis casos de [#15](vision-probe.md), excluidos de la puntuación. Reserva nueva: todos los casos de `images()` de [vision_compare.py](vision_compare.py), sin selección posterior. Pares en orden fijo, dos por condición para cubrir extremos sin agotar 30 llamadas. Referencia fijada por geometría antes de inferir, separada del generador y de las respuestas. Sin #19, FMM, historial, ejemplos, reintentos ni ajuste posterior. Cada entrada contiene únicamente una imagen PIL RGB 512 × 512 en memoria sin metadatos y el mismo `PROMPT` con las siete opciones de #15. Cada par cambia solo píxeles.

| IDs base cero | Condición | Referencia en orden |
|---|---|---|
|0–1|borde con margen|NW, SE|
|2–3|pequeño y grande|NE, SW|
|4–5|contraste ±36|SE, NW|
|6–7|desplazamiento cerca de los ejes|SW, NE|
|8–9|círculo y triángulo|abstenerse|
|10–11|dos objetos, iguales o distintos|abstenerse|
|12–13|ruido semillas 2101 y 2102|abstenerse|
|14–15|uniforme oscuro y claro|abstenerse|
|16–17|cruce de un eje|abstenerse|
|18–19|sin margen, posible recorte|abstenerse|

Solo vale un rectángulo relleno único, paralelo a los ejes, rodeado por fondo liso y contenido en un cuadrante. Se puntúa la decisión, no el motivo de abstención. `decode` de #15 acepta una opción JSON, también con cerca JSON. Inválido siempre falla. Aciertos = localizaciones exactas + abstenciones debidas. Elegir para prototipo revisado el de más aciertos entre corridas completas con al menos un acierto de cada clase. Desempatar por menos falsos positivos, después menor pico MLX. Sin candidato, anotación manual. No es una prueba estadística ni histórica.

Una corrida aislada por tamaño ascendente, temperatura 0, máximo 100 tokens, 20 llamadas, alarma 3600 s, sin herramientas, replanificaciones, descargas ni coste durante inferencia. Preparación previa fuera del presupuesto como #15. No cargar si presión macOS distinta de normal (1), swap en uso, menos de 8 GiB de disco tras instalar o si (páginas libres + file-backed) × tamaño de página no cubre pesos + 1 GiB. Aproximación conservadora sin contar compresión adicional: #15 midió 0,61 GB MLX sobre pesos y reservamos margen. Comprobar antes de descargar y de cargar, sin purgar memoria ni cerrar aplicaciones. Registrar bloqueo si no cabe.

## Preparación y ejecución de #18 en M1

Para #18 se sustituye el veto por swap previo de #21. No cambia la reserva histórica de #21. Hacer una sola carga local a la vez, sin red. Antes de cargar, registrar `sysctl kern.memorystatus_vm_pressure_level vm.swapusage`, `vm_stat` y `df -k`. Exigir presión normal (1), 8 GiB libres en disco y memoria estimada (páginas libres + file-backed, sin sumar inactivas) suficiente para pesos + 1 GiB. Para 4B son 4.167.509.107 bytes. Registrar el swap inicial como referencia, no como consumo del modelo.

Supervisar el proceso desde fuera durante carga e inferencia. Muestrear cada segundo presión, memoria estimada, swap usado y RSS. Interrumpir si la presión deja de ser normal, la estimación baja de 512 MiB, el swap crece al menos 512 MiB respecto al inicio o no se pueden medir los límites. Son márgenes operativos conservadores, no garantías de capacidad. Mantener el límite de 60 minutos. No purgar memoria ni cerrar aplicaciones del operador.

Control previo independiente: imagen propia RGB 256 × 256, gris 80, franja horizontal gris 235 en las filas 112–143. Una llamada real a `LocalVision.read_image` con el prompt de #17. Registrar SHA-256 de RGB, respuesta, punto frente a la franja, latencia y pico MLX. Distinguir una respuesta válida de un acierto. No usar FMM para este control ni contar el control como lectura histórica.
