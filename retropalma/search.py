from dataclasses import dataclass, field
import http.client
import json
from time import monotonic
import re
from typing import Any, Callable, Protocol
from urllib.parse import unquote, urlencode, urlsplit


@dataclass(frozen=True)
class Candidate:
    title: str
    url: str
    metadata: dict[str, Any] = field(default_factory=dict, hash=False)


Fetch = Callable[[str], bytes]


class SearchProvider(Protocol):
    name: str

    def search(self, query: str, fetch: Fetch) -> list[Candidate]: ...

    def resource(self, url: str) -> str: ...


class LimitReached(Exception):
    pass


@dataclass
class Download:
    remaining: int
    deadline: float
    cancelled: Callable[[], bool]
    received: int = 0
    calls: int = 0

    def _timeout(self) -> float:
        if self.cancelled():
            raise ValueError('Encargo cancelado')
        seconds = self.deadline - monotonic()
        if seconds <= 0:
            raise LimitReached('time_seconds')
        return min(15, seconds)

    def __call__(self, url: str, *, content_type: str | None = None) -> bytes:
        parts = urlsplit(url)
        if parts.scheme != 'https' or not parts.hostname or parts.netloc != parts.hostname:
            raise ValueError('Destino HTTPS inválido')
        if not self.remaining:
            raise LimitReached('download_bytes')
        connection = http.client.HTTPSConnection(parts.hostname, timeout=self._timeout())
        try:
            path = parts.path + ('?' + parts.query if parts.query else '')
            self.calls += 1
            connection.request('GET', path, headers={
                'User-Agent': 'Retropalma/0.1 (https://github.com/dmartorell/retropalma)'})
            with connection.getresponse() as response:
                if response.status != 200:
                    raise ValueError(f'Descarga rechazada: HTTP {response.status}')
                if content_type:
                    mime = (response.getheader('Content-Type') or '').split(';')[0].strip().lower()
                    if mime != content_type:
                        raise ValueError(f'Formato HTTP inesperado: {mime}')
                length = response.length
                if length is not None and length > self.remaining:
                    raise LimitReached('download_bytes')
                data = bytearray()
                while length != len(data):
                    timeout = self._timeout()
                    if connection.sock is not None:
                        connection.sock.settimeout(timeout)
                    if not self.remaining:
                        raise LimitReached('download_bytes')
                    chunk = response.read1(min(65536, self.remaining))
                    if not chunk:
                        break
                    self.received += len(chunk)
                    self.remaining -= len(chunk)
                    data.extend(chunk)
                if not data or (length is not None and length != len(data)):
                    raise ValueError('Descarga vacía o incompleta')
                return bytes(data)
        except (OSError, http.client.HTTPException):
            if monotonic() >= self.deadline:
                raise LimitReached('time_seconds') from None
            raise ValueError('Error de conexión con el proveedor') from None
        finally:
            connection.close()


class Commons:
    name = 'commons'

    def search(self, query: str, fetch: Fetch) -> list[Candidate]:
        params = urlencode(dict(action='query', format='json', generator='allimages',
                                gaiprefix=query, gailimit=5, prop='imageinfo', iiprop='url'))
        data = fetch('https://commons.wikimedia.org/w/api.php?' + params)
        try:
            payload = json.loads(data)
            if 'error' in payload:
                raise ValueError
            if 'query' not in payload and 'batchcomplete' in payload:
                return []
            results = []
            for page in payload['query']['pages'].values():
                title = page['title']
                if not isinstance(title, str) or not title.strip():
                    raise ValueError
                url = page['imageinfo'][0]['url'].split('?')[0]
                results.append(Candidate(title, self.resource(url)))
            return results
        except (KeyError, AttributeError, TypeError, IndexError, ValueError, RecursionError):
            raise ValueError('Respuesta inválida de Wikimedia Commons') from None

    def resource(self, url: str) -> str:
        match = re.fullmatch(r'https://upload\.wikimedia\.org/wikipedia/commons/'
                             r'[0-9a-f]/[0-9a-f]{2}/([^/?#\\\s]+)', url)
        if not match or not url.isascii():
            raise ValueError('URL no permitida para Commons')
        filename = unquote(match[1])
        if filename in ('.', '..') or re.search(r'[/\\\x00-\x1f]', filename):
            raise ValueError('Nombre de recurso no permitido')
        return url
