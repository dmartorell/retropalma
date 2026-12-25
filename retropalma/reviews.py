import sqlite3
from typing import Literal

from . import manual, visual_access


ReviewAction = Literal['accepted', 'corrected', 'rejected', 'unresolvable']


def review(db: sqlite3.Connection, proposal_id: str, action: ReviewAction,
           reason: str, corrected_claim: str | None = None, *, confidence: str | None = None,
           uncertainty: str | None = None) -> dict[str, object]:
    reason = reason.strip()
    if not reason:
        raise ValueError('La decisión de revisión requiere un motivo.')
    if action == 'corrected':
        if corrected_claim is None or not corrected_claim.strip():
            raise ValueError('Corregir una Propuesta requiere una afirmación corregida.')
        corrected_claim = corrected_claim.strip()
    elif corrected_claim is not None:
        raise ValueError('Solo una corrección puede incluir una afirmación corregida.')
    if uncertainty is not None and not uncertainty.strip():
        raise ValueError('La incertidumbre no puede estar vacía.')
    if action in ('rejected', 'unresolvable') and (confidence or uncertainty):
        raise ValueError('Solo una observación puede incluir confianza o incertidumbre.')
    proposal = db.execute('SELECT id FROM proposal WHERE id = ?', (proposal_id,)).fetchone()
    if proposal is None:
        raise ValueError(f'Propuesta no encontrada: {proposal_id}')
    with db:
        db.execute('BEGIN IMMEDIATE')
        manual.checked(db, proposal_id)
        visual_access.checked(db, proposal_id)
        decision_id = db.execute('''
            INSERT INTO review_decision(proposal_id, action, reason, corrected_claim,
                                        confidence, uncertainty)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (proposal_id, action, reason, corrected_claim, confidence, uncertainty)).lastrowid
        db.execute('UPDATE proposal SET status = ? WHERE id = ?', (action, proposal_id))
    assert decision_id is not None
    row = db.execute('SELECT * FROM review_decision WHERE id = ?', (decision_id,)).fetchone()
    return dict(row)
