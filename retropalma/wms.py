"""Operator-only WMS crops on the approved geographic grid."""
from dataclasses import dataclass
from io import BytesIO
import re
from typing import Any
from urllib.parse import urlencode
import xml.etree.ElementTree as ET

from .maps import BBox, CATALOGS
from .search import Download


SIZE = 1024
CRS = 'EPSG:4326'
FORMAT = 'image/png'


def authorized(item: dict[str, Any], layer: str, grant: dict[str, Any]) -> bool:
    return documented(item, layer, grant, uses=['local_research'])


def documented(item: dict[str, Any], layer: str, grant: dict[str, Any], **scope: object) -> bool:
    expected = dict(job=item['job_id'], candidate=item['id'], provider=item['provider'],
                    service=item['metadata']['service'], layer=layer, **scope)
    fields = {'license', 'attribution', 'authority'}
    if grant.keys() != expected.keys() | fields:
        return False
    if any(type(grant[k]) is not type(v) or grant[k] != v for k, v in expected.items()):
        return False
    unresolved = {'', 'unknown', 'reference_only', 'pending', 'unresolved', 'desconocida', 'pendiente'}
    return all(isinstance(grant[k], str) and grant[k].strip().casefold() not in unresolved for k in fields)


def _check_capabilities(data: bytes, layer: str) -> None:
    try:
        root = ET.fromstring(data)
    except (ET.ParseError, LookupError, UnicodeError) as exc:
        raise ValueError('GetCapabilities inválido') from exc
    if root.tag != '{http://www.opengis.net/wms}WMS_Capabilities' or root.get('version') != '1.3.0':
        raise ValueError('Se requiere WMS 1.3.0')
    formats = root.findall('./{*}Capability/{*}Request/{*}GetMap/{*}Format')
    if not any(fmt.text == FORMAT for fmt in formats):
        raise ValueError('GetMap no admite image/png')
    for dimension in ('Width', 'Height'):
        limit = root.find('./{*}Service/{*}Max' + dimension)
        if limit is not None and int(limit.text or '') < SIZE:
            raise ValueError(f'Cuadrícula incompatible: Max{dimension} inferior a {SIZE}')
    parents = {child: parent for parent in root.iter() for child in parent}
    matches = [node for node in root.findall('./{*}Capability/{*}Layer//{*}Name')
               if node.text == layer and parents[node].tag.endswith('}Layer')]
    if len(matches) != 1:
        raise ValueError('Capa WMS ausente o ambigua')
    node = parents[matches[0]]
    crs: set[str | None] = set()
    constraints: dict[str, str] = {}
    while node.tag.endswith('}Layer'):
        crs.update(e.text for e in node.findall('{*}CRS'))
        for key in ('fixedWidth', 'fixedHeight', 'noSubsets'):
            if key in node.attrib:
                constraints.setdefault(key, node.attrib[key])
        node = parents[node]
    if CRS not in crs:
        raise ValueError(f'Cuadrícula incompatible: falta {CRS}')
    if (constraints.get('noSubsets', '0') not in ('0', 'false') or
            any(int(constraints.get(key, '0')) not in (0, SIZE) for key in ('fixedWidth', 'fixedHeight'))):
        raise ValueError('Cuadrícula incompatible: la capa no permite este recorte')


@dataclass(frozen=True)
class Crop:
    name: str
    endpoint: str
    grant: dict[str, Any]
    grid: dict[str, Any]
    parameters: dict[str, str]

    @classmethod
    def prepare(cls, item: dict[str, Any], bbox: BBox, grant: dict[str, Any]) -> 'Crop':
        root, folder, pattern, kind = CATALOGS[item['provider']]
        service = item['metadata']['service']
        path = f'{service}/{kind}'
        if (not re.fullmatch(folder + '/' + pattern, service) or
                item['url'] != f'{root}/rest/services/{path}/info/iteminfo?f=pjson'):
            raise ValueError('Ficha fuera del catálogo oficial')
        if not re.fullmatch(r'[A-Za-z0-9_.:-]+', grant['layer']):
            raise ValueError('Nombre de capa WMS inválido')
        endpoint = f'{root}/services/{path}/WMSServer'
        west, south, east, north = bbox
        grid = dict(crs=CRS, bbox_xy=bbox, width=SIZE, height=SIZE, native_resolution=None,
                    transform=[west, (east - west) / SIZE, 0, north, 0, (south - north) / SIZE])
        params = dict(SERVICE='WMS', VERSION='1.3.0', REQUEST='GetMap', LAYERS=grant['layer'],
                      STYLES='', CRS=CRS, BBOX=f'{south},{west},{north},{east}', FORMAT=FORMAT,
                      WIDTH=str(SIZE), HEIGHT=str(SIZE), TRANSPARENT='TRUE')
        return cls(item['provider'], endpoint, grant, grid, params)

    @property
    def url(self) -> str:
        return self.endpoint + '?' + urlencode(self.parameters)

    def download(self, fetch: Download) -> bytes:
        try:
            from PIL import Image
        except ImportError as exc:
            raise ValueError('Instala Pillow para validar recortes PNG') from exc
        capabilities = fetch(self.endpoint + '?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetCapabilities')
        _check_capabilities(capabilities, self.parameters['LAYERS'])
        data = fetch(self.url, content_type=FORMAT)
        # Pillow stops at the IEND header, even if its checksum was truncated.
        if not data.endswith(b'\x00\x00\x00\x00IEND\xaeB`\x82'):
            raise ValueError('PNG incompleto o respuesta de servicio')
        try:
            with Image.open(BytesIO(data), formats=['PNG']) as image:
                if image.size != (SIZE, SIZE) or getattr(image, 'is_animated', False):
                    raise ValueError('Dimensiones PNG incompatibles con la cuadrícula')
                image.verify()
            with Image.open(BytesIO(data), formats=['PNG']) as image:
                image.load()
        except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
            raise ValueError('Respuesta PNG inválida o incompleta') from exc
        return data
