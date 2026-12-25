"""Text-only FMM evidence boundary shared by inference, tools and publication."""
import hashlib
from pathlib import Path
import re
import sqlite3
from typing import TypeGuard


EXCERPT = 1000


def original_text(db: sqlite3.Connection, workspace: Path, job_id: int, ref: str) -> str | None:
    row = db.execute('''SELECT e.sha256 FROM reusable_evidence e JOIN candidate c
                        ON c.evidence_id = e.id WHERE c.job_id = ? AND e.id = ?''',
                     (job_id, ref)).fetchone()
    if not row:
        return None
    digest = row[0]
    try:
        data = (workspace / 'blobs' / digest).read_bytes()
    except OSError:
        raise ValueError(f'Original no disponible: {ref}') from None
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'Contenido dañado: {ref}')
    try:
        content = data.decode('utf-8-sig').strip()
    except UnicodeDecodeError:
        return None
    if (not content or content.startswith(('<', '%PDF-', '{', '['))
            or any(not (c.isprintable() or c in '\n\r\t') for c in content)):
        return None
    return content


def text(db: sqlite3.Connection, workspace: Path, job_id: int, ref: str) -> str | None:
    content = original_text(db, workspace, job_id, ref)
    if content and len(content) > EXCERPT:
        # Do not turn a truncated qualification or negation into a literal claim.
        content = content[:EXCERPT + 1].rpartition('\n')[0].strip()
    return content or None


def valid_fields(args: dict[str, object]) -> TypeGuard[dict[str, str]]:
    return all(isinstance(v, str) and v.strip() for v in args.values())


def justification(content: str, args: dict[str, str], periods: dict[str, list[int]]) -> str:
    date, sector, claim = args['date'], args['sector'], args['claim']
    if (claim not in (line.strip() for line in content.splitlines())
            or date not in re.findall(r'\b[0-9]{4}\b', claim)
            or not re.search(r'(?<!\w)' + re.escape(sector) + r'(?!\w)', claim, re.IGNORECASE)
            or not any(c.isalpha() for c in sector)):
        raise ValueError('La cita debe documentar la fecha y el sector')
    period = next((key for key, (start, end) in periods.items() if start <= int(date) <= end), None)
    if not period:
        raise ValueError('Fecha fuera de los periodos de investigación')
    return (f"Fecha: {date} ({period}). Sector: {sector}. {args['justification']} "
            f"Incertidumbre: {args['uncertainty']}. "
            'Cita puntual, sin inferir vigencia.')
