import json
from pathlib import Path
import sqlite3
from typing import Any

from . import catalog
from .model import ModelProvider, Step, ToolCall


def _record(db: sqlite3.Connection, job_id: int, **event: object) -> None:
    db.execute('INSERT INTO job_event(job_id, payload) VALUES (?, ?)',
               (job_id, json.dumps(event, ensure_ascii=False)))


def create_fixture(db: sqlite3.Connection) -> int:
    with db:
        job_id = db.execute('''
            INSERT INTO job(area, year_from, year_to, objective, status)
            VALUES (?, 1974, 1978, ?, 'pending')
        ''', ('Sector sintético A', 'Documentar las construcciones de las parcelas 1 y 2')).lastrowid
        assert job_id is not None
        _record(db, job_id, status='pending')
        return job_id


def status(db: sqlite3.Connection, job_id: int) -> dict[str, Any]:
    row = db.execute('SELECT * FROM job WHERE id = ?', (job_id,)).fetchone()
    if row is None:
        raise ValueError(f'Encargo no encontrado: {job_id}')
    job = dict(row)
    job['period'] = [job.pop('year_from'), job.pop('year_to')]
    job['events'] = [dict(json.loads(payload), created_at=timestamp) for timestamp, payload
                     in db.execute('SELECT created_at, payload FROM job_event '
                                   'WHERE job_id = ? ORDER BY id', (job_id,))]
    job['proposals'] = [catalog.show_proposal(db, row[0]) for row in db.execute(
        'SELECT proposal_id FROM job_proposal WHERE job_id = ? ORDER BY rowid', (job_id,))]
    return job


def record_publication(db: sqlite3.Connection, job_id: int, version: int) -> None:
    """Complete the job within the publication transaction."""
    db.execute("UPDATE job SET status = 'completed' WHERE id = ?", (job_id,))
    _record(db, job_id, status='completed', snapshot_version=version)


def _transition(db: sqlite3.Connection, job_id: int, previous: str, target: str) -> None:
    with db:
        changed = db.execute('UPDATE job SET status = ? WHERE id = ? AND status = ?',
                             (target, job_id, previous))
        if not changed.rowcount:
            raise ValueError(f'El encargo {job_id} no está en estado {previous}')
        _record(db, job_id, status=target)


TOOLS = {
    'import_fixture': set(),
    'list_evidence': set(),
    'propose': {'claim', 'justification', 'evidence'},
}


def _execute(db: sqlite3.Connection, workspace: Path, job_id: int,
             call: ToolCall, number: int, permissions: frozenset[str]) -> dict[str, object]:
    if not isinstance(call.tool, str) or call.tool not in TOOLS:
        return {'error': 'Herramienta desconocida'}
    if call.tool not in permissions:
        return {'error': 'Herramienta no autorizada'}
    args = call.arguments
    if not isinstance(args, dict) or args.keys() != TOOLS[call.tool]:
        return {'error': 'Argumentos inválidos'}
    match call.tool:
        case 'import_fixture':
            catalog.import_documents(db, workspace)
            return {'imported': True}
        case 'list_evidence':
            return {'evidence': catalog.list_evidence(db)}
        case 'propose':
            for key in ('claim', 'justification'):
                text = args[key]
                if not isinstance(text, str) or not text.strip():
                    return {'error': f'Texto inválido: {key}'}
            references = args['evidence']
            if (not isinstance(references, list) or not references
                    or not all(isinstance(ref, str) for ref in references)
                    or len(set(references)) != len(references)):
                return {'error': 'Referencias inválidas'}
            for ref in references:
                allowed = db.execute("SELECT 1 FROM evidence WHERE id = ? AND rights = 'cleared'",
                                     (ref,)).fetchone()
                if not allowed:
                    return {'error': f'Evidencia inexistente o no autorizada: {ref}'}
            proposal_id = f'job-{job_id}-{number}'
            db.execute('INSERT INTO proposal(id, claim, justification) VALUES (?, ?, ?)',
                       (proposal_id, args['claim'], args['justification']))
            db.executemany('INSERT INTO proposal_evidence VALUES (?, ?)',
                           [(proposal_id, ref) for ref in references])
            db.execute('INSERT INTO job_proposal VALUES (?, ?)', (job_id, proposal_id))
            return {'proposal_id': proposal_id}
        case _:
            raise ValueError('Herramienta desconocida')


def run(db: sqlite3.Connection, workspace: Path, job_id: int, model: ModelProvider,
        *, permissions: frozenset[str] = frozenset(TOOLS)) -> None:
    _transition(db, job_id, 'pending', 'running')
    history: list[Step] = []
    proposed = False
    for number in range(1, 31):
        call = None
        try:
            call = model.next_call(tuple(history))
            if call is None:
                break
            with db:
                try:
                    json.dumps((call.tool, call.arguments), allow_nan=False)
                except (TypeError, ValueError, RecursionError):
                    result: dict[str, object] = {'error': 'Llamada no serializable como JSON'}
                    tool = call.tool if isinstance(call.tool, str) else None
                    _record(db, job_id, tool=tool, arguments=None, result=result)
                else:
                    result = _execute(db, workspace, job_id, call, number, permissions)
                    _record(db, job_id, tool=call.tool, arguments=call.arguments, result=result)
        except Exception as error:
            if call is None:
                _record(db, job_id, model_error=str(error))
            else:
                _record(db, job_id, tool=call.tool, arguments=call.arguments,
                        result={'error': str(error)})
            _transition(db, job_id, 'running', 'failed')
            raise
        proposed |= 'proposal_id' in result
        history.append(Step(call, result))
    else:
        _record(db, job_id, limit='model_calls')
        _transition(db, job_id, 'running', 'paused_limit')
        return
    _transition(db, job_id, 'running', 'waiting_for_review' if proposed else 'failed')
