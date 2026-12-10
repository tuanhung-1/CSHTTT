"""Natural-language ERP queries with a validated, permission-aware read executor.

The language model proposes a small JSON plan. Only this module executes it; every
query uses get_list and an explicit field contract. No SQL or writes are accepted.
"""

import calendar
import hashlib
import json
import math
import re
import unicodedata
from copy import deepcopy
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import frappe
from frappe.utils import nowdate

from social_welfare.erp_chat_schema import (
    ACTIONS, CHILDREN, CLASSIFICATIONS, ENTITIES, MAX_DISPLAY, MAX_ROWS,
    NUMERIC_TYPES, OPERATORS, PREFIXES, RELATION_CHAINS, SCALAR_TYPES, STATUSES,
)


class QueryError(Exception):
    """A clarification or permission message safe to display to the caller."""


@dataclass
class Plan:
    doctype: str
    action: str = 'list'
    record: str = ''
    filters: list = field(default_factory=list)
    references: list = field(default_factory=list)
    fields: list = field(default_factory=list)
    metric: str = ''
    group_by: str = ''
    current: bool = False
    on_date: str = ''
    limit: int = 20
    descending: bool = False
    order_by: str = ''


def plain(text):
    text = unicodedata.normalize('NFD', str(text).casefold().replace('đ', 'd'))
    text = ''.join(char for char in text if unicodedata.category(char) != 'Mn')
    for short, long in {'j': 'gi', 'dc': 'duoc', 'bn': 'bao nhieu', 'ko': 'khong', 'k': 'khong'}.items():
        text = re.sub(rf'\b{short}\b', long, text)
    return re.sub(r'\s+', ' ', text).strip()


def contains(text, phrase):
    return bool(re.search(rf'(?<!\w){re.escape(phrase)}(?!\w)', text))


def fields_for(doctype):
    """Intersect our contract with actual field metadata and the caller's field permissions."""
    meta = frappe.get_meta(doctype)
    permitted = set(meta.get_permitted_fieldnames(user=frappe.session.user, permission_type='read'))
    result = {'name': None, 'creation': None, 'modified': None}
    for f in meta.fields:
        if (f.fieldname in ENTITIES[doctype].fields and f.fieldname in permitted
                and f.fieldtype in SCALAR_TYPES and (not f.hidden or f.fieldname == 'reason_summary')):
            result[f.fieldname] = f
    return result


def codes_in(question):
    codes = re.findall(r'(?<![\w])([A-Za-z][A-Za-z0-9_]*(?:-[A-Za-z0-9_]+)+)(?![\w])', question)
    codes += re.findall(r'(?i:\b(?:mã|ma|code|id))\s+([A-Za-z0-9][A-Za-z0-9_.-]*\d[A-Za-z0-9_.-]*|\d+)\b', question)
    return list(dict.fromkeys(codes))


def mentioned_type(question, code):
    known = code_type(code)
    if known:
        return known
    before = plain(question[:question.find(code)]).rstrip()
    matches = [(len(alias), dt) for dt, spec in ENTITIES.items() for alias in spec.aliases
               if re.search(rf'(?<!\w){re.escape(alias)}(?:\s+ma)?\s*$', before)]
    return max(matches)[1] if matches else None


def code_type(code):
    return PREFIXES.get(code.split('-')[0].upper())


def date_range(text, today):
    if 'hom qua' in text:
        value = today - timedelta(days=1)
        return value.isoformat(), value.isoformat()
    if 'hom nay' in text:
        return today.isoformat(), today.isoformat()
    match = re.search(r'\bthang\s+(\d{1,2})(?:[/ -]|\s+(?:nam\s+)?)(20\d{2})\b', text)
    if match:
        month, year = map(int, match.groups())
    elif re.search(r'\bthang\s+(\d{1,2})\b', text):
        month = int(re.search(r'\bthang\s+(\d{1,2})\b', text)[1]); year = today.year
    elif 'thang nay' in text or 'thang truoc' in text:
        value = today.replace(day=1)
        if 'thang truoc' in text:
            value -= timedelta(days=1)
        year, month = value.year, value.month
    else:
        match = re.search(r'\bnam\s+(20\d{2})\b', text)
        if match or 'nam nay' in text or 'nam truoc' in text:
            year = int(match[1]) if match else today.year - int('nam truoc' in text)
            return f'{year}-01-01', f'{year}-12-31'
        return None
    if not 1 <= month <= 12:
        raise QueryError('Tháng cần nằm trong khoảng từ 1 đến 12.')
    return f'{year}-{month:02d}-01', f'{year}-{month:02d}-{calendar.monthrange(year, month)[1]}'


def field_mentions(text, doctype):
    phrases = {
        'member_count': ('thanh vien', 'may nguoi', 'bao nhieu nguoi'),
        'average_income': ('thu nhap',), 'full_name': ('ho ten', 'ten cong dan'),
        'head_name': ('chu ho',), 'address': ('dia chi',), 'household': ('thuoc ho nao',),
        'residential_group': ('to dan pho',),
        'gender': ('gioi tinh',), 'date_of_birth': ('ngay sinh',),
        'assigned_reviewer': ('giao cho ai', 'ai xac minh', 'nguoi xac minh', 'ai phu trach'),
        'decided_by': ('ai duyet', 'ai phe duyet', 'nguoi duyet'),
        'confirmed_by': ('ai xac nhan',), 'policy_version': ('phien ban',),
        'reason_summary': ('vi sao', 'tai sao', 'ly do'), 'reason': ('ly do',),
        'finding': ('ket luan',), 'basis': ('can cu',), 'event_by': ('ai xu ly',),
        'amount': ('so tien', 'bao nhieu tien'), 'paid_on': ('khi nao', 'ngay nao'),
        'workflow_state': ('trang thai', 'buoc nao', 'den dau'),
        'status': ('trang thai',), 'result_status': ('ket qua',),
    }
    return [name for name, aliases in phrases.items() if name in ENTITIES[doctype].fields
            and any(contains(text, alias) for alias in aliases)]


