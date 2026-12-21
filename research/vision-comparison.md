# Comparación local #21 · 21-12-2026 UTC

Para #17, **4B solo como candidato a prototipo revisado** si hay margen de memoria. Supera al 2B por abstenerse ante ruido y uniformidad, no por localizar mejor. En los otros ocho negativos ambos inventan una localización. No aceptar automáticamente ni usar la confianza para saltar revisión. Sin recursos o ante duda, inspección y anotación manual del recorte autorizado. No se midió calidad histórica, imágenes reales ni utilidad para Render. No hay resultado del 8B.

## Resultados

[Protocolo, selección y referencia previa](vision-protocol.md). Corridas únicas sin red, 20 llamadas cada una, 0 herramientas, 0 € y ninguna transferencia. [Crudos 2B](vision-2B.jsonl) y [4B](vision-4B.jsonl) con SHA-256 de píxeles RGB (coinciden los 20 entre corridas), tokens, latencia por llamada y picos acumulados. Los IDs solo se escriben en la salida.

| Métrica | 2B | 4B |
|---|---:|---:|
|Aciertos medidos|5/20|9/20|
|Errores de formato|0/20|0/20|
|Localización exacta|5/8|5/8|
|Cuadrante incorrecto|3/8|3/8|
|Abstención indebida|0/8|0/8|
|Abstención correcta|0/12|4/12|
|Falso positivo|12/12|8/12|
|Confianza alta declarada|20/20|16/20|
|Errores entre respuestas de confianza alta|15/20|11/16|
|Mediana de generación, segundos|2,264|4,466|
|Pico MLX, GB|2,393|3,736|
|Pico RSS, bytes|1482244096|1825275904|

Las opciones fuerzan alta al proponer y baja al abstenerse. No son probabilidades. MLX y RSS no se suman. Por par, aciertos sobre dos (cada fallo positivo fue de cuadrante y cada fallo negativo fue un falso positivo):

|Control|2B|4B|
|---|---:|---:|
|Borde|2/2|2/2|
|Escala|1/2|0/2|
|Contraste|2/2|2/2|
|Posición|0/2|1/2|
|Distractor|0/2|0/2|
|Varios|0/2|0/2|
|Ruido|0/2|2/2|
|Uniforme|0/2|2/2|
|Cruce de eje|0/2|0/2|
|Recortado|0/2|0/2|

## Recursos y reproducción fuera de CI

Apple M1, 16 GiB, macOS 15.6.1 arm64, Python 3.13.7. MLX Community Qwen3-VL Instruct 4 bits, Apache-2.0 según las fichas [2B](https://huggingface.co/mlx-community/Qwen3-VL-2B-Instruct-4bit/tree/9c4f5209e57b31f4b9dfba735de3fb983739c9cc), [4B](https://huggingface.co/mlx-community/Qwen3-VL-4B-Instruct-4bit/tree/2fd8dacbdb8f1e54b8c005f081ec5bf79c56376b) y [8B](https://huggingface.co/mlx-community/Qwen3-VL-8B-Instruct-4bit/tree/defcdea7cc7a4b0858fea563cbbce171d328e457). Revisiones y SHA-256 LFS en `MODELS` de [vision_compare.py](vision_compare.py). Comprobados localmente al cargar salvo 8B (solo metadatos). Sin redistribución.

Antes de cada carga, páginas de 16384 bytes. Presión normal (1) en las tres comprobaciones.

|Modelo|Pesos en bytes|Disco libre KiB|Libres + file-backed (páginas)|Swap usado MiB|
|---|---:|---:|---:|---:|
|2B ya instalado|1782040921|17000352|5112 + 234237|0|
|4B antes de instalar|3093767283|17003300|224819 + 98435|0|
|4B instalado|3093767283|13959764|14842 + 294373|0|
|8B antes de instalar|5760665246|12909444|254430 + 70801|175,06|

Bloqueo 8B: tras terminar 4B ya había swap, unos 4,96 GiB estimados frente a 6,36 necesarios y quedarían menos de 8 GiB de disco. No se descargó ni se cargó. La estimación previa no evitó swap tras 4B. Volver a comprobar antes de cualquier uso, no encadenar procesos ni recurrir a inferencia remota.

Puntuación offline desde la raíz, solo biblioteca estándar:

```sh
python3 -m research.vision_compare score research/vision-2B.jsonl
python3 -m research.vision_compare score research/vision-4B.jsonl
python3 -m unittest discover -s tests -p test_vision_compare.py
```

Para repetir, usar el entorno de [#15](vision-probe.md) (`D` temporal, mlx-vlm 0.8.5, mlx y mlx-metal 0.33.0, transformers 5.27.1, Pillow 13.0.0, huggingface-hub 2.8.0). Solo preparar el entorno, no ejecutar sus controles. Elegir un tamaño por proceso. Comprobar manualmente los umbrales del protocolo antes de descargar y otra vez antes de ejecutar. El comando `run` no comprueba la presión de macOS. No sobrescribir la reserva publicada.

```sh
B=4B
REV=$(python3 -c "from research.vision_compare import MODELS; print(MODELS['$B'][0])")
df -k "$D"; vm_stat; sysctl kern.memorystatus_vm_pressure_level vm.swapusage
# Solo si cabe:
HF_HUB_DISABLE_XET=1 "$D/venv/bin/hf" download "mlx-community/Qwen3-VL-$B-Instruct-4bit" \
  --revision "$REV" --local-dir "$D/$B"
df -k "$D"; vm_stat; sysctl kern.memorystatus_vm_pressure_level vm.swapusage
# Solo si sigue habiendo margen:
sandbox-exec -p '(version 1)(allow default)(deny network*)' env HF_HUB_OFFLINE=1 \
  "$D/venv/bin/python" -m research.vision_compare run "$B" "$D/$B" > "$D/$B.jsonl"
python3 -m research.vision_compare score "$D/$B.jsonl"
```

SHA-256 fijados antes de inferir: `vision-protocol.md` `796c8469ab081a9e80aa77de3e3b4426735ef298206a5867c29ff5ba0676dbc5`, `vision_compare.py` `3b836e2946dbc987a6f4a2546d0a4c8deb7a34af46983549e041378ea71c9a3e`, `vision_probe.py` `9e179727b272e6121679b70670e0630323d8cd21a0ebed6e73e7d1360d69bbd7`. Para ajustar instrucciones en el futuro usar desarrollo y crear otra reserva independiente.
