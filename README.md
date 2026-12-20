# Retropalma · Research

Catálogo local de investigación. Desde la raíz del repositorio, con Python 3.10+ y SQLite, sin servicios externos ni paquetes adicionales:

```sh
python3 -m retropalma research --workspace data/demo init
python3 -m retropalma research --workspace data/demo evidence import --fixture
python3 -m retropalma research --workspace data/demo evidence list
python3 -m retropalma research --workspace data/demo evidence show acta
python3 -m retropalma research --workspace data/demo evidence show plano
```

La CLI devuelve JSON. El corpus es sintético, no documentación histórica de Palma. Cinco adquisiciones producen cuatro entradas en `catalog.sqlite3` y tres originales UTF-8 en `blobs/`, nombrados por SHA-256. Repetir la importación conserva el catálogo y no duplica contenidos.

- `acta` tiene dos procedencias. La copia no constituye corroboración independiente. `nota` contradice el año de terminación del acta.
- `plano` tiene dos propuestas pendientes. El edificio A aparece en el plano, pero una parcela ilegible no demuestra que estuviera vacía.
- `foto` es una referencia sin autorización de uso. No se descarga ni almacena su contenido. `null` indica que no se conoce el dato o no hay un original disponible.

Para ejecutar el agente simulado sin importar las propuestas de ejemplo, usa un workspace nuevo. Sustituye `1` por el `id` devuelto por `create`:

```sh
python3 -m retropalma research --workspace data/agent init
python3 -m retropalma research --workspace data/agent job create --fixture
python3 -m retropalma research --workspace data/agent job run 1
python3 -m retropalma research --workspace data/agent job status 1
```

El encargo cubre las parcelas 1 y 2 del sector sintético A entre 1974 y 1978. El backend importa las evidencias, consulta el catálogo y registra dos propuestas pendientes. `status` muestra sus justificaciones, referencias y el historial de transiciones, llamadas y resultados. `waiting_for_review` indica que falta revisión humana. Si el workspace es anterior a los encargos, repite `init` para añadir las tablas sin borrar datos.

### Derechos y transferencias

`evidence show foto` muestra sus metadatos y el motivo de la restricción. Una Evidencia `reference_only` no tiene original. Para limitar el uso de una Evidencia ya adquirida, el operador puede marcarla como `private`, `restricted` o `unknown`. La restricción no borra el original local ni los Snapshots anteriores. Impide crear nuevas Propuestas, publicar las existentes o transferir el original, incluso con una autorización previa.

```sh
python3 -m retropalma research --workspace data/demo evidence restrict nota private --reason "Archivo familiar"
python3 -m retropalma research --workspace data/demo job create --fixture
python3 -m retropalma research --workspace data/demo job authorize-transfer 1 acta
```

Sustituye `1` por el identificador del encargo. Solo el operador puede autorizar un original `cleared` para un encargo `pending`, `paused_limit` o `failed`. La autorización se vincula al SHA-256 y no realiza ningún envío. El backend comprueba los derechos y el hash antes de cada llamada remota. `job status` muestra proveedor, modelo, Evidencia y resultado (`denied`, `authorized`, `sent` o `failed`). Los adaptadores remotos reciben solo el original autorizado, su identificador y los nombres de herramientas registradas, no el historial completo. La CLI sigue usando el modelo local simulado. Las pruebas de transferencia usan un proveedor simulado sin red.

En workspaces anteriores, repite `init` para añadir las restricciones y autorizaciones.

### Límites y recuperación de un encargo

`job create` y `job resume` admiten límites enteros no negativos. Valores de 0A: `--remote-cost-micros 0` (microeuros), `--model-calls 30`, `--tool-calls 100`, `--time-seconds 3600`, `--download-bytes 1000000000` y `--replans 3` (replanificaciones consecutivas sin nueva Evidencia). El modelo simulado y la importación local no consumen dinero ni descargan datos.

Ejemplo en un workspace nuevo, con una pausa tras tres herramientas:

```sh
python3 -m retropalma research --workspace data/limits init
python3 -m retropalma research --workspace data/limits job create --fixture --tool-calls 3
python3 -m retropalma research --workspace data/limits job run 1
python3 -m retropalma research --workspace data/limits job status 1
python3 -m retropalma research --workspace data/limits job resume 1 --tool-calls 100
```

`status` muestra límites, consumo, checkpoint y el motivo de `paused_limit`. Los límites son totales, no se reinician al reanudar. Aumenta el límite agotado para continuar. El tiempo cuenta las llamadas al modelo y a herramientas, no las pausas. Se comprueba entre operaciones. `resume` también permite recuperar un encargo `failed` tras corregir el error o uno interrumpido sin proceso activo. Reintenta la herramienta pendiente sin repetir los pasos confirmados.

`job cancel 1` deja el encargo en `cancelled` y conserva el trabajo confirmado. No se puede reanudar. Una herramienta en curso termina su transacción antes de cancelar. Si el modelo aún está respondiendo, se descarta su respuesta. Repite `init` en workspaces anteriores para añadir el almacenamiento de checkpoints.

### Revisión y publicación

Revisa cada propuesta usando el identificador mostrado por `job run`. Las decisiones disponibles son `accept`, `correct`, `reject` y `unresolvable`. Una corrección requiere `--claim` y todas las decisiones requieren `--reason`. Al aceptar o corregir puedes indicar `--confidence` (`documented`, `reconstructed`, `estimated`, `generated`) y `--uncertainty`. Sin valoración explícita, la confianza queda en `null`:

```sh
python3 -m retropalma research --workspace data/agent proposal review job-1-3 accept --reason "El plano y el acta son concordantes."
python3 -m retropalma research --workspace data/agent proposal review job-1-4 correct --claim "No se puede determinar el estado de la parcela 2." --reason "Se descarta la inferencia de solar vacío." --uncertainty "La parcela no es legible."
python3 -m retropalma research --workspace data/agent snapshot publish 1 --crs EPSG:25831
```

Cada publicación crea una versión JSON nueva en `snapshots/` y un informe trazable en `reports/`. Las versiones anteriores no se sobrescriben. `job status` conserva la propuesta original y todas sus decisiones. Solo cuenta la última: `accept` y `correct` producen observaciones, `unresolvable` registra un hueco y `reject` excluye la propuesta. Las pendientes tampoco se publican. Repite `init` en workspaces anteriores para añadir las tablas de revisión y publicación.

Pruebas offline en espacios de trabajo temporales:

```sh
python3 -m unittest discover -s tests -v
```