def query_followup(question, context):
    """Change the action on the last query without losing its scope or choosing a row."""
    text = re.sub(r'[^\w\s]', ' ', plain(question))
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'^(?:vay|the|bay gio)\s+', '', text)
    text = re.sub(r'(?:\s+(?:nhe|nha|a|voi|di|duoc khong))+$', '', text)
    subject = r'(?:chung|(?:cac |nhung )?(?:phien ban|ho so|ban ghi|ket qua)(?: do|nay)?|danh sach(?: do|nay)?)'
    listing = bool(re.fullmatch(
        rf'(?:liet ke|ke ten|hien thi)(?: (?:giup|cho|ho) (?:toi|minh))?(?: {subject})?'
        rf'|(?:cho (?:toi|minh) xem|xem)(?: {subject})', text))
    counting = bool(re.fullmatch(
        r'(?:co |tong cong co |tat ca co )?(?:bao nhieu|may)(?: (?:ban ghi|ket qua|phien ban|ho so))?'
        r'|dem(?: lai)?(?: (?:giup|cho) (?:toi|minh))?', text))
    if not listing and not counting:
        return None
    previous = context.get('query')
    if not isinstance(previous, dict):
        raise QueryError('Bạn muốn tra danh sách hoặc số lượng của đối tượng nào? Bạn gửi câu hỏi kèm mã hoặc điều kiện cần tìm nhé.')
    p = validate_plan(deepcopy(previous))
    # An explicit noun must agree with the previous target, otherwise ask instead of guessing.
    if contains(text, 'phien ban') and p.doctype != 'Policy Version':
        raise QueryError('Bạn muốn xem phiên bản của chính sách nào? Bạn cung cấp mã chính sách nhé.')
    p.action = 'list' if listing else 'count'
    p.metric = ''
    p.group_by = ''
    if listing:
        p.fields = []
    return p


