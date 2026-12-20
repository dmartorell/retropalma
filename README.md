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
