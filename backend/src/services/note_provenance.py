"""Split newly written annotations atomically; leave existing history untouched."""
import json
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import event, inspect, select
from sqlalchemy.orm import Session
from src.models.note_provenance_model import NoteProvenance
from src.services.note_presentation import split_note, project_payload

NOTE_FIELDS = {'ghi_chu', 'ghi_chu_tu_choi', 'ly_do', 'ly_do_tu_choi', 'ly_do_khong_nhan'}


@event.listens_for(Session, 'before_flush')
def separate_new_notes(db, flush_context, instances):
    pending = db.info.setdefault('note_provenance_pending', [])
    for obj in set(db.new) | set(db.dirty):
        state = inspect(obj)
        if state.mapper.local_table.name in ('note_provenance', 'nhat_ky_hoat_dong'):
            continue
        for field in NOTE_FIELDS & set(state.attrs.keys()):
            if obj not in db.new and not state.attrs[field].history.has_changes():
                continue
            # Editing a legacy note must retain its former source annotation,
            # even when the replacement contains business text only.
            for old in state.attrs[field].history.deleted:
                old_parts = split_note(old)
                if old_parts.technical:
                    pending.append((obj, field, old, old_parts))
            raw = getattr(obj, field)
            parts = split_note(raw)
            if not parts.technical:
                continue
            pending.append((obj, field, raw, parts))
            column = state.mapper.attrs[field].columns[0]
            setattr(obj, field, parts.business if parts.business is not None or column.nullable else '')


@event.listens_for(Session, 'after_flush_postexec')
def preserve_note_sources(db, flush_context):
    for obj, field, raw, parts in db.info.pop('note_provenance_pending', []):
        state = inspect(obj)
        key = str(state.identity[0]) if len(state.identity) == 1 else json.dumps(state.identity, default=str)
        db.connection().execute(NoteProvenance.__table__.insert().values(
            id=uuid4().hex, source_table=state.mapper.local_table.name, source_key=key,
            field_name=field, raw_value=raw,
            technical_metadata=dict(markers=list(parts.technical), simulated=parts.simulated, references=list(parts.references)),
            created_at=datetime.now(timezone.utc),
        ))


@event.listens_for(Session, 'after_rollback')
def discard_note_sources(db):
    db.info.pop('note_provenance_pending', None)


def source_notes(db, table, keys):
    if not keys:
        return {}
    result = {}
    rows = db.execute(select(NoteProvenance.source_key, NoteProvenance.raw_value).where(
        NoteProvenance.source_table == table, NoteProvenance.source_key.in_([str(key) for key in keys]),
    ).order_by(NoteProvenance.created_at, NoteProvenance.id))
    for key, raw in rows:
        result.setdefault(key, []).append(raw)
    return result


def expose_note_source(data, raw_notes=()):
    output = project_payload(data)
    refs = list(output.get('tham_chieu_nguon') or [])
    for raw in raw_notes:
        parts = split_note(raw)
        if parts.simulated:
            output['du_lieu_mo_phong'] = True
        refs.extend(parts.references)
    if refs:
        output['tham_chieu_nguon'] = list(dict.fromkeys(refs))
    return output


def internal_note(db, table, key, fallback):
    """Trusted importer guards can still inspect the exact original annotation."""
    notes = source_notes(db, table, [key]).get(str(key), [])
    return notes[-1] if notes else fallback


def internal_note_sql(alias, table, key_column):
    # All arguments are hard-coded identifiers from trusted importer code.
    return f"COALESCE((SELECT p.raw_value FROM note_provenance p WHERE p.source_table='{table}' AND p.source_key={alias}.{key_column} AND p.field_name='ghi_chu' ORDER BY p.created_at DESC,p.id DESC LIMIT 1),{alias}.ghi_chu)"


def preserve_sql_note(db, table, key, raw, field='ghi_chu'):
    """Equivalent for trusted importers using SQL rather than ORM inserts."""
    parts = split_note(raw)
    if parts.technical:
        db.connection().execute(NoteProvenance.__table__.insert().values(
            id=uuid4().hex, source_table=table, source_key=str(key), field_name=field, raw_value=raw,
            technical_metadata=dict(markers=list(parts.technical), simulated=parts.simulated, references=list(parts.references)),
            created_at=datetime.now(timezone.utc)))
    return parts.business