def recognize(question, context=None, today=None):
    """Deterministic Vietnamese baseline; semantic planning can refine this plan."""
    text = plain(question)
    today = date.fromisoformat(today or nowdate())
    context = context or {}
    codes = codes_in(question)
    # CN/HG refer to uploaded policy documents, not automatically to ERP records.
    if re.search(r'\b(?:cn|hg)\d+\b', text) and not re.search(r'\b(?:erp|cau hinh|trong he thong)\b', text):
        return None
    if re.search(r'\b(?:dieu kien|thu tuc|giay to|quy dinh|muc tro cap)\b', text) and not (
        codes or re.search(r'\b(?:cau hinh|quy tac|phien ban|chuong trinh|ra soat)\b', text)
    ):
        return None
    # Specific operational topics take precedence over the subject mentioned in them.
    priority = ('Verification History', 'Disbursement', 'Verification Case', 'Eligibility Result',
        'Eligibility Run', 'Approval Batch', 'Household Classification', 'Target Group Assignment',
        'Policy Rule', 'Policy Version', 'Support Application', 'Support Program', 'Target Group',
        'Citizen', 'Household', 'Residential Group', 'Policy')
    doctype = next((dt for dt in priority if any(contains(text, a) for a in ENTITIES[dt].aliases)), None)
    if any(contains(text, a) for a in ('ket qua ra soat', 'ket qua sang loc')):
        doctype = 'Eligibility Result'
    if doctype == 'Citizen' and contains(text, 'ho') and not any(contains(text, a) for a in ('cong dan', 'nguoi dan', 'nhan khau')):
        doctype = 'Household'
    if 'phan loai' in text and any(code_type(c) == 'Household' for c in codes):
        doctype = 'Household Classification'
    if re.search(r'\b(?:thuoc nhom|nhom doi tuong nao)\b', text) and codes:
        doctype = 'Target Group Assignment'
    if ('lich su' in text and 'phan loai' in text):
        doctype = 'Household Classification'
    if not doctype and codes:
        doctype = code_type(codes[0])
    followup = bool(re.search(r'\b(?:nay|do|vua roi|con|tiep|vi sao|tai sao)\b', text))
    if not doctype and followup:
        doctype = context.get('doctype')
    if not doctype:
        return None
    p = Plan(doctype)
    if re.search(r'\b(?:ho so nay|ho nay|nguoi nay|cong dan nay|chuong trinh nay|dot nay|ho nay|ho do|nguoi do)\b', text):
        if not codes and not context.get('record'):
            raise QueryError('Bạn cho mình mã hồ sơ, công dân, hộ hoặc chương trình đang muốn hỏi nhé.')
        if not codes:
            p.references.append({'doctype': context['doctype'], 'record': context['record']})
    for code in codes:
        ref_type = mentioned_type(question, code)
        if not ref_type and doctype == 'Policy Version' and re.search(r'\b(?:bao nhieu|may|cac|nhung) phien ban\b', text):
            ref_type = 'Policy'
        if ref_type == doctype or (not ref_type and len(codes) == 1):
            p.record = code
        elif ref_type:
            p.references.append({'doctype': ref_type, 'record': code})
    if not codes:
        # Preserve accents and spaces in names; resolve duplicates by asking for a code.
        patterns = {
            'Household': r'(?i:chủ hộ|chu ho|gia đình|gia dinh|hộ|ho)\s+([A-ZÀ-Ỹ][\wÀ-ỹ -]+?)(?=\s+(?:có|co|thuộc|thuoc|đang|dang|thu nhập|thu nhap|được|duoc|đã|da|là|la)|[?.!,]|$)',
            'Citizen': r'(?i:công dân|cong dan|người dân|nguoi dan)\s+([A-ZÀ-Ỹ][\wÀ-ỹ -]+?)(?=\s+(?:có|co|thuộc|thuoc|đang|dang|được|duoc|đã|da|là|la)|[?.!,]|$)',
            'Support Program': r'(?i:chương trình|chuong trinh)\s+[“\"]([^”\"]+)[”\"]',
        }
        for source, pattern in patterns.items():
            match = re.search(pattern, question)
            if match:
                if source == doctype:
                    p.record = match[1].strip()
                else:
                    p.references.append({'doctype': source, 'record': match[1].strip()})
    if doctype == 'Household' and any(contains(text, x) for x in ('thanh vien', 'may nguoi', 'bao nhieu nguoi')):
        # The stored member count answers a household detail; a requested list uses Citizen.
        if re.search(r'\b(?:liet ke|danh sach|gom nhung ai|la nhung ai)\b', text):
            p.doctype = doctype = 'Citizen'
            if p.record:
                p.references.append({'doctype': 'Household', 'record': p.record}); p.record = ''
    p.fields = field_mentions(text, doctype)
    # Only aggregations request a metric; detail/list must not silently request denied fields.
    if p.record or p.references:
        p.action = 'detail' if p.record else 'list'
    if re.search(r'\b(?:dem|so luong|bao nhieu|may)\b', text) and not p.record and not (
        'bao nhieu tien' in text or 'so tien' in text or 'thu nhap' in text
        or (p.references and doctype == 'Household' and 'member_count' in p.fields)
    ):
        p.action = 'count'
    if re.search(r'\b(?:tong tien|tong so tien|tong kinh phi|tong da chi|tong chi tra)\b', text):
        p.action = 'sum'
    elif re.search(r'\b(?:trung binh|binh quan cua|binh quan cac)\b', text):
        p.action = 'avg'
    elif 'cao nhat' in text or 'lon nhat' in text:
        p.action = 'max'
    elif 'thap nhat' in text or 'nho nhat' in text:
        p.action = 'min'
    if p.action in ('sum', 'avg', 'min', 'max'):
        p.metric = ENTITIES[doctype].metric
    if re.search(r'\b(?:theo tung|chia theo|nhom theo|thong ke theo)\b', text):
        p.action = 'group'
        if 'trang thai' in text or 'ket qua' in text:
            p.group_by = next((f for f in ('workflow_state', 'result_status', 'status') if f in ENTITIES[doctype].fields), '')
        elif 'to dan pho' in text:
            p.group_by = 'residential_group_ref' if doctype == 'Household' else ''
    if doctype == 'Eligibility Result' and re.search(r'\b(?:vi sao|tai sao|ly do|chi tiet dieu kien)\b', text):
        p.action = 'explain'
    if doctype == 'Approval Batch' and re.search(r'\b(?:danh sach doi tuong|gom nhung ai|chi tiet doi tuong)\b', text):
        p.action = 'children'
    p.current = doctype in ('Household Classification', 'Target Group Assignment') and 'lich su' not in text
    if doctype == 'Support Program' and any(x in text for x in ('dang mo', 'dang dien ra', 'dang trien khai', 'con hieu luc')):
        p.current = True
    if doctype in STATUSES:
        status_field, aliases = STATUSES[doctype]
        matched = [(phrase, value) for phrase, value in aliases.items() if contains(text, phrase)]
        if matched:
            # Longest phrase prevents 'khong du dieu kien' matching ELIGIBLE.
            value = max(matched, key=lambda item: len(item[0]))[1]
            p.filters.append([status_field, '=', value])
    for phrase, value in CLASSIFICATIONS.items():
        if contains(text, phrase):
            if doctype == 'Household':
                p.filters.append(['classification', '=', value])  # resolved through effective history
            elif doctype == 'Household Classification':
                p.filters.append(['classification', '=', value])
            break
    if doctype in ('Household', 'Household Classification') and re.search(r'\bho ngheo\s+(?:va|hoac)\s+(?:ho )?can ngheo\b', text):
        p.filters = [f for f in p.filters if f[0] != 'classification']
        p.filters.append(['classification', 'in', ['Poor Household', 'Near-poor Household']])
    group = re.search(r'\bto dan pho\s*(?:so\s*)?(\d+)\b', text)
    if group and doctype == 'Household':
        p.references.append({'doctype': 'Residential Group', 'record': group[1], 'by_title': True})
    if doctype == 'Citizen':
        if contains(text, 'nu'):
            p.filters.append(['gender', '=', 'Female'])
        elif contains(text, 'nam gioi'):
            p.filters.append(['gender', '=', 'Male'])
        age = re.search(r'\b(duoi|tren|tu|it nhat|toi da)\s+(\d+)\s+tuoi\b', text)
        if age:
            years = int(age[2])
            if years > 150:
                raise QueryError('Tuổi cần nằm trong khoảng từ 0 đến 150. Bạn kiểm tra lại giúp mình nhé.')
            operation = age[1]
            cutoff_year = today.year - years - (1 if operation in ('tren', 'toi da') else 0)
            try:
                cutoff = today.replace(year=cutoff_year)
            except ValueError:
                cutoff = today.replace(year=cutoff_year, day=28)
            p.filters.append(['date_of_birth', {'duoi': '>', 'tu': '<=', 'it nhat': '<=', 'tren': '<=', 'toi da': '>'}[operation], cutoff.isoformat()])
    operator_map = {'duoi': '<', 'nho hon': '<', 'tren': '>', 'lon hon': '>', 'tu': '>=', 'it nhat': '>=', 'khong qua': '<=', 'toi da': '<='}
    if doctype == 'Household':
        income = re.search(r'thu nhap(?: binh quan)?\s+(duoi|nho hon|tren|lon hon|tu|it nhat|khong qua|toi da)\s+([\d.,]+)\s*(trieu|nghin|ngan|dong)?', text)
        if income:
            number = income[2].replace('.', '').replace(',', '.') if income[3] else income[2].replace('.', '').replace(',', '')
            amount = Decimal(number) * {'trieu': 1000000, 'nghin': 1000, 'ngan': 1000}.get(income[3], 1)
            p.filters.append(['average_income', operator_map[income[1]], float(amount)])
        members = re.search(r'\b(duoi|tren|tu|it nhat|co|toi da)\s+(\d+)\s+(?:thanh vien|nguoi)\b', text)
        if members:
            p.filters.append(['member_count', operator_map.get(members[1], '='), int(members[2])])
    # Explicit day used for effective membership/classification, otherwise a date range for the event.
    day = re.search(r'\b(?:ngay|tai)\s+(\d{1,2})/(\d{1,2})/(20\d{2})\b', text)
    effective_households = doctype == 'Household' and any(f[0] == 'classification' for f in p.filters)
    if day:
        try:
            p.on_date = date(int(day[3]), int(day[2]), int(day[1])).isoformat()
        except ValueError as exc:
            raise QueryError('Ngày bạn nhập không hợp lệ.') from exc
        if not p.current and not effective_households:
            p.filters.append([ENTITIES[doctype].date, 'between', [p.on_date, p.on_date]])
    else:
        interval = date_range(text, today)
        if interval:
            if effective_households:
                raise QueryError('Bạn muốn đếm hộ theo phân loại tại ngày nào trong khoảng thời gian đó? Bạn nhập ngày cụ thể giúp mình nhé.')
            if p.current and doctype in ('Household Classification', 'Target Group Assignment'):
                # Historical periods ask for records effective during the period, not
                # merely created then and still effective today.
                p.current = False
                p.filters.extend([['valid_from', '<=', interval[1]], ['valid_to', '>=', interval[0]]])
                if doctype == 'Household Classification':
                    p.filters.extend([['is_legacy', '=', 0], ['is_void', '=', 0]])
                else:
                    p.filters.append(['status', '=', 'ACTIVE'])
            else:
                p.filters.append([ENTITIES[doctype].date, 'between', list(interval)])
    limit = re.search(r'\b(?:top|dau tien|hien thi|liet ke)\s+(\d+)\b', text)
    if limit:
        p.limit = min(max(int(limit[1]), 1), MAX_DISPLAY)
    p.descending = 'moi nhat' in text or 'gan day' in text
    p.order_by = ENTITIES[doctype].date if p.descending else 'name'
    if 'cua toi' in text or 'giao cho toi' in text:
        user_field = {'Verification Case': 'assigned_reviewer', 'Support Application': 'submitted_by',
            'Verification History': 'event_by', 'Eligibility Run': 'started_by'}.get(doctype)
        if user_field:
            p.filters.append([user_field, '=', '__current_user__'])
    if 'da luu tru' in text and 'is_archived' in ENTITIES[doctype].fields:
        p.filters.append(['is_archived', '=', 1])
    return p


