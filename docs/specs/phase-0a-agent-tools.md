# Registro de herramientas de 0A · #22

En `c903caf` el ciclo de [§6](phase-0a-research-poc.md#6-autoridad-del-agente-y-herramientas) ya tenía `list_evidence`, `propose` y `propose_text`. `import_fixture` importaba el corpus en bloque. La recopilación por CLI y las salidas de visión y publicación no acreditaban llamadas independientes del modelo.

## Reproducción offline

Desde la raíz, en un workspace nuevo:

```sh
ws=$(mktemp -d)
rp() { python3 -m retropalma research --workspace "$ws" "$@"; }
rp init
rp job create --fixture --tool-calls 2
rp job run 1 --model simulated-tools --authorize-archive
rp job resume 1 --model simulated-tools --authorize-archive --tool-calls 10
rp job status 1
```

`--authorize-archive` habilita en esa ejecución la búsqueda en el índice local del Archivo sintético, la adquisición y el registro de sus documentos autorizados y la elaboración de Propuestas e informes internos. Repetirlo al reanudar. No concede acceso a rutas, URL, originales de otros encargos, publicación ni transferencia. El modelo solo recibe identificadores y resultados estructurados; el backend elige el original y el destino por hash. El perfil no se ofrece a FMM, visión, el modelo local GGUF ni proveedores remotos. No prueba búsquedas en Internet.

## Correspondencia con las pruebas

En [test_agent_tools.py](../../tests/test_agent_tools.py), `test_model_receives_every_result` compara cada evento confirmado con el `Step` de la siguiente inferencia, incluido el informe. `test_cli_resumes_after_acquisition_and_registration` recorre las mismas siete operaciones con dos pausas y comprueba consumo y deduplicación.

| Capacidad | Llamada | Resultado comprobable en `events[].result` |
|---|---|---|
| Buscar Candidatos | `search_candidates(query)` | `candidates`: ID y título del índice sintético |
| Adquirir | `acquire(candidate)` | `candidate`, `sha256`, `reused`; blob local aún sin registrar |
| Registrar Evidencia | `register_evidence(candidate)` | `evidence_id`, `new_evidence`; procedencia en `evidence show plano` |
| Consultar catálogo | `list_evidence()` | `evidence`: solo material registrado para este perfil y Encargo, con la descripción del Archivo incluso al reutilizar contenido o reanudar |
| Proponer Observación | `propose(claim, justification, evidence)` | `proposal_id` pendiente de revisión humana |
| Consultar Huecos | `list_gaps()` | `gaps`: parcela 2, periodo, motivo y acción; ilegibilidad no significa ausencia |
| Generar informe | `generate_report()` | `report`: recuentos del Encargo, Propuestas y Huecos; queda en el evento, no publica un Snapshot |

El informe distingue hallazgos automáticos (`automatic`), archivos locales (`manual`) y URL importadas (`external_references`). `registered` cuenta candidatos vinculados a Evidencia y `reused` los que reutilizaron recursos del catálogo. Solo se devuelven recuentos de procedencia, no nombres, rutas, URL ni contenidos. `test_archive_projects_its_own_metadata_when_another_job_imported_identical_bytes` y `test_archive_report_counts_only_this_jobs_sources_without_disclosing_them` comprueban el aislamiento entre Encargos.

`test_cli_denies_unapproved_and_malformed_calls` inyecta respuestas simuladas en la CLI y verifica rechazos y consumo. `test_candidate_scope_restrictions_and_repeated_calls`, `test_resume_rechecks_grant_and_catalog_scope` y `test_archive_grant_does_not_extend_remote_adapter` cubren aislamiento, revocación y permisos. `test_failed_registration_retries_only_pending_step` daña el blob y comprueba el reintento tras repararlo. [test_jobs.py](../../tests/test_jobs.py) cubre además transferencia, descarga, coste, tiempo y replanificaciones.

Suite sin pesos: `env -u RETROPALMA_GGUF python3 -m unittest discover -s tests -v`.
