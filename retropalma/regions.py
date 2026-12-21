"""Deterministic, metadata-only partitions of authorized WMS acquisitions."""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
from typing import Any

from . import jobs, maps, wms


VERSION = 'wms-regions/1'
DEFAULT_TILE = 256
MAX_WINDOWS = 4096
# In original pixel units. Exclude near-boundary footprints rather than round them in.
EPSILON = 1e-7
Span = tuple[int, int]
Window = tuple[int, int, int, int]
Point = tuple[float, float]


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _numbers(value: object, count: int) -> bool:
    return isinstance(value, (list, tuple)) and len(value) == count and all(
        type(n) in (int, float) and -math.inf < n < math.inf for n in value)


@dataclass(frozen=True)
class _Grid:
    width: int
    height: int
    west: float
    north: float
    dx: float
    dy: float

    @classmethod
    def read(cls, grid: dict[str, Any]) -> '_Grid':
        width, height = grid.get('width'), grid.get('height')
        t, bbox = grid.get('transform'), grid.get('bbox_xy')
        if (grid.get('crs') != wms.CRS or not all(type(n) is int and 0 < n <= wms.SIZE
                                                for n in (width, height))
                or not _numbers(t, 6) or not _numbers(bbox, 4)):
            raise ValueError('Cuadrícula WMS inválida')
        assert t is not None and bbox is not None
        west, dx, rx, north, ry, dy = t
        assert isinstance(width, int) and isinstance(height, int)
        w, s, e, n = bbox
        if (not (-180 <= w < e <= 180 and -90 <= s < n <= 90) or rx or ry
                or dx <= 0 or dy >= 0 or 8 * max(math.ulp(w), math.ulp(e)) > EPSILON * dx
                or 8 * max(math.ulp(s), math.ulp(n)) > -EPSILON * dy
                or max(abs((w - west) / dx), abs((e - west) / dx - width),
                       abs((n - north) / dy), abs((s - north) / dy - height)) > EPSILON):
            raise ValueError('Transformación WMS inválida o incompatible con bbox_xy')
        return cls(width, height, west, north, dx, dy)

    def to_world(self, col: float, row: float) -> Point:
        return self.west + self.dx * col, self.north + self.dy * row

    def to_pixel(self, lon: float, lat: float) -> Point:
        return (lon - self.west) / self.dx, (lat - self.north) / self.dy

    def edges(self, geometry: dict[str, Any]) -> list[tuple[Point, Point]]:
        rings = geometry.get('coordinates')
        if geometry.get('type') != 'Polygon' or not isinstance(rings, list) or not rings:
            raise ValueError('Se requiere el polígono aprobado del Encargo')
        edges: list[tuple[Point, Point]] = []
        for ring in rings:
            if (not isinstance(ring, list) or len(ring) < 4 or len(edges) + len(ring) > 4096
                    or ring[0] != ring[-1] or not all(_numbers(p, 2) for p in ring)):
                raise ValueError('Anillo inválido en el Área aprobada')
            points = [self.to_pixel(*p) for p in ring]
            if any(not (-EPSILON <= x <= self.width + EPSILON and
                        -EPSILON <= y <= self.height + EPSILON) for x, y in points):
                raise ValueError('El Área aprobada no coincide con la cuadrícula WMS')
            edges.extend(zip(points, points[1:]))
        xs, ys = zip(*(p for p, _ in edges))
        if max(abs(min(xs)), abs(max(xs) - self.width),
               abs(min(ys)), abs(max(ys) - self.height)) > EPSILON:
            raise ValueError('El Área aprobada no coincide con la cuadrícula WMS')
        return edges