def planner_contract():
    contract = {}
    for dt, spec in ENTITIES.items():
        if not frappe.has_permission(dt, 'read'):
            continue
        allowed = fields_for(dt)
        contract[dt] = {'label': spec.label, 'fields': {
            name: {'type': meta.fieldtype if meta else 'Data',
                   'options': meta.options if meta and meta.fieldtype in ('Select', 'Link') else None}
            for name, meta in allowed.items()}, 'date': spec.date,
            'metric': spec.metric if spec.metric in allowed else '', 'statuses': STATUSES.get(dt)}
    return contract


def validate_plan(data):
    if not isinstance(data, dict) or set(data) - set(Plan.__dataclass_fields__):
        raise QueryError('Mình chưa xác định được yêu cầu tra cứu. Bạn nói rõ đối tượng và điều kiện cần tìm nhé.')
    try:
        p = Plan(**data)
    except TypeError as exc:
        raise QueryError('Yêu cầu tra cứu chưa đủ thông tin.') from exc
    if not isinstance(p.doctype, str) or not isinstance(p.action, str) or p.doctype not in ENTITIES or p.action not in ACTIONS:
        raise QueryError('Loại dữ liệu hoặc thao tác này chưa được hỗ trợ trong chat.')
    if (not isinstance(p.record, str) or len(p.record) > 140
            or not isinstance(p.limit, int) or not 1 <= p.limit <= MAX_DISPLAY
            or not isinstance(p.current, bool) or not isinstance(p.descending, bool)):
        raise QueryError('Thông tin tra cứu không hợp lệ.')
    if (not isinstance(p.fields, list) or len(p.fields) > 15 or any(not isinstance(f, str) for f in p.fields)
            or not all(isinstance(v, str) for v in (p.metric, p.group_by, p.order_by))):
        raise QueryError('Danh sách trường tra cứu không hợp lệ.')
    allowed = fields_for(p.doctype)
    for name in [*p.fields, *([p.metric] if p.metric else []), *([p.group_by] if p.group_by else []), p.order_by or 'name']:
        if name not in allowed:
            raise QueryError('Trường được yêu cầu không nằm trong phạm vi chatbot được phép đọc.')
    if not isinstance(p.filters, list) or len(p.filters) > 12 or not isinstance(p.references, list) or len(p.references) > 4:
        raise QueryError('Có quá nhiều điều kiện. Bạn thu hẹp yêu cầu giúp mình nhé.')
    for condition in p.filters:
        if not isinstance(condition, list) or len(condition) != 3:
            raise QueryError('Điều kiện lọc không hợp lệ.')
        name, op, value = condition
        if not isinstance(name, str) or not isinstance(op, str):
            raise QueryError('Điều kiện lọc không hợp lệ.')
        if name == 'classification' and p.doctype == 'Household':
            values = value if isinstance(value, list) else [value]
            if op not in ('=', 'in') or (op == 'in') != isinstance(value, list) or not values or any(v not in CLASSIFICATIONS.values() for v in values):
                raise QueryError('Phân loại hộ cần được xác định rõ.')
            continue
        if name not in allowed or op not in OPERATORS:
            raise QueryError('Điều kiện lọc vượt phạm vi dữ liệu được phép.')
        values = value if isinstance(value, list) else [value]
        if not values or len(values) > MAX_DISPLAY or any(not isinstance(v, (str, int, float, bool)) for v in values):
            raise QueryError('Giá trị lọc không hợp lệ.')
        if (op in ('in', 'between')) != isinstance(value, list) or (op == 'between' and len(value) != 2):
            raise QueryError('Giá trị lọc không đúng định dạng.')
        meta = allowed[name]
        if any(isinstance(v, float) and not math.isfinite(v) for v in values):
            raise QueryError('Giá trị số không hợp lệ.')
        if op == 'like' and not isinstance(value, str):
            raise QueryError('Điều kiện tìm theo chữ cần một chuỗi văn bản.')
        if meta and meta.fieldtype in NUMERIC_TYPES:
            try:
                if any(not Decimal(str(v)).is_finite() for v in values):
                    raise ValueError
            except (ValueError, ArithmeticError) as exc:
                raise QueryError('Trường số cần điều kiện là một số hợp lệ.') from exc
        if meta and meta.fieldtype in ('Date', 'Datetime'):
            try:
                for v in values:
                    date.fromisoformat(str(v)[:10])
            except ValueError as exc:
                raise QueryError('Điều kiện ngày cần dùng định dạng YYYY-MM-DD.') from exc
        if meta and meta.fieldtype == 'Select' and any(str(v) not in (meta.options or '').split('\n') for v in values):
            raise QueryError('Trạng thái được hỏi không tồn tại trong loại hồ sơ này.')
    for ref in p.references:
        if (not isinstance(ref, dict) or set(ref) - {'doctype', 'record', 'by_title'}
                or not isinstance(ref.get('doctype'), str) or ref.get('doctype') not in ENTITIES or not isinstance(ref.get('record'), str)
                or not ref['record'] or len(ref['record']) > 140 or not isinstance(ref.get('by_title', False), bool)):
            raise QueryError('Đối tượng liên kết không hợp lệ.')
    if p.on_date:
        try:
            date.fromisoformat(p.on_date)
        except (ValueError, TypeError) as exc:
            raise QueryError('Ngày tra cứu không hợp lệ.') from exc
    if p.action in ('sum', 'avg', 'min', 'max'):
        if not p.metric or not allowed[p.metric] or allowed[p.metric].fieldtype not in NUMERIC_TYPES:
            raise QueryError('Bạn muốn tính trên trường số nào, chẳng hạn thu nhập hoặc số tiền?')
    if p.action == 'group' and not p.group_by:
        raise QueryError('Bạn muốn thống kê theo trạng thái, chương trình hay tổ dân phố?')
    if p.action in ('explain', 'children') and p.doctype not in CHILDREN:
        raise QueryError('Loại hồ sơ này chưa có phần chi tiết điều kiện hoặc danh sách con để tra cứu.')
    return p


