"""Adquisiciones sintéticas. Los textos no son datos históricos de Palma."""
from dataclasses import dataclass, replace
from typing import Literal


@dataclass(frozen=True)
class Document:
    id: str
    description: str
    years: tuple[int, int] | None
    coverage: str | None
    source: str
    url: str
    rights: Literal['cleared', 'reference_only']
    original: str | bytes | None
    restriction: str | None = None


ARCHIVE = 'Archivo sintético'
PRESS = 'Hemeroteca sintética'
PARCEL = 'Sector sintético A, parcela 1'
ACT = Document(
    'acta', 'Acta de terminación del edificio A', (1974, 1974), PARCEL,
    ARCHIVE, 'https://archivo.example/acta', 'cleared',
    'Acta sintética de 1974: el edificio A de la parcela 1 se terminó en 1974.',
)
DOCUMENTS = (
    ACT,
    replace(ACT, id='copia', source=PRESS, url='https://prensa.example/copia'),
    Document('plano', 'Edificio A presente. Estado de la parcela 2 desconocido.',
             (1974, 1975), 'Sector sintético A, parcelas 1 y 2',
             ARCHIVE, 'https://archivo.example/plano', 'cleared',
             'Plano sintético de 1974–1975: edificio A en parcela 1. Parcela 2 ilegible.'),
    Document('nota', 'Noticia con fecha de terminación contradictoria', (1978, 1978), PARCEL,
             PRESS, 'https://prensa.example/nota', 'cleared',
             'Nota sintética de 1978: el edificio A de la parcela 1 se terminó en 1977.'),
    Document('foto', 'Fotografía sin permiso de reproducción', None, None,
             ARCHIVE, 'https://archivo.example/foto', 'reference_only', None,
             'Sin permiso de reproducción'),
)

# Casos para revisión posterior, no decisiones ni observaciones aceptadas.
PROPOSALS = (
    ('presencia', 'El edificio A figura en el plano de 1974–1975.',
     'El plano lo identifica en la parcela 1 y el acta respalda su existencia.',
     ('acta', 'plano')),
    ('vacio', 'La parcela 2 estaba vacía.',
     'No se distingue ninguna construcción en la zona ilegible del plano.',
     ('plano',)),
)
