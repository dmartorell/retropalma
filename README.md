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

### Del archivo local al Snapshot sin modelo (#23)

En un workspace nuevo, `--fixture` solo define el Área, el periodo y el objetivo del Encargo. No ejecutes `job run` ni `evidence import --fixture`. Estos comandos usan únicamente texto sintético propio, sin red, pesos ni credenciales:

```sh
D=$(mktemp -d)
rp() { python3 -m retropalma research --workspace "$D" "$@"; }
rp init
rp job create --fixture --model-calls 0 --tool-calls 0
printf '%s\n' '1975: el acta menciona un taller en la parcela 1 del sector A.' > "$D/acta.txt"
rp job import 1 --file "$D/acta.txt" --authorize
REF=$(rp evidence list | python3 -c 'import json,sys; print(json.load(sys.stdin)[0]["id"])')
rp evidence show "$REF"
rp proposal create 1 --evidence "$REF" --layer edificios --sector 'A, parcela 1' \
  --date 1975 --claim 'Había un taller en la parcela 1.' \
  --justification 'El acta de 1975 menciona el taller y la parcela.' --uncertainty 'Mes desconocido.'
rp job status 1
rp proposal review job-1-manual-1 correct --reason 'La mención no acredita la actividad.' \
  --claim 'El acta de 1975 menciona un taller en la parcela 1.' --confidence documented
rp report generate 1 --crs EPSG:25831
rp snapshot publish 1 --crs EPSG:25831
rp job status 1
```

Importa todos los archivos antes de la primera Propuesta. `--authorize` declara que puedes usar el archivo; la importación registra la Evidencia, su SHA-256 y procedencia. `proposal create` exige texto local UTF-8 autorizado del mismo Encargo (también admite `--fmm` al crear el Encargo). `--date` indica año, intervalo inclusivo (`1974/1976`) o `unknown`, sin inferir vigencia. `job status` lista originales, decisiones y consumo: `model_calls` y `remote_cost_micros` permanecen a cero.

`report generate` actualiza `reports/job-1-draft.md` sin publicar. La publicación vuelve a comprobar derechos y contenido, requiere al menos una Observación aceptada o corregida y crea `snapshots/job-1-v0001.json` y `reports/job-1-v0001.md`. Revisa de nuevo y repite `snapshot publish` para crear otra versión, sin sobrescribir las anteriores. En catálogos antiguos repite `init` antes de usar estos comandos.

### Modelo local opcional e intercambio de adaptador (#8)

Puerta técnica de 0A. Se elige [Qwen2.5-0.5B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) con llama.cpp. La comparación remota es de contratos simulados, no de rendimiento ni de disponibilidad de cuotas gratuitas.

| Opción | Herramientas y salida estructurada | Coste y credenciales | Privacidad y ejecución |
| --- | --- | --- | --- |
| OpenAI | Llamadas de función, JSON Schema | Sin clave API configurada, coste por uso | Remota, requiere autorización por Evidencia |
| Anthropic | Tool use, JSON Schema | Sin clave API configurada, no se presupone cuota de API por tener CLI | Remota, misma restricción |
| Google Gemini | Function calling, JSON Schema | Sin clave API configurada, cuota gratuita no verificada | Remota, misma restricción |
| Qwen local | Gramática JSON por paso, no herramientas nativas | Sin clave, 0 € de API, descarga inicial de 491 MB | Sin transferencias, 6,46 s de ejecución en un Apple M1 |

Instalación probada en macOS ARM64 con Python 3.13 y `uv`. Los pesos y el entorno quedan fuera del repositorio. El adaptador verifica el SHA-256 del GGUF antes de cargarlo. Solo la instalación y la descarga necesitan red.

```sh
D=$(mktemp -d)
uv venv "$D/venv" --python 3.13
uv pip install --python "$D/venv/bin/python" --only-binary llama-cpp-python \
  --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/metal llama-cpp-python==0.3.38 Pillow
export RETROPALMA_GGUF="$D/model.gguf"
curl -fsSL https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf -o "$RETROPALMA_GGUF"
rp() { "$D/venv/bin/python" -m retropalma research --workspace "$D/ws" "$@"; }
rp init
rp job create --fixture
rp job run 1 --model local --gguf "$RETROPALMA_GGUF"
rp job create --fixture --model-calls 3
rp job run 2 --model local --gguf "$RETROPALMA_GGUF"
rp job resume 2 --model simulated --model-calls 5
"$D/venv/bin/python" -m unittest discover -s tests -v
```