def _rows(doctype, **kwargs):
    if not frappe.has_permission(doctype, 'read'):
        raise QueryError(f'Bạn không có quyền xem {ENTITIES[doctype].label}.')
    allowed = fields_for(doctype)
    queried = [*kwargs.get('fields', []), *(f[0] for f in kwargs.get('filters', []))]
    if any(name not in allowed for name in queried):
        raise QueryError(f'Bạn không có quyền đọc một trường cần thiết để tra {ENTITIES[doctype].label}.')
    rows = frappe.get_list(doctype, limit_page_length=MAX_ROWS + 1, **kwargs)
    if len(rows) > MAX_ROWS:
        raise QueryError(f'Kết quả vượt {MAX_ROWS} bản ghi. Bạn thêm chương trình, thời gian hoặc trạng thái để thu hẹp nhé.')
    return rows


def _resolve(doctype, value, by_title=False):
    allowed = fields_for(doctype)
    spec = ENTITIES[doctype]
    candidates = [f for f in ('name', spec.identifier, spec.title) if f in allowed]
    found = {}
    for name in dict.fromkeys(candidates):
        filters = [[name, '=', value]]
        if 'is_archived' in allowed:
            filters.append(['is_archived', '=', 0])
        for row in _rows(doctype, filters=filters, fields=['name']):
            found[row['name']] = row
    if not found and by_title and spec.title != 'name' and spec.title in allowed:
        # Numeric residential groups are resolved through their title, never through an unscoped lookup.
        for row in _rows(doctype, fields=['name', spec.title]):
            title = plain(row.get(spec.title) or '')
            if title == plain(value) or re.fullmatch(rf'(?:to dan pho|to|nhom)\s*0*{re.escape(value)}', title):
                found[row['name']] = row
    if len(found) != 1:
        if len(found) > 1:
            raise QueryError(f'Có nhiều {spec.label} khớp tên này. Bạn cung cấp mã đầy đủ nhé.')
        raise QueryError(f'Không tìm thấy {spec.label} “{value}” trong phạm vi bạn được xem.')
    return next(iter(found))