def _scan_row(width: int, row: int, edges: list[tuple[Point, Point]]) -> list[Span]:
    """Fill by even-odd parity, then remove any cell whose footprint meets an edge."""
    center = row + .5
    crosses = []
    blocked = []
    for (x0, y0), (x1, y1) in edges:
        if y0 > y1:
            x0, y0, x1, y1 = x1, y1, x0, y0
        if y1 < row - EPSILON or y0 > row + 1 + EPSILON:
            continue
        if y1 == y0:
            lo, hi = x0, x1
        else:
            slope = (x1 - x0) / (y1 - y0)
            if y0 <= center < y1:
                crosses.append(x0 + (center - y0) * slope)
            lo = x0 + (max(y0, row - EPSILON) - y0) * slope
            hi = x0 + (min(y1, row + 1 + EPSILON) - y0) * slope
        blocked.append((max(0, math.ceil(min(lo, hi) - 1 - EPSILON)),
                        min(width, math.floor(max(lo, hi) + EPSILON) + 1)))
    crosses.sort()
    mask = bytearray(width)
    for left, right in zip(crosses[::2], crosses[1::2]):
        start = max(0, math.ceil(left - .5))
        stop = min(width, math.ceil(right - .5))
        if start < stop:
            mask[start:stop] = b'\x01' * (stop - start)
    for start, stop in blocked:
        if start < stop:
            mask[start:stop] = b'\x00' * (stop - start)
    return [m.span() for m in re.finditer(rb'\x01+', mask)]


def _local_axis(world: float, pixel: float, origin: float, step: float, offset: int) -> float:
    if not math.isfinite(pixel):
        raise ValueError('Píxel excluido o fuera de la región')
    nearest = round(pixel)
    edge = origin + step * nearest
    local_edge = float(nearest - offset)
    # Use the forward transform's representable boundary, not a tolerance that
    # could move a distinct geographic coordinate into an included pixel.
    if world == edge:
        return local_edge
    if (world < edge) == (step > 0):
        return min(pixel - offset, math.nextafter(local_edge, -math.inf))
    return max(pixel - offset, math.nextafter(local_edge, math.inf))


@dataclass(frozen=True)
class Region:
    id: str
    window: Window
    _grid: _Grid
    # Local rows including empty ones. Each span is [start, stop) in local columns.
    included: tuple[tuple[Span, ...], ...]

    def locate(self, col: float, row: float) -> Point:
        """Locate a point in the native window, rejecting excluded pixels and borders."""
        x, y, width, height = self.window
        if (_numbers((col, row), 2) and 0 <= col < width and 0 <= row < height
                and any(start <= col < stop for start, stop in self.included[math.floor(row)])):
            return self._grid.to_world(x + col, y + row)
        raise ValueError('Píxel excluido o fuera de la región')

    def pixel(self, lon: float, lat: float) -> Point:
        """Invert the geographic mapping for coordinates in included pixels."""
        if not _numbers((lon, lat), 2) or not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError('Coordenada geográfica inválida')
        x, y, _, _ = self.window
        grid = self._grid
        col, row = grid.to_pixel(lon, lat)
        local = (_local_axis(lon, col, grid.west, grid.dx, x),
                 _local_axis(lat, row, grid.north, grid.dy, y))
        self.locate(*local)
        return local

    def describe(self, *, inspect: bool = False) -> dict[str, Any]:
        x, y, width, height = self.window
        west, north = self._grid.to_world(x, y)
        east, south = self._grid.to_world(x + width, y + height)
        result = dict(id=self.id, window=self.window, bbox_xy=(west, south, east, north),
                      included_pixels=sum(stop - start for row in self.included for start, stop in row),
                      view_to_original=(x, 1, 0, y, 0, 1))
        if inspect:
            result['included_spans'] = self.included
        return result


@dataclass(frozen=True)
class Partition:
    acquisition: dict[str, Any]
    grid: dict[str, Any]
    tile_size: int
    regions: tuple[Region, ...]

    def region(self, region_id: str) -> Region:
        for region in self.regions:
            if region.id == region_id:
                return region
        raise ValueError('Región inválida o ajena a esta partición del Encargo')

    def describe(self, region_id: str | None = None) -> dict[str, Any]:
        header = dict(version=VERSION, acquisition=self.acquisition, grid=self.grid,
                      tile_size=self.tile_size)
        if region_id is not None:
            return dict(header, region=self.region(region_id).describe(inspect=True))
        return dict(header, regions=[region.describe() for region in self.regions])


