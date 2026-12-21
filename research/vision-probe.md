# Puerta multimodal local · #15 · 21-12-2026

**Viable para prototipar la integración de #17 con revisión humana. No es fiable para aceptar lecturas automáticamente.** En el M1 el modelo reaccionó a los píxeles y produjo llamadas estructuradas sin red. Falló dos de seis controles: confundió arriba y abajo en una imagen y vio un rectángulo en un fondo uniforme. En ambos casos eligió confianza alta. El proceso terminó con código 1, no con un aprobado de calidad.

## Reproducción fuera de CI

Apple M1, 16 GB, macOS 15.6.1 ARM64, Python 3.13.7. [Qwen3-VL-2B-Instruct de MLX Community](https://huggingface.co/mlx-community/Qwen3-VL-2B-Instruct-4bit/tree/9c4f5209e57b31f4b9dfba735de3fb983739c9cc), cuantización de 4 bits del [modelo de Qwen](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct). La [ficha](https://huggingface.co/mlx-community/Qwen3-VL-2B-Instruct-4bit/blob/9c4f5209e57b31f4b9dfba735de3fb983739c9cc/README.md) declara Apache-2.0, compatible con la prueba local. No se redistribuyen pesos. El script comprueba el SHA-256 de `model.safetensors` (1.782.040.921 bytes): `4750d95a2162829e127a94e83ac350d498d02070aab216c4687da48804a06ffb`.

Desde la raíz, preparar el entorno y descargar una vez, fuera del presupuesto del Encargo:

```sh
D=$(mktemp -d)
uv venv "$D/venv" --python 3.13
uv pip install --python "$D/venv/bin/python" mlx-vlm==0.8.5 mlx==0.33.0 mlx-metal==0.33.0 \
  transformers==5.27.1 pillow==13.0.0 huggingface-hub==2.8.0
"$D/venv/bin/hf" download mlx-community/Qwen3-VL-2B-Instruct-4bit \
  --revision 9c4f5209e57b31f4b9dfba735de3fb983739c9cc --local-dir "$D/model"
```

Ejecutar sin red. La salida JSONL incluye por caso la respuesta cruda, llamada normalizada o error, resultado esperado, acierto, latencia, tokens y máximos acumulados de memoria. Código 0 solo si coinciden los seis controles. Un error de formato no cuenta como abstención.

```sh
sandbox-exec -p '(version 1)(allow default)(deny network*)' env HF_HUB_OFFLINE=1 \
  "$D/venv/bin/python" -m research.vision_probe "$D/model" > "$D/results.jsonl"
```

## Qué mide

[El programa](vision_probe.py) genera seis imágenes RGB de 512 × 512 en memoria, sin rutas, etiquetas ni metadatos de caso. El procesador dio una rejilla `image_grid_thw` de 1 × 32 × 32 (parches de 16 px). Las cuatro primeras solo cambian de posición un rectángulo claro de 128 × 96 sobre fondo gris. Los otros controles son ruido determinista (semilla 15) y gris uniforme. Cada inferencia recibe una imagen, la misma plantilla y las mismas siete opciones, sin historial ni resultado esperado. Temperatura 0, máximo 100 tokens. El resultado esperado se usa solo al puntuar. No se consultaron imágenes, catálogos ni la referencia de FMM.

| Control | Respuesta | Confianza elegida | Segundos |
| --- | --- | --- | ---: |
| Superior izquierdo | NW | alta | 2,209 |
| Inferior derecho | SE | alta | 2,135 |
| Superior derecho | SE (error) | alta | 2,140 |
| Inferior izquierdo | SW | alta | 2,122 |
| Ruido ilegible | abstención por ruido | baja | 2,152 |
| Uniforme | NW (falso positivo) | alta | 2,132 |

Carga y plantilla: 0,781 s sin contar importaciones ni verificación del fichero. Mediana de inferencia: 2,137 s. Pico MLX: 2,393 GB. Pico RSS del proceso: 2.167.275.520 bytes. Son medidas diferentes, no se suman. Seis llamadas, cero herramientas ejecutadas, cero transferencias y 0 € en la corrida final. No se midió el rendimiento sobre WMS de 1024 px.

Ejemplo normalizado de la primera respuesta:

```json
{"tool":"propose","arguments":{"evidence":["control"],"claim":"NW","justification":"high: rectangle"}}
```

`control` es una referencia sintética del ensayo, no una Evidencia del catálogo. El programa solo emite `ToolCall` o abstención. No invoca el backend ni modifica un Encargo. [Las pruebas offline](../tests/test_vision_probe.py) verifican la normalización sin MLX ni pesos.

## Límites y decisión

Se ajustó la instrucción sobre estos mismos controles. No son una muestra independiente. En el primer intento el modelo envolvió el JSON en Markdown y propuso rectángulos en ambos negativos. Con descripción libre previa, cinco respuestas alcanzaron el límite y quedaron truncadas. Con dos plantillas incompletas, cinco omitieron campos. Con las siete opciones completas, las dos últimas corridas repitieron las mismas seis decisiones válidas en formato, con 3/4 localizaciones y 1/2 abstenciones correctas. La confianza está condicionada por las opciones, no es una probabilidad calibrada. En total se hicieron cinco corridas de seis llamadas sin red.

Para #17, mostrar al revisor la región sobre la imagen original, comprobar antes la legibilidad y permitir descartar una lectura sin inferir ausencia histórica. Ante un fallo, mantener la inspección y anotación manual de material autorizado. No usar el cuadrante como geometría histórica. Estos controles no prueban que el modelo identifique edificios, fechas o usos del suelo ni autorizan el paso a Render.
