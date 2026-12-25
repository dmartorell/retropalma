# Retropalma · Reanudar el cierre de 0A

**Estado al relevo:** 0A sigue abierta. [#18 concluye por cambio de estrategia](../research/FMM/cierre-18.md), no por validación del modelo. Acordar si abordar #22 o #23. No lanzar agentes ni cerrar issues automáticamente.

## Primeros pasos

1. Lee [AGENTS.md](../AGENTS.md). Desde la raíz ejecuta `git status -sb`, `git log -5 --oneline` y `gh issue list --state open`. Usa el checkout local de `main`: hay commits locales que podrían no estar en `origin/main`.
2. Consulta `gh issue view N --comments` y `gh issue view N` para la tarea elegida. GitHub es la fuente vigente de criterios y dependencias. La [auditoría de 0A](../research/FMM/auditoria-0a.md) es una foto de `adc4891`, anterior a la creación de #22–24, no el informe final. En esa revisión pasaron 80 pruebas offline y se omitieron 4 por pesos locales.
3. Responde en español. El usuario ha preferido GPT-6.3 Astra para los encargos delegados. Confirma antes de delegar en paralelo, hacer commits, cerrar issues o cambiar de fase. Trabajar en local, sin coste remoto ni envío de material privado.

## Pendientes de [#1](https://github.com/dmartorell/retropalma/issues/1)

| Tarea | Siguiente acción |
|---|---|
| [#22 · herramientas](https://github.com/dmartorell/retropalma/issues/22) | Verificar y completar las siete capacidades del ciclo modelo → backend → resultado. Una orden de CLI por sí sola no acredita que exista una herramienta registrada. |
| [#23 · flujo manual](https://github.com/dmartorell/retropalma/issues/23) | Demostrar por CLI importación → Propuesta manual → revisión → informe → Snapshot inmutable con cero llamadas a modelos, incluidos los simulados. Independiente de #22. |
| [#24 · cierre](https://github.com/dmartorell/retropalma/issues/24) | Bloqueada por #22 y #23. Verificar [especificación 0A](specs/phase-0a-research-poc.md) §§13, 17 y 18. Recomendar continuar, corregir o detener. El responsable decide sobre #1 y 0B. |

## #18 · Experimento archivado

El [veredicto inicial](../research/FMM/veredicto-0a-18.md) corresponde al intento **sin inferencia**. La repetición real usó una imagen IDEIB para análisis interno: 8 inferencias, 3 Propuestas, 1 abstención, 4 respuestas inválidas. No extrapolar a P1–P3 las opiniones sobre experimentos posteriores. No hay permiso de publicación de estos resultados ni obligación de generar un Snapshot vacío.

Conservar `~/retropalma-fmm.j9DGs2RG/results/frozen/` intacto. No repetir inferencias ni solicitar revisión de P1–P3. Siguen pendientes y excluidas de publicación. En #24 registrar precisión histórica no evaluada y tiempo de revisión no registrado. La auditoría anterior refleja los criterios previos al cambio.

## Contexto de producto, solo cuando haga falta

- [ADR 0004](adr/0004-historically-grounded-audiovisual-recreation.md) y [MVP](../MVP.md): priorizar el sobrevuelo. Separar ocupación, forma y altura; las estimaciones audiovisuales no cambian la evidencia documental. La IA asiste, no determina la historia.
- [Experimentos y rutas locales](../research/FMM/experimentos-e1-e731.md#cómo-reanudar) y [viabilidad E7](../research/FMM/viabilidad-e7.md): la Carta Històrica aporta grupos o manzanas; Catastro y OSM aportan referencias actuales. El ajuste visual fue prometedor, no demuestra continuidad. Los prototipos privados no son funcionalidades integradas ni entregables de Render.
- Última maqueta: `open ~/retropalma-e731/index.html`. El operador reconoció el barrio y valoró bien la corrección de las torres SO. Su testimonio se limita a presencia en 1984. Los años 1972–1983 son hipótesis, no cortes observados. E7.4 (vuelo cinematográfico) queda propuesto, sin implementar ni elegir el primer vuelo. No sustituye el cierre de 0A.
