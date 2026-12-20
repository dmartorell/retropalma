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

Pruebas offline en espacios de trabajo temporales:

```sh
python3 -m unittest discover -s tests -v
```
