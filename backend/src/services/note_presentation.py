"""Project legacy import annotations into business notes, without changing history.

Only recognised marker syntax is removed; ordinary words, identifiers, user
notes and functional API tokens are not globally redacted.
"""
import json
import re
from dataclasses import dataclass
from starlette.concurrency import run_in_threadpool

MARKER = re.compile(r'\b(?:MO_PHONG(?:_KIEM_THU(?:_KHOA_LUAN)?)?|PURCHASE_BATCH_V\d+|THESIS_SIM_[A-Z0-9_]+|TEST_ONLY|TEST_FIXTURE)\b', re.I)
HASH = re.compile(r'\b(?:SOURCE_)?SHA256\s*[=:]\s*[0-9a-f]{64}\b', re.I)
ASSIGNED = re.compile(r'\b(?:DATASET|BATCH_ID|IMPORT_RUN_ID|TEST_FIXTURE|TEST_ONLY)\s*[=:]\s*[A-Z0-9_.:/-]+', re.I)
REFERENCE = re.compile(r'\b(?:B2PN|B2PO|SIMPN|SIMPO|SIMLOT|SIMCOUNT|SIMOPEN|SIMGD)[A-Z0-9_-]+\b', re.I)
DISPLAY_FIELDS = {'ghi_chu', 'ghi_chu_tu_choi', 'ghi_chu_danh_gia', 'ly_do', 'ly_do_tu_choi',
    'ly_do_khong_nhan', 'note', 'notes', 'description', 'mo_ta', 'noi_dung', 'tieu_de',
    'message', 'msg', 'detail', 'error', 'warning', 'warnings', 'canh_bao', 'thong_bao', 'dien_giai', 'source_note', 'ghi_chu_file'}
INTERNAL_FIELDS = {'internal_metadata', 'technical_metadata', 'bo_du_lieu', 'sha256_nguon'}


@dataclass(frozen=True)
class NoteParts:
    business: str | None
    technical: tuple[str, ...] = ()
    simulated: bool = False
    references: tuple[str, ...] = ()


def split_note(value):
    if value is None or not isinstance(value, str):
        return NoteParts(value)
    if not (MARKER.search(value) or HASH.search(value) or ASSIGNED.search(value)):
        return NoteParts(value)
    # This exact generated annotation has no business note. Its historical
    # meaning is exposed by the source label, not by implementation steps.
    if value.strip() == 'MO_PHONG; da hoan thanh; khong tao KHSX/giu nguyen lieu':
        return NoteParts(None, (value,), True)
    technical, refs, kept = [], [], []
    simulated = False
    for piece in re.split(r'(\r?\n|\s*;\s*|\s*\|\s*)', value):
        if re.fullmatch(r'\r?\n|\s*;\s*|\s*\|\s*', piece or ''):
            kept.append(piece)
            continue
        text = piece
        # MO_PHONG used as a word in a user's sentence is not an annotation.
        generated = bool(re.match(r'^\s*MO_PHONG(?=\s+(?:PURCHASE_BATCH_V|THESIS_SIM_|B2PN|B2PO|SIMPN|SIMPO|SIMLOT|SIMGD|SOURCE_SHA256|SHA256)|\s*$|_KIEM_THU)', text, re.I))
        known_suffix = text.strip() == 'Xuat san xuat lich su MO_PHONG'
        found = list(HASH.finditer(text)) + list(ASSIGNED.finditer(text))
        if generated or known_suffix or found or re.search(r'\b(?:PURCHASE_BATCH_V\d+|THESIS_SIM_[A-Z0-9_]+|TEST_ONLY|TEST_FIXTURE)\b', text, re.I):
            technical.extend(match.group() for match in MARKER.finditer(text))
            technical.extend(match.group() for match in found)
            simulated = simulated or bool(re.search(r'\bMO_PHONG|\bTHESIS_SIM_', text, re.I))
            text = HASH.sub('', ASSIGNED.sub('', text))
            text = MARKER.sub('', text)
            if generated:
                refs.extend(REFERENCE.findall(text))
                text = REFERENCE.sub('', text)
            text = text.strip(' \t,[]()')
            if known_suffix:
                text = 'Xuất sản xuất lịch sử'
        kept.append(text)
    if not technical:
        return NoteParts(value)
    # Preserve user text verbatim; trim only separators left at annotation edges.
    business = ''.join(kept).strip(' \t\r\n;|')
    business = re.sub(r'(?:\s*[;|]\s*){2,}', '; ', business)
    return NoteParts(business or None, tuple(technical), simulated, tuple(dict.fromkeys(refs)))