def _verify_blob(workspace: Path, digest: str, grid: _Grid) -> None:
    if not re.fullmatch(r'[a-f0-9]{64}', digest):
        raise ValueError('SHA-256 de adquisición inválido')
    with (workspace / 'blobs' / digest).open('rb') as original:
        header = original.read(24)
        if (not header.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR') or len(header) != 24
                or (int.from_bytes(header[16:20], 'big'), int.from_bytes(header[20:24], 'big'))
                != (grid.width, grid.height)):
            raise ValueError('Original incompatible con la cuadrícula WMS')
        actual = hashlib.sha256(header)
        for chunk in iter(lambda: original.read(65536), b''):
            actual.update(chunk)
    if actual.hexdigest() != digest:
        raise ValueError('SHA-256 del original no coincide con la adquisición')


def open_regions(db: sqlite3.Connection, workspace: Path, job_id: int, candidate_id: int,
                 tile_size: int = DEFAULT_TILE) -> Partition:
    """Rebuild without checkpoint writes, image derivatives or model calls."""
    if type(tile_size) is not int or not 1 <= tile_size <= wms.SIZE:
        raise ValueError(f'Tamaño de región fuera de 1..{wms.SIZE}')
    row = db.execute('''SELECT c.*, m.payload AS metadata, mc.payload, mc.acquired_at,
                               e.rights, e.sha256
                        FROM map_crop mc JOIN candidate c ON c.id = mc.candidate_id
                        JOIN catalog_evidence e ON e.id = mc.evidence_id AND e.id = c.evidence_id
                        JOIN candidate_metadata m ON m.candidate_id = c.id
                        WHERE c.job_id = ? AND c.id = ?''', (job_id, candidate_id)).fetchone()
    if row is None or row['rights'] != 'restricted' or not row['sha256'] or row['provider'] not in maps.CATALOGS:
        raise ValueError('Se requiere una adquisición WMS autorizada de este Encargo')
    payload = json.loads(row['payload'])
    grant, grid_data = payload['grant'], payload['grid']
    layer = payload['parameters']['LAYERS']
    item = dict(row, metadata=json.loads(row['metadata']))
    if not isinstance(grant, dict) or not wms.authorized(item, layer, grant):
        raise ValueError('Permiso de adquisición WMS inválido')
    scope = jobs.fmm_scope(db, job_id)
    if scope is None:
        raise ValueError('Encargo sin Área FMM aprobada')
    geometry = jobs.area_geometry(scope)
    grid = _Grid.read(grid_data)
    if math.ceil(grid.width / tile_size) * math.ceil(grid.height / tile_size) > MAX_WINDOWS:
        raise ValueError(f'La partición supera el máximo de {MAX_WINDOWS} ventanas')
    edges = grid.edges(geometry)
    _verify_blob(workspace, row['sha256'], grid)
    acquisition = dict(job=job_id, candidate=candidate_id, evidence_id=row['evidence_id'],
                       sha256=row['sha256'], provider=row['provider'], layer=layer,
                       acquired_at=row['acquired_at'], area_sha256=scope['sha256']['area.geojson'])
    partition_key = _digest([VERSION, acquisition, grid_data, geometry])
    regions = []
    for y in range(0, grid.height, tile_size):
        height = min(tile_size, grid.height - y)
        rows = [_scan_row(grid.width, row, edges) for row in range(y, y + height)]
        for x in range(0, grid.width, tile_size):
            width = min(tile_size, grid.width - x)
            included = tuple(tuple((max(left, x) - x, min(right, x + width) - x)
                                   for left, right in spans if left < x + width and x < right)
                             for spans in rows)
            if any(included):
                window = (x, y, width, height)
                regions.append(Region(_digest([partition_key, window]), window, grid, included))
    return Partition(acquisition, grid_data, tile_size, tuple(regions))