def _graph():
    graph = {dt: [] for dt in ENTITIES}
    for dt in ENTITIES:
        for name, meta in fields_for(dt).items():
            if meta and meta.fieldtype == 'Link' and meta.options in ENTITIES:
                graph[dt].append((meta.options, name, True))
                graph[meta.options].append((dt, name, False))
    return graph


def _path(source, target):
    graph = _graph()
    if source == target:
        return []
    chains = [(source, target)]
    chains += [chain for chain in RELATION_CHAINS if chain[0] == source and chain[-1] == target]
    chains += [tuple(reversed(chain)) for chain in RELATION_CHAINS if chain[-1] == source and chain[0] == target]
    for chain in chains:
        path = []
        for current, other in zip(chain, chain[1:]):
            edge = next(((current, other, name, forward) for dt, name, forward in graph[current] if dt == other), None)
            if not edge:
                break
            path.append(edge)
        else:
            return path
    raise QueryError('Hai loại hồ sơ này chưa có liên kết tra cứu rõ ràng. Bạn cung cấp mã hồ sơ trực tiếp nhé.')


def _related_ids(target, reference):
    source = reference['doctype']
    ids = [_resolve(source, reference['record'], reference.get('by_title', False))]
    for current, other, name, forward in _path(source, target):
        if forward:
            rows = _rows(current, filters=[['name', 'in', ids]], fields=['name', name])
            linked = list({row[name] for row in rows if row.get(name)})
            rows = _rows(other, filters=[['name', 'in', linked]], fields=['name']) if linked else []
        else:
            rows = _rows(other, filters=[[name, 'in', ids]], fields=['name'])
        ids = [row['name'] for row in rows]
        if not ids:
            break
    return ids


def _current_filters(doctype, on_date):
    if doctype == 'Household Classification':
        return [['is_legacy', '=', 0], ['is_void', '=', 0], ['valid_from', '<=', on_date], ['valid_to', '>=', on_date]]
    if doctype == 'Target Group Assignment':
        return [['status', '=', 'ACTIVE'], ['valid_from', '<=', on_date], ['valid_to', '>=', on_date]]
    if doctype == 'Support Program':
        return [['active', '=', 1], ['start_date', '<=', on_date], ['end_date', '>=', on_date]]
    if doctype == 'Policy Version':
        return [['status', '=', 'ACTIVE'], ['effective_from', '<=', on_date], ['effective_to', '>=', on_date]]
    return []


def _display(value):
    if value is None or value == '':
        return 'chưa ghi nhận'
    translations = {'Poor Household': 'hộ nghèo', 'Near-poor Household': 'hộ cận nghèo',
        'Normal': 'hộ không nghèo/cận nghèo', 'Male': 'Nam', 'Female': 'Nữ',
        'ELIGIBLE': 'Đủ điều kiện', 'NOT_ELIGIBLE': 'Không đủ điều kiện',
        'NEED_VERIFICATION': 'Cần xác minh', 'PAID': 'Đã chi trả', 'PENDING': 'Chờ chi trả',
        'Household': 'Hộ gia đình', 'Citizen': 'Công dân', 'Both': 'Hộ và công dân',
        'ACTIVE': 'Đang hiệu lực', 'EXPIRED': 'Hết hiệu lực', 'VOID': 'Đã hủy hiệu lực',
        'DRAFT': 'Bản nháp', 'Draft': 'Bản nháp', 'SUBMITTED': 'Đã trình', 'Submitted': 'Đã nộp',
        'APPROVED': 'Đã phê duyệt', 'Approved': 'Đã phê duyệt', 'REJECTED': 'Từ chối', 'Rejected': 'Từ chối',
        'RETURNED': 'Trả lại', 'Returned': 'Trả lại', 'Reviewing': 'Đang thẩm định',
        'Pending Approval': 'Chờ phê duyệt', 'Paid': 'Đã chi trả', 'RUNNING': 'Đang chạy',
        'COMPLETED': 'Hoàn tất', 'FAILED': 'Thất bại', 'CANCELLED': 'Đã hủy', 'QUEUED': 'Chờ chạy',
        'AWAITING_REVIEW': 'Chờ xác minh', 'IN_REVIEW': 'Đang xác minh',
        'CONFIRMED': 'Đã xác nhận', 'NOT_CONFIRMED': 'Không xác nhận', 'INSUFFICIENT': 'Chưa đủ căn cứ',
        'PASS': 'Đạt', 'FAIL': 'Không đạt', 'UNKNOWN': 'Chưa đủ dữ kiện',
        'REQUESTED': 'Đã yêu cầu', 'CLAIMED': 'Đã nhận xử lý', 'CONCLUDED': 'Đã kết luận',
        'CASH': 'Tiền mặt', 'IN_KIND': 'Hiện vật', 'SELECTED': 'Được chọn', 'REMOVED': 'Đã loại'}
    return translations.get(str(value), str(value)).replace('\n', ' ')[:600]


