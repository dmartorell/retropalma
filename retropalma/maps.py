"""Discovery of public aerial survey metadata. Never request a raster or follow catalog URLs."""
import json
import re
import xml.etree.ElementTree as ET

from .search import Candidate, Fetch


CATALOGS = {
    'idemallorca': ('https://ide.conselldemallorca.net/imgsrv', 'cim', r'foto([0-9]{4})', 'ImageServer'),
    'ideib': ('https://ideib.caib.es/geoserveis', 'imatges',
              r'GOIB_(?:Ortofoto|Foto)_([0-9]{4})_[A-Za-z0-9_]+', 'MapServer'),
}
BBox = tuple[float, float, float, float]
Periods = dict[str, list[int]]


def _extent(xml: bytes) -> BBox:
    box = ET.fromstring(xml).find('./{*}Capability/{*}Layer/{*}EX_GeographicBoundingBox')
    if box is None:
        raise ValueError('Falta la envolvente geográfica WMS')
    west, south, east, north = (float(box.findtext('{*}' + key) or '') for key in (
        'westBoundLongitude', 'southBoundLatitude', 'eastBoundLongitude', 'northBoundLatitude'))
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError('Envolvente geográfica WMS inválida')
    return west, south, east, north


def _years(text: str) -> list[int]:
    # Strip calendar months before interpreting abbreviated year ranges such as 1989-90.
    text = re.sub(r'(?<!\d)(\d{4})[-/](?:0[1-9]|1[0-2])(?:[-/]\d{2})?(?!\d)', r'\1', text)
    years = set()
    for first, last in re.findall(r'(?<!\d)((?:18|19|20)\d\d)(?!\d)(?:\s*[-–/]\s*(\d{4}|\d{2})(?!\d))?', text):
        years.add(int(first))
        if last:
            years.add(int(first[:2] + last if len(last) == 2 else last))
    return sorted(years)


class Maps:
    def __init__(self, name: str, bbox: BBox, periods: Periods):
        self.name = name
        self.bbox = bbox
        self.periods = periods

    def resource(self, url: str) -> str:
        raise ValueError('Solo se admite registrar referencias cartográficas')

    def _period(self, year: int) -> str | None:
        return next((key for key, (start, end) in self.periods.items() if start <= year <= end), None)

    def search(self, query: str, fetch: Fetch) -> list[Candidate]:
        root, folder, pattern, kind = CATALOGS[self.name]
        directory = f'{root}/rest/services/{folder}'
        results = []
        try:
            services = json.loads(fetch(directory + '?f=pjson'))['services']
            if not isinstance(services, list):
                raise ValueError('Listado de servicios inválido')
            for service in services:
                name = service['name']
                match = re.fullmatch(folder + '/' + pattern, name)
                if service['type'] != kind or not match:
                    continue
                nominal = int(match[1])
                period = self._period(nominal)
                if not period:
                    continue
                path = f'{name}/{kind}'
                extent = _extent(fetch(f'{root}/services/{path}/WMSServer?service=WMS&request=GetCapabilities'))
                west, south, east, north = self.bbox
                if extent[0] > east or extent[2] < west or extent[1] > north or extent[3] < south:
                    continue
                url = f'{root}/rest/services/{path}/info/iteminfo?f=pjson'
                info = json.loads(fetch(url))
                title = info['title']
                if not isinstance(title, str) or not title.strip():
                    raise ValueError('Título de ficha inválido')
                years = _years(' '.join([name, title, info.get('snippet', ''), info.get('description', '')]))
                results.append(Candidate(title, url, {
                    'service': name, 'bbox': list(extent), 'crs': 'EPSG:4326',
                    'nominal_year': nominal, 'years_mentioned': years,
                    'date_status': 'nominal' if len(years) == 1 else 'conflicting',
                    'period': period if len(years) == 1 else None,
                    'license': info.get('licenseInfo') or None, 'rights': 'reference_only',
                }))
        except (LookupError, TypeError, json.JSONDecodeError, ET.ParseError, RecursionError) as error:
            raise ValueError(f'Respuesta inválida del catálogo {self.name}') from error
        return results