`LocalModel.next_call` usa el historial confirmado y solo textos sintéticos autorizados del fixture. La secuencia está acotada: importar, listar, proponer por parcela y terminar. Qwen genera las llamadas y el texto, no decide permisos ni ejecuta efectos. `job status` registra capacidades, tokens, coste y errores sin volcar prompts. En la ejecución real hubo cinco llamadas, cuatro herramientas y dos Propuestas pendientes (`waiting_for_review`). La segunda confundió qué parcela era ilegible. El resultado valida el flujo técnico, no la interpretación histórica.

El segundo encargo se pausa tras la primera Propuesta. `resume` conserva su ID y el catálogo sin migración. Para seguir con Qwen en lugar del simulado, vuelve a indicar `--model local --gguf "$RETROPALMA_GGUF"`. Sin `--model` se usa el simulado. `RETROPALMA_GGUF` activa las pruebas reales opcionales, no la inferencia por defecto.

### Búsqueda y adquisición opcionales (#7)

Puerta técnica de 0A: se elige [Wikimedia Commons, API Allimages](https://www.mediawiki.org/wiki/API:Allimages). No requiere clave, dependencias ni pago. La consulta real por prefijo `Palma de Mallorca` devolvió cinco candidatos. La búsqueda de texto completo respondió dos veces con `cirrussearch-too-busy-error`. El adaptador consulta solo los cinco primeros nombres que empiezan por el prefijo, sin paginación ni filtro histórico o geográfico. Un resultado vacío no demuestra ausencia de documentación. No se validan las licencias automáticamente.

Comprobación real fuera de CI, en un workspace separado. En catálogos anteriores repite `init` para añadir la tabla de candidatos. El encargo sigue siendo sintético: la consulta comprueba el proveedor, no ejecuta el piloto FMM.

```sh
rp() { python3 -m retropalma research --workspace data/search "$@"; }
rp init
rp job create --fixture
rp job search 1 --provider commons --public-query 'Palma de Mallorca'
rp job status 1
```

Antes de `job run`, el operador puede buscar o importar. Solo `job search` envía el prefijo público indicado, nunca el historial, originales ni texto del catálogo. No incluyas información privada. El resultado se guarda en `candidates`, sin descargar el original. Comprueba la ficha en Commons y los derechos de uso antes de autorizar la adquisición por ID:

```sh
rp job acquire 1 ID_CANDIDATO --authorize
```

Alternativas sin buscador: `rp job import 1 --file RUTA --authorize` importa un archivo local autorizado. `rp job import 1 --url URL` registra una referencia manual sin descargarla. Solo se aceptan URLs HTTPS directas de originales de `upload.wikimedia.org/wikipedia/commons/`, sin parámetros ni redirecciones. Autorizar la adquisición no concede permiso de transferencia a modelos.

Cada búsqueda o adquisición consume una llamada de herramienta, tiempo y bytes recibidos, incluidos metadatos e intentos fallidos. Si se pausa antes de completar la operación, repite el comando con límites ampliados (por ejemplo, `--download-bytes 2000000` en total). Las descargas incompletas se reinician. Si ya consta el resultado y se agotó el presupuesto, continúa con `job resume` y el límite ampliado. El informe Markdown cuenta candidatos por origen y señala contenidos ya catalogados por hash. El snapshot JSON no incorpora candidatos.

### Fichas cartográficas de Mallorca (#11)

Con Python 3.10+ y un workspace nuevo, desde la raíz. No uses el catálogo de comprobación ni su salida para el siguiente piloto ciego. En catálogos anteriores, `init` añade la tabla de metadatos. Para buscar por área se necesita un Encargo FMM nuevo, ya que los antiguos no guardaron la envolvente.

```sh
W=$(mktemp -d)
rp() { python3 -m retropalma research --workspace "$W" "$@"; }
rp init
rp job create --fmm research/FMM/v1/input
rp job search 1 --provider idemallorca
rp job search 1 --provider ideib
rp job status 1
```

Lee `candidates[].metadata` y la URL de la ficha. Si procede conservarla, ejecuta `rp job reference 1 ID_CANDIDATO` y consulta el `evidence_id` devuelto con `rp evidence show ID_EVIDENCIA`. Es una decisión manual local, repetible y sin descarga. No equivale a `acquire --authorize`, que solo admite originales de Commons. Una referencia no habilita derivados, transferencias, Propuestas ni publicación. `sha256` es nulo porque no hay original, aunque la referencia tenga un ID estable.

Las consultas no llevan `--public-query`. El proveedor lee el directorio público, preselecciona servicios fotográficos por año nominal en el nombre y cruza localmente la envolvente del Área con la envolvente WMS del servicio (oeste, sur, este, norte en grados). No envía el polígono ni el historial. Una intersección solo indica cobertura posible, no que exista un fotograma en ese punto. No se consultan teselas ni imágenes. Quedan fuera los servicios sin año reconocible o con año nominal fuera de las ventanas.

`period` distingue `principal`, `contraste_anterior` y `contraste_posterior`. `nominal` no fecha un fotograma. Varias fechas en nombre, título, resumen o descripción se conservan en `years_mentioned` y se marcan `conflicting`, con `period` y años de la Evidencia nulos hasta verificar la ficha. Es una alerta conservadora, no una resolución de la discrepancia.

Cada búsqueda cuenta como una herramienta. `events` muestra las peticiones HTTP, bytes y errores por operación, y `usage` los totales de herramientas, tiempo, bytes y coste. Una pausa o error no guarda lotes parciales. Repetir la búsqueda conserva la primera ficha del mismo encargo y URL. Para contrastar cambios del catálogo, crear otro encargo.

#### Fuentes y vías manuales

- [IDEmallorca, Consell de Mallorca](https://ide.conselldemallorca.net/imgsrv/rest/services/cim?f=pjson): `ImageServer` de mosaicos de Mallorca (`fotoAAAA`). Consulta pública sin clave. Comprobar autoría y condiciones con el Consell si `licenseInfo` está vacío. El [visor](https://cim.conselldemallorca.net/apps/imgmca/) permite contrastar el sector manualmente.
- [IDEIB, Govern de les Illes Balears](https://ideib.caib.es/geoserveis/rest/services/imatges?f=pjson): `MapServer` de fotos y ortofotos (`GOIB_Foto_AAAA_*`, `GOIB_Ortofoto_AAAA_*`), regionales o parciales. Revisar `info/iteminfo` y el índice de vuelo. La [ficha consultada](https://ideib.caib.es/geoserveis/rest/services/imatges/GOIB_Ortofoto_1984_IB/MapServer/info/iteminfo?f=pjson) indica CC BY-SA sin concretar versión. No se generaliza esa licencia a otras capas ni se concede permiso automático.
- [Archivo Municipal de Palma](https://arxiu.palma.es/qui-som-): inventarios, fondo fotográfico y consulta en sala de licencias de obras (1900–1991) y actividades (1900–1996). No se verificó una API espacial equivalente. [Pedir cita](https://arxiu.palma.es) indicando variantes del vial, cruces y años. Anotar signatura, sector, fecha del plano frente a la del expediente y condiciones de reproducción. Sin autorización, conservar solo la ficha en las notas de revisión. Importar un archivo local con `job import --file ... --authorize` únicamente si se ha confirmado su uso.

Se eligieron los dos primeros por sus directorios estructurados, envolventes WMS y fichas accesibles sin credenciales ni pago. La consulta pública no acredita por sí sola el derecho de reutilización.

#### Comprobación fuera de CI (21-12-2026 UTC, no es el piloto #13)

En el workspace independiente `check11.uP0Q1SxY`, IDEmallorca devolvió dos candidatos (1968 y 1973, 5 peticiones, 13.048 bytes). IDEIB devolvió uno (3 peticiones, 15.525 bytes): año nominal 1984, descripción con 1989–90, sin periodo asignado. `job reference 1 3` produjo una referencia `reference_only` con fecha y hash nulos. Total: 2 herramientas, 8 peticiones, 28.573 bytes de metadatos, 4,326 s activos, 0 €, ningún original ni llamada al modelo. Son resultados de servicios vivos, no expectativas de las pruebas offline.

### Recortes WMS del Área aprobada (#14)

En otro workspace, sigue la búsqueda cartográfica anterior. Vuelve a ejecutar `rp init` en catálogos existentes para añadir `map_crop`. La adquisición de recortes, la evaluación visual y sus pruebas necesitan Pillow (`python3 -m pip install Pillow` en el entorno activo). No se descargan mosaicos ni se sigue ninguna URL indicada por una ficha o respuesta WMS.

El operador debe comprobar los derechos de **esa capa** antes de adquirirla. La ficha pública no basta. Conserva fuera del repositorio un JSON con estos campos exactos. Ejemplo ficticio, no es una autorización real:

```json
{
  "job": 1, "candidate": 42, "provider": "idemallorca",
  "service": "cim/foto2000", "layer": "foto2000",
  "license": "Contrato de investigación 123, cláusula 4",
  "attribution": "Archivo de ejemplo", "authority": "Permiso firmado 123, expediente local",
  "uses": ["local_research"]
}
```

Usa los IDs de `job status`, el `service` de la ficha y el `Name` de la capa en `GetCapabilities`, no el título. Con permiso documentado, ejecuta `rp job crop 1 42 --layer foto2000 --grant permiso.json --authorize`. El backend comprueba la correspondencia y registra la declaración antes de contactar al servicio. No autentica documentos legales. Sin ambos requisitos o con campos incompletos, solo registra `reference_only`, sin pedir imagen. Una referencia previa se conserva aparte. El nuevo `evidence_id` apunta al recorte `restricted`: solo investigación local, sin transferencia, publicación ni Observaciones automáticas.

`rp evidence show ID_EVIDENCIA` devuelve `crops` por Candidato con fecha UTC, ficha, vuelo nominal y discrepancias, permiso, URL, parámetros y cuadrícula. Se guarda el PNG recibido sin modificar en `blobs/SHA256`. Es una representación WMS, no el fotograma original. La envolvente rectangular incluye terreno exterior al polígono. Se envía en EPSG:4326, orden WMS 1.3.0 sur, oeste, norte, este. `bbox_xy` usa oeste, sur, este, norte. `transform` sigue el orden GDAL (esquina superior izquierda, pasos de columna y fila, norte arriba). Los pasos en grados por píxel corresponden a la salida de 1024 × 1024, no a la resolución nativa, desconocida. No se recorta de nuevo ni se cambia de CRS si el servicio no admite la cuadrícula. Una zona en blanco o sin cobertura no demuestra ausencia histórica.

Cada intento consume una herramienta y hasta dos llamadas HTTP a coste remoto cero. Consulta `job status` para ver bytes, tiempos y errores. Tras `paused_limit`, repite el mismo comando ampliando el límite indicado, por ejemplo `--download-bytes 1000000`. Una adquisición confirmada no se repite. Se admite una capa por Candidato. `rp job cancel 1` detiene la recogida.

#### Comprobación fuera de CI (21-12-2026 UTC)

En `check14.tiO4oqaN`, independiente de #13, las dos búsquedas consumieron 28.573 bytes en 4,461 s y encontraron tres fichas. Se verificaron aparte las capacidades WMS 1.3.0 de las capas `foto1968` y `foto1973` de IDEmallorca y `0` del servicio `GOIB_Ortofoto_1984_IB` de IDEIB. Las tres anunciaron PNG y EPSG:4326. IDEIB declaró máximos de 4096 × 4096 e IDEmallorca no declaró máximos. Sin autorización documentada, se bloqueó la adquisición: cero `GetMap` reales. La aceptación efectiva del tamaño y la cobertura quedan sin comprobar.

### Regiones georreferenciadas (#20)

```bash
rp job regions 1 42 --tile-size 256
rp job regions 1 42 --tile-size 256 --region ID_REGION
```

Usa el ID del Encargo y el del Candidato con recorte WMS confirmado. El comando verifica el permiso de adquisición, la pertenencia al Encargo y el SHA-256 del original. Devuelve metadatos, no imágenes. No requiere red, no consume llamadas ni presupuesto del Encargo y no modifica el Catálogo ni el original. Tampoco concede permisos de análisis, derivados, transferencia o publicación.

- `window = [columna, fila, ancho, alto]` usa píxeles del PNG original. El origen es la esquina superior izquierda `(0, 0)`, las columnas crecen hacia el este y las filas hacia el sur. Los bordes derecho e inferior se excluyen. El centro del píxel `(c, f)` está en `(c + 0.5, f + 0.5)`.
- La cuadrícula se recorre por filas, de izquierda a derecha. `--tile-size` es el lado máximo en píxeles (256 por defecto) y las últimas ventanas se acortan si la dimensión no es divisible. Se comprueba un máximo de 4096 ventanas antes de filtrar. No se redimensiona ni se añade relleno. `view_to_original` en orden GDAL solo aplica el desplazamiento de la ventana. `grid.transform` lleva los píxeles originales a `bbox_xy` en EPSG:4326 (longitud, latitud), no en el orden latitud, longitud de la petición WMS. Esto describe la cuadrícula de salida, no la precisión ni la resolución nativa.
- La región solo contiene píxeles cuya celda completa queda dentro del polígono aprobado. Se excluyen los que tocan el límite, los agujeros y las ventanas sin píxeles incluidos. Para inspeccionarla, abre `blobs/SHA256` y localiza `window`. `included_spans` enumera, por fila local, intervalos de columnas `[inicio, fin)` que se pueden localizar. Todo lo demás queda fuera, aunque esté dentro de `bbox_xy`. La envolvente de una ventana no describe la geometría de un objeto ni acredita presencia o ausencia histórica.
- Para reanudar #17, conserva el Encargo, Candidato, tamaño e ID de región. Repetir la partición de la misma adquisición con los mismos parámetros devuelve el mismo orden e IDs. Dos adquisiciones que compartan SHA-256 no comparten IDs. El backend resuelve los IDs en la partición solicitada y `Region.locate` rechaza coordenadas en píxeles excluidos. Si un adaptador posterior cambia tamaño o añade relleno, debe conservar su transformación inversa a píxeles originales y aplicar la exclusión antes de utilizar una ubicación. Generar estas regiones no ejecuta #17.

### Evaluación visual local (#19)

```python
from retropalma.visual import assess_visual

report = assess_visual(original, region=(0, 0, 512, 512))  # original: bytes PNG o JPEG
```

Omite `region` para evaluar la imagen completa. Coordenadas en píxeles del archivo sin rotación EXIF, desde arriba a la izquierda, con derecha e inferior excluidas. Solo para contenido autorizado para inspección local. No escribe derivados ni modifica el original. El informe registra SHA-256 de los bytes completos, región, versión, parámetros, transformaciones en memoria y regla de máscara reproducible. Se excluye alfa cero y, únicamente si la Fuente lo declara, un color exacto `nodata=(r, g, b)`. Para medir contraste, cobertura útil y bordes se exige además alfa ≥ 32/255: por debajo, incluso el máximo contraste sobre fondo constante aporta menos de 32 niveles. No se cuentan saltos a través de píxeles excluidos. El rectángulo con alfa 1/255 pasa a revisión por baja opacidad, no se considera transparente del todo.

Solo `ready` permite intentar lectura (`attempt_reading`), nunca concede permiso de uso. `review` requiere revisión manual. `uninterpretable` bloquea la lectura por datos ausentes, error de decodificación, máscara vacía o igualdad exacta de todos los canales RGBA válidos. `reasons` permite registrar el motivo en #17. Ningún estado acredita veracidad ni ausencia de construcciones.

Calibración de `visual/2` con [controles propios](tests/test_visual.py) de 128 × 128 y su cuadrante superior izquierdo, sin la reserva de #21. Mediciones en imagen completa con Pillow 12.1.1:

- El rectángulo claro tiene 256 saltos adyacentes de 128 niveles de luminancia. Con desenfoque gaussiano de radio 3 el salto máximo baja a 16, pero alcanza 61 a cuatro píxeles. Se usa 32 para separar bordes fuertes de transiciones suaves. Se exigen ocho saltos para que un píxel aislado (hasta cuatro) no baste.
- La razón entre diferencias medias absolutas a uno y cuatro píxeles es 0,24 en ambos rectángulos y 0,25 en la rampa. Con menos de ocho bordes, razón ≤ 0,45 y salto ancho ≥ 32 sugieren desenfoque. La rampa (salto ancho 4) queda como poca textura.
- Para detectar ruido se cuentan cambios de al menos 8 niveles, sin exigir los 32 de un borde fuerte. Con semilla 19, el ruido amplio y el moderado (96–147) tienen razones de 0,995 y 0,996 y densidades de cambio del 94 % y 73 %, frente al 0,8 % del rectángulo claro. Con 32 niveles, el ruido moderado solo daba un 15 %. Se marca posible ruido desde una razón de 0,8 y una densidad del 25 % conjuntamente.
- El detalle tenue tiene rango 8 frente a 128 del claro. Por debajo de 24 se revisa por bajo contraste. También se revisan menos de 64 píxeles útiles, menos de media región con cobertura útil o falta de pares a cuatro píxeles. Son límites conservadores de desarrollo, no garantías sobre fotografías reales.

Falsos descartes: la rampa, el detalle tenue y una estructura clara con solo un 37,5 % de cobertura siguen siendo visibles, pero se retienen para revisión. Una textura fina puede parecer ruido. Una máscara que dibuje una silueta sobre un único color válido se considera uniforme. Conviene revisar el original y la máscara antes de descartar esa información.

### Propuestas visuales WMS (#17)

Ejecuta `rp init` también en workspaces anteriores. Usa un Encargo FMM pendiente. Termina primero la recogida de fichas y los `job crop` de #14. Si falta autorización, `rp job crop 1 42 --layer foto2000` conserva solo la referencia y avisa sin GetMap. No se consulta GitHub durante la ejecución. La lectura visual no descarga imágenes ni pesos, no llama al agente textual ni transfiere datos.

Para cada adquisición autorizada, registra una declaración adicional. Ejemplo **ficticio**, no es un permiso para una capa real. Copia `job`, `candidate`, `provider`, `service`, `layer` y `evidence_id` de la adquisición. Documenta los usos adicionales con su propia fuente:

```json
{
  "job": 1, "candidate": 42, "provider": "idemallorca", "service": "cim/foto2000",
  "layer": "foto2000", "evidence_id": "sha256-REEMPLAZAR",
  "license": "Licencia de prueba", "attribution": "Autor del control",
  "authority": "Autorización de prueba, apartado 2",
  "uses": ["analysis", "derivatives", "internal_proposals"]
}
```

Se requieren los tres usos para preparar la vista enmascarada, analizar y conservar la interpretación. Añade `publish_data` solo con autorización para publicar los datos revisados. No autoriza a distribuir la imagen. `job visual-rights` sustituye la declaración anterior de ese Candidato, no suma permisos. La última decisión y su historial se conservan en `job status`. El backend valida la correspondencia, no la autenticidad legal. Revocar: `rp job visual-rights 1 42 --revoke 'Fin de vigencia'`. No modifica Snapshots anteriores.

```sh
rp job visual-rights 1 42 --grant permiso-visual.json
# Solo controles propios con franjas blancas. Nunca evaluar historia con el simulador.
rp job run 1 --model visual-simulated
# Si se pausó por llamadas, ampliar explícitamente el límite total:
rp job resume 1 --model visual-simulated --model-calls 45
rp job status 1
rp job regions 1 42 --region "$REGION" --preview
```

`--preview` devuelve un PNG RGBA en `png_base64` para inspección local, no modifica el original. La región de 256 × 256 usa la máscara de #20. Se evalúa con #19 antes de inferir. Solo `ready` pasa al modelo, con el exterior en gris. La respuesta señala un píxel local `[x,y]` desde arriba a la izquierda. Suma el origen de `window` para localizarlo en el original. `location` es el centro de la celda en longitud/latitud. El sector es la ventana de cuadrícula, no una parcela confirmada. El modelo solo propone franjas o contornos angulares y su posible interpretación, o se abstiene. La fecha procede de la ficha, nunca se convierte en vigencia. Comprueba en el original el punto, rasgo, interpretación, fecha e incertidumbre antes de usar `proposal review` (abajo).

`job status` actualiza `reports/job-1-visual.md` con avisos y Huecos internos, incluso sin inferencias. Si se cancela durante una llamada se descarta su respuesta. Las pausas se reanudan con el mismo adaptador. `snapshot publish 1 --crs EPSG:4326` requiere al menos una aceptación o corrección publicable. Solo exporta datos y referencias, sin PNG ni decisiones visuales excluidas.

#### Comprobación real fuera de CI (procedimiento, no resultado)

En un workspace separado, usa una adquisición autorizada y los pesos 4B locales de [#21](research/vision-comparison.md), revisión `2fd8dacbdb8f1e54b8c005f081ec5bf79c56376b`. Prepara el entorno de #21. Para #18 aplica el [control de memoria y disco con supervisión](research/vision-protocol.md#preparación-y-ejecución-de-18-en-m1) antes y durante la inferencia. En M1, con la red bloqueada, sustituye el `run` simulado por:

```sh
sandbox-exec -p '(version 1)(allow default)(deny network*)' env HF_HUB_OFFLINE=1 \
  "$D/venv/bin/python" -m retropalma research --workspace "$WS" job run 1 \
  --model visual-local --weights "$PESOS_4B"
```

Para reanudar usa `job resume` con los mismos argumentos y el límite aprobado. Verifica SHA-256, modelo y revisión, llamadas y coste, puntos frente a la vista, abstenciones, falsas lecturas y exclusiones tras revisión. El adaptador comprueba los pesos antes de cargarlos. No hay sustitución automática si faltan o falla MLX. Los controles de #21 no validan este nuevo prompt ni el piloto. Prueba offline sin pesos: `python3 -m unittest discover -s tests -p test_search.py -k visual`.

### Paquete de evaluación FMM (#9)

El [paquete FMM](research/FMM/README.md) fija el Área de investigación, la entrada del agente y el protocolo de revisión. La línea base y el [veredicto de 0A (#10)](research/FMM/veredicto-0a.md) son solo para revisión, después de cerrar la recogida.

### Derechos y transferencias

`evidence show foto` muestra sus metadatos y el motivo de la restricción. Una Evidencia `reference_only` no tiene original. Para limitar el uso de una Evidencia ya adquirida, el operador puede marcarla como `private`, `restricted` o `unknown`. La restricción no borra el original local ni los Snapshots anteriores. Impide crear nuevas Propuestas, publicar las existentes o transferir el original, incluso con una autorización previa.

```sh
python3 -m retropalma research --workspace data/demo evidence restrict nota private --reason "Archivo familiar"
python3 -m retropalma research --workspace data/demo job create --fixture
python3 -m retropalma research --workspace data/demo job authorize-transfer 1 acta
```

Sustituye `1` por el identificador del encargo. Solo el operador puede autorizar un original `cleared` para un encargo `pending`, `paused_limit` o `failed`. La autorización se vincula al SHA-256 y no realiza ningún envío. El backend comprueba los derechos y el hash antes de cada llamada remota. `job status` muestra proveedor, modelo, Evidencia y resultado (`denied`, `authorized`, `sent` o `failed`). Los adaptadores remotos reciben solo el original autorizado, su identificador y los nombres de herramientas registradas, no el historial completo. La CLI solo habilita inferencia simulada o local. Las pruebas de transferencia usan un proveedor simulado sin red.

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

#### Huecos de cobertura (`schema_version: 2`)

`report generate` y `snapshot publish` calculan `gaps` para un solo Encargo y lo muestran también en Markdown. Un Hueco no es una Observación, no demuestra ausencia histórica y no permite publicar sin Observaciones. `[]` significa **sin Huecos registrados**, no cobertura completa certificada. El número de esquema es independiente de la versión de cada publicación; no se reescriben JSON ni informes anteriores.

- `status: pending` indica **cobertura pendiente de verificar**, no una Propuesta. Incluye `job_id`, `layer`, `sector`, `period` del Encargo, `reason` y `action`. En el Archivo sintético, una consulta `list_gaps` o `generate_report` ejecutada con éxito activa una única comprobación de la parcela 2. El backend vuelve a comprobar el plano autorizado; no copia la respuesta del modelo. Aceptar el edificio A no resuelve esa parcela. Para investigarla, contrasta otra fuente y revisa por separado las nuevas Propuestas. No hay cierre automático ni una decisión de revisión sobre el aviso.
- En visión, sin permiso vigente de publicación se agrupan las limitaciones en un solo aviso con capa y sector `null`, sin identificar imágenes, regiones, Propuestas ni motivos internos. Con permiso por adquisición se puede indicar capa y sector WMS verificados y un motivo normalizado. El periodo no fecha la imagen. El informe visual operativo sigue siendo interno.
- Los Huecos por decisión humana textual conservan `proposal_id` y `description` (motivo); los manuales añaden ámbito e `interval`, que puede ser desconocido. En visión, `status: unresolvable` conserva ámbito, motivo de revisión y acción solo con autorización de publicación, sin exportar la Propuesta ni su interpretación. Usa motivos aptos para publicación. Una nueva revisión sustituye a la anterior solo en salidas futuras.

Pruebas offline en espacios de trabajo temporales (instalar Pillow previamente para el contrato WMS):

```sh
python3 -m unittest discover -s tests -v
```