def _reply(answer, **metadata):
    # The checked ERP rendering is already user-facing. Keep it verbatim rather than
    # allowing a second model call to change qualifiers, statuses, or linked records.
    return {'answer': answer, 'sources': [], '_erp_verified': True, **metadata}


def execute(plan):
    p = validate_plan(asdict(plan) if isinstance(plan, Plan) else plan)
    allowed = fields_for(p.doctype)
    spec = ENTITIES[p.doctype]
    filters = []
    on_date = p.on_date or nowdate()
    for name, op, value in p.filters:
        if name == 'classification' and p.doctype == 'Household':
            classes = _rows('Household Classification', filters=[
                *_current_filters('Household Classification', on_date), ['classification', op, value]], fields=['household'])
            filters.append(['name', 'in', list({row['household'] for row in classes})])
        else:
            value = frappe.session.user if value == '__current_user__' else value
            meta = allowed[name]
            # Inclusive end-of-day for Datetime filters.
            if op == 'between' and meta and meta.fieldtype == 'Datetime':
                value = [value[0], value[1] + ' 23:59:59']
            filters.append([name, op, value])
    if 'is_archived' in allowed and not any(f[0] == 'is_archived' for f in filters):
        filters.append(['is_archived', '=', 0])
    record = _resolve(p.doctype, p.record) if p.record else ''
    if record:
        filters.append(['name', '=', record])
    for reference in p.references:
        filters.append(['name', 'in', _related_ids(p.doctype, reference)])
    if p.current:
        filters.extend(_current_filters(p.doctype, on_date))
    selected = p.fields or [name for name in spec.fields if name in allowed][:8]
    selected = list(dict.fromkeys(['name', *selected, *([p.metric] if p.metric else []), *([p.group_by] if p.group_by else [])]))
    order = (p.order_by or 'name') + (' desc' if p.descending else ' asc')
    rows = _rows(p.doctype, filters=filters, fields=selected, order_by=order)
    scope = f'{spec.label}, trong phạm vi bạn được xem'
    if p.current:
        scope += f', còn hiệu lực ngày {on_date}'
    context = {'doctype': p.doctype, 'query': asdict(p), 'result_count': len(rows)}
    if len(rows) == 1:
        context['record'] = rows[0]['name']
    metadata = {'erp_query': {'doctype': p.doctype, 'action': p.action, 'count': len(rows)}, '_erp_context': context}
    if not rows:
        return _reply(f'Không tìm thấy bản ghi phù hợp ({scope}). Điều này không khẳng định hồ sơ không tồn tại ngoài phạm vi bạn được xem.', **metadata)
    if p.action == 'count':
        return _reply(f'Có {len(rows)} bản ghi phù hợp ({scope}).', **metadata)
    if p.action in ('sum', 'avg', 'min', 'max'):
        values = [Decimal(str(row[p.metric])) for row in rows if row.get(p.metric) is not None]
        if not values:
            return _reply('Chưa có giá trị số để tính toán.', **metadata)
        value = {'sum': lambda: sum(values), 'avg': lambda: sum(values) / len(values),
                 'min': lambda: min(values), 'max': lambda: max(values)}[p.action]()
        label = allowed[p.metric].label or p.metric
        operation = {'sum': 'Tổng', 'avg': 'Trung bình', 'min': 'Nhỏ nhất', 'max': 'Lớn nhất'}[p.action]
        answer = f'{operation} {label}: {value:,.2f}; tính trên {len(values)} bản ghi có dữ liệu ({scope}).'
        if p.action in ('min', 'max'):
            answer += '\nMã bản ghi: ' + ', '.join(row['name'] for row in rows if row.get(p.metric) is not None and Decimal(str(row[p.metric])) == value)[:1000]
        return _reply(answer, **metadata)
    if p.action == 'group':
        counts = Counter(_display(row.get(p.group_by)) for row in rows)
        summary = '\n'.join(f'- {key}: {count}' for key, count in counts.most_common(MAX_DISPLAY))
        if len(counts) > MAX_DISPLAY:
            summary += f'\nChỉ hiển thị {MAX_DISPLAY} nhóm có nhiều bản ghi nhất.'
        return _reply(f'Thống kê {len(rows)} bản ghi ({scope}):\n{summary}', **metadata)
    lines = []
    if p.action in ('explain', 'children') and len(rows) != 1:
        raise QueryError('Bạn cung cấp mã một bản ghi cụ thể để xem chi tiết hoặc lý do nhé.')
    for row in rows[:p.limit]:
        parts = [f"{(allowed[name].label if allowed[name] else name) or name}: {_display(row.get(name))}" for name in selected if name != 'name']
        lines.append(f"- {row['name']}: " + '; '.join(parts))
    if p.action in ('explain', 'children'):
        table_field, child_type, child_fields = CHILDREN[p.doctype]
        parent = frappe.get_doc(p.doctype, rows[0]['name'])
        parent.check_permission('read')
        permitted = set(parent.meta.get_permitted_fieldnames(user=frappe.session.user, permission_type='read'))
        if table_field not in permitted:
            raise QueryError('Bạn không có quyền đọc phần chi tiết của hồ sơ này.')
        child_meta = frappe.get_meta(child_type)
        child_permitted = set(child_meta.get_permitted_fieldnames(user=frappe.session.user, permission_type='read', parenttype=p.doctype))
        visible = [name for name in child_fields if name in child_permitted and not child_meta.get_field(name).hidden]
        details = parent.get(table_field) or []
        if not visible:
            raise QueryError('Bạn không có quyền xem các trường chi tiết này.')
        for item in details[:MAX_DISPLAY]:
            lines.append('  ' + '; '.join(f'{child_meta.get_field(name).label or name}: {_display(item.get(name))}' for name in visible))
        if not details:
            lines.append('Chưa có dữ liệu chi tiết được ghi nhận.')
        if len(details) > MAX_DISPLAY:
            lines.append(f'Chỉ hiển thị {MAX_DISPLAY} dòng chi tiết đầu tiên.')
    intro = f'Tìm thấy {len(rows)} bản ghi ({scope}).'
    if len(rows) > p.limit:
        intro += f' Hiển thị {p.limit} bản ghi đầu tiên.'
    return _reply(intro + '\n' + '\n'.join(lines), **metadata)