def business_note(value):
    return split_note(value).business


def project_payload(value, field=None):
    if isinstance(value, list):
        output = None
        for index, item in enumerate(value):
            projected = project_payload(item, field)
            if projected is not item:
                if output is None:
                    output = value.copy()
                output[index] = projected
        return value if output is None else output
    if isinstance(value, dict):
        # Copy only changed branches; large forecast/history trees usually need
        # no projection and can be reused without a second full object graph.
        output, simulated, references = None, bool(value.get('du_lieu_mo_phong')), list(value.get('tham_chieu_nguon') or [])
        def assign(key, item):
            nonlocal output
            if key not in value or item != value[key]:
                if output is None:
                    output = value.copy()
                output[key] = item
        for key, item in value.items():
            if key in INTERNAL_FIELDS:
                simulated = simulated or (isinstance(item, str) and split_note(item).simulated)
                if output is None:
                    output = value.copy()
                del output[key]
                continue
            display_field = key in DISPLAY_FIELDS or (key == 'input' and isinstance(value.get('loc'), list) and value['loc'][-1:] and value['loc'][-1] in DISPLAY_FIELDS)
            if display_field and isinstance(item, str):
                if key == 'mo_ta':
                    try:
                        structured = json.loads(item)
                    except (ValueError, TypeError):
                        structured = None
                    if isinstance(structured, (dict, list)):
                        assign(key, json.dumps(project_payload(structured), ensure_ascii=False))
                        continue
                parts = split_note(item)
                simulated = simulated or parts.simulated
                references.extend(parts.references)
                assign(key, parts.business)
            else:
                assign(key, project_payload(item, key))
        if simulated and field not in ('du_lieu_truoc', 'du_lieu_sau', 'mo_ta'):
            assign('du_lieu_mo_phong', True)
        if references:
            assign('tham_chieu_nguon', list(dict.fromkeys(references)))
        return value if output is None else output
    if isinstance(value, str) and field in DISPLAY_FIELDS:
        return business_note(value)
    return value


_PROJECTION_HINTS = tuple(word.encode('ascii') for word in (
    *INTERNAL_FIELDS, 'mo_ta', 'du_lieu_mo_phong', 'tham_chieu_nguon',
    'mo_phong', 'purchase_batch_v', 'thesis_sim_', 'test_only', 'test_fixture',
    'sha256', 'dataset', 'batch_id', 'import_run_id', 'nan', 'infinity',
))
_UNICODE_IGNORECASE = tuple(value.encode('utf-8') for value in ('İ', 'ı', 'ſ', 'K'))


def project_json_body(raw):
    """Preserve projection semantics without walking ordinary forecast JSON.

    Every transformation in project_payload requires one of these keys/markers.
    Escaped keys and Unicode regex case-fold exceptions take the full parser.
    Keeping this CPU work in a worker also avoids walking large trees on ASGI.
    """
    lowered = raw.lower()
    if (b'\\u' not in raw and not any(value in raw for value in _UNICODE_IGNORECASE)
            and not any(hint in lowered for hint in _PROJECTION_HINTS)):
        return raw
    try:
        original = json.loads(raw)
        projected = project_payload(original)
        if projected is not original:
            return json.dumps(projected, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    except (ValueError, UnicodeError):
        pass
    return raw


class BusinessPresentationMiddleware:
    """JSON response boundary, including errors, dashboards and notifications.

    No request bodies, IDs, preview tokens, status enums or database values are
    mutated. Binary/streaming downloads have their own export projection.
    """
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        start, chunks = None, []

        async def project_send(message):
            nonlocal start
            if message['type'] == 'http.response.start':
                headers = dict(message.get('headers', []))
                if b'application/json' in headers.get(b'content-type', b'') and b'content-encoding' not in headers:
                    start = message
                    return
            if start is not None and message['type'] == 'http.response.body':
                chunks.append(message.get('body', b''))
                if message.get('more_body'):
                    return
                raw = b''.join(chunks)
                chunks.clear()
                raw = await run_in_threadpool(project_json_body, raw)
                headers = [(key, item) for key, item in start.get('headers', []) if key not in (b'content-length', b'etag')]
                await send({**start, 'headers': headers + [(b'content-length', str(len(raw)).encode())]})
                await send({**message, 'body': raw})
                return
            await send(message)
        await self.app(scope, receive, project_send)