def _context_key(conversation_id):
    # Include session identity so sign-out/sign-in and separate sessions cannot share a subject.
    session = str(getattr(frappe.session, 'sid', ''))
    digest = hashlib.sha256(f'{session}:{conversation_id}'.encode()).hexdigest()
    return f'social_welfare:erp_context:{digest}'


def _session_context_index():
    return _context_key('__session_index__')


def _session_context_ttl():
    from frappe.sessions import get_expiry_in_seconds

    data = getattr(frappe.session, 'data', None) or {}
    ttl = get_expiry_in_seconds(data.get('session_expiry'))
    if data.get('session_end'):
        end = datetime.fromisoformat(str(data['session_end']))
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        ttl = min(ttl, int((end - datetime.now(timezone.utc)).total_seconds()))
    return max(1, ttl)


def refresh_chat_session():
    """Renew chat context on authenticated activity, using Frappe's session lifetime."""
    if not frappe.session.user or frappe.session.user == 'Guest':
        return
    cache = frappe.cache()
    index = _session_context_index()
    keys = cache.get_value(index, user=True) or []
    if not keys:
        return
    ttl = _session_context_ttl()
    for key in keys:
        cache.expire(cache.make_key(key, user=True), ttl)
    cache.expire(cache.make_key(index, user=True), ttl)


def clear_chat_session(login_manager=None):
    """Discard this login session's contexts when the user logs out."""
    cache = frappe.cache()
    index = _session_context_index()
    for key in cache.get_value(index, user=True) or []:
        cache.delete_value(key, user=True)
    cache.delete_value(index, user=True)


def _remember_context(cache, key, context):
    ttl = _session_context_ttl()
    cache.set_value(key, context, user=True, expires_in_sec=ttl)
    index = _session_context_index()
    keys = cache.get_value(index, user=True) or []
    if key not in keys:
        keys = [*keys, key]
    cache.set_value(index, keys, user=True, expires_in_sec=ttl)


def answer_question(question, model=None, conversation_id=None):
    """Return None only for non-ERP questions, leaving them to the document RAG."""
    cache = frappe.cache()
    key = _context_key(conversation_id) if conversation_id else None
    context = cache.get_value(key, user=True) if key else None
    context = context if isinstance(context, dict) else {}
    try:
        if re.search(r'^(?:hay |vui long |giup toi |giup minh )?(?:xoa|sua|cap nhat|tao moi|phe duyet|chi tra cho)\b', plain(question)):
            return _reply('Chatbot hiện hỗ trợ tra cứu. Bạn thực hiện thay đổi hoặc phê duyệt tại màn hình nghiệp vụ tương ứng nhé.')
        followup = query_followup(question, context)
        plan = followup or recognize(question, context)
        if not followup and model and model.configured:
            from social_welfare.rag_helpers import RAGError

            try:
                candidate = model.plan_erp_question(question, planner_contract(), context,
                    asdict(plan) if plan else None, today=nowdate())
            except RAGError:
                if plan is None:
                    return _reply('Mình chưa thể hiểu yêu cầu tra cứu lúc này. Bạn thử nêu rõ loại hồ sơ, mã và điều kiện cần tìm nhé.')
                candidate = {'route': 'erp', 'plan': asdict(plan)}
            if candidate.get('route') == 'erp':
                if isinstance(candidate.get('clarification'), str) and candidate['clarification']:
                    return _reply(candidate['clarification'][:500])
                plan = validate_plan(candidate.get('plan'))
            elif candidate.get('route') == 'rag':
                if key:
                    cache.delete_value(key, user=True)
                return None
            else:
                raise QueryError('Bạn nói rõ loại hồ sơ và điều kiện cần tra cứu giúp mình nhé.')
        if plan is None:
            if key:
                cache.delete_value(key, user=True)
            return None
        result = execute(plan)
        next_context = result.pop('_erp_context', None)
        if key:
            if next_context:
                _remember_context(cache, key, next_context)
            else:
                cache.delete_value(key, user=True)
        return result
    except QueryError as exc:
        if key:
            cache.delete_value(key, user=True)
        return _reply(str(exc))
