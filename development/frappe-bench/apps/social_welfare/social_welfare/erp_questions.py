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
    child_evaluation: str = ''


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
    codes += [match.upper() for match in re.findall(r'(?<![\w-])H\d+(?![\w-])', question, re.IGNORECASE)]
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
    if re.fullmatch(r'H\d+', code, re.IGNORECASE):
        return 'Household'
    if re.fullmatch(r'CT-(?:CN|HG)\d+', code, re.IGNORECASE):
        return 'Support Program'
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
    """Use the last checked query for short follow-ups without guessing a row."""
    text = re.sub(r'[^\w\s]', ' ', plain(question))
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'^(?:vay|the|bay gio)\s+', '', text)
    text = re.sub(r'(?:\s+(?:nhe|nha|a|voi|di|duoc khong))+$', '', text)
    if (context.get('doctype') == 'Policy' and context.get('record')
            and re.fullmatch(
                r'(?:(?:no|chinh sach (?:nay|do)|ma (?:nay|do)) )?'
                r'(?:ap dung cho|danh cho|ho tro cho) (?:loai )?(?:doi tuong nao|ai)', text)):
        return Plan('Policy', action='detail', record=context['record'], fields=['policy_type'])
    subject = r'(?:thong tin|chung|(?:cac |nhung )?(?:phien ban|ho so|ban ghi|ket qua)(?: do|nay)?|danh sach(?: do|nay)?)'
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


def _operational_followup(question, context):
    text = plain(question)
    record, doctype = context.get('record'), context.get('doctype')
    previous = context.get('query') or {}
    if doctype == 'Eligibility Result' and re.search(r'\b(?:dot nay|dot do)\b', text):
        references = [ref for ref in previous.get('references', []) if ref.get('doctype') == 'Eligibility Run']
        if len(references) == 1:
            doctype, record = 'Eligibility Run', references[0]['record']
    if not record or codes_in(question):
        return None
    if doctype == 'Eligibility Run' and re.search(r'\b(?:dot nay|dot do)\b', text):
        if re.search(r'\b(?:bao nhieu|may)\b', text) and 'du dieu kien' in text:
            return Plan('Eligibility Result', action='count', filters=[['result_status', '=', 'ELIGIBLE']],
                        references=[{'doctype': 'Eligibility Run', 'record': record}])
        if 'ket qua' in text and 'can xac minh' in text:
            return Plan('Eligibility Result', filters=[['result_status', '=', 'NEED_VERIFICATION']],
                        references=[{'doctype': 'Eligibility Run', 'record': record}])
    if doctype == 'Eligibility Result' and re.search(r'\b(?:dieu kien|du kien|vi sao|ly do)\b', text):
        unknown = bool(re.search(r'\b(?:chua du|thieu|khong du) (?:du kien|du lieu|thong tin)\b', text))
        return Plan('Eligibility Result', action='explain', record=record,
                    child_evaluation='UNKNOWN' if unknown else '')
    if doctype in ('Support Application', 'Verification Case') and re.search(r'\b(?:ho so nay|ho so do)\b', text):
        fields = []
        if doctype == 'Support Application':
            fields = [name for phrase, name in (('tien de nghi', 'requested_amount'),
                      ('tien duoc duyet', 'approved_amount')) if phrase in text]
        else:
            fields = [name for phrase, name in (('ket luan', 'conclusion'), ('can cu', 'basis'),
                      ('giao cho ai', 'assigned_reviewer')) if phrase in text]
        return Plan(doctype, action='detail', record=record, fields=fields)
    if doctype == 'Approval Batch' and re.search(r'\b(?:dot nay|dot do)\b', text):
        if 'danh sach' in text or 'liet ke' in text:
            return Plan(doctype, action='children', record=record)
        fields = ['total_beneficiaries', 'status'] if 'bao nhieu' in text else (
            ['total_amount', 'status'] if 'kinh phi' in text or 'tong tien' in text else (
            ['decided_by', 'decided_at', 'status'] if 'ai' in text else []))
        return Plan(doctype, action='detail', record=record, fields=fields)
    if doctype == 'Disbursement' and re.search(r'\b(?:khoan nay|khoan do)\b', text):
        return Plan(doctype, action='detail', record=record, fields=['amount', 'paid_on', 'status'])
    return None


def _residential_list(question):
    """Resolve a named neighborhood through the existing permission-aware link path."""
    text = plain(question).rstrip('.?!')
    match = re.fullmatch(
        r'(?:liet ke|danh sach|hien thi)(?: thong tin)? (?:cua )?(?:(?:cac|nhung) )?'
        r'(ho(?: gia dinh| cong dan)?|cong dan|nguoi dan|nhan khau) '
        r'(?:(?:o|tai|thuoc|trong) )?(?:to dan )?pho (.{1,140})', text)
    if not match:
        return None
    # Keep the original spelling for display and the exact title lookup.
    title = ' '.join(question.strip().rstrip('.?!').split()[-len(match[2].split()):])
    target = 'Household' if match[1].startswith('ho') else 'Citizen'
    return Plan(target, references=[{'doctype': 'Residential Group', 'record': title, 'by_title': True}])


CLASSIFICATION_HISTORY_FIELDS = ('household', 'period', 'classification', 'valid_from', 'valid_to', 'is_void', 'is_legacy')


def _classification_history(question):
    """A history request names the household, not a classification record."""
    match = re.fullmatch(
        r'(?:cho (?:toi|minh) |xem |liet ke )?lich su phan loai (?:cua )?ho(?: gia dinh)? '
        r'(?:ma )?(hg?\d+|hh-[a-z0-9-]+)(?: (?:nay|do))?(?: (?:nhu )?the nao)?',
        plain(question).strip(' -?!.,'))
    if not match:
        return None
    code = match[1].upper()
    short = re.fullmatch(r'HG?(\d+)', code)
    if short:
        canonical = 'H' + short[1].zfill(2)
        if code != canonical and not _rows('Household', filters=[['name', '=', code]], fields=['name']):
            code = canonical
    return Plan('Household Classification', references=[{'doctype': 'Household', 'record': code}],
        fields=list(CLASSIFICATION_HISTORY_FIELDS),
        order_by='valid_from', descending=True)


def is_program_beneficiary_question(question, context=None):
    text = plain(question)
    subject = re.search(r'\b(?:cong dan|nguoi dan|nhung ai|nhung nguoi)\b', text)
    status = re.search(r'\b(?:duoc huong|da huong|du dieu kien|da nhan|da chi tra|can xac minh)\b', text)
    program_context = (context or {}).get('doctype') == 'Support Program' and (context or {}).get('record')
    return bool(subject
            and status
            and (program_context or re.search(r'\bCT-(?:CN|HG)\d+\b', question, re.IGNORECASE)
                 or re.search(r'\b(?:chuong trinh|chinh sach) (?:nay|do)\b', text)))


def _program_beneficiaries(question, context):
    if not is_program_beneficiary_question(question, context):
        return None
    text = plain(question)
    citizen_codes = set(re.findall(r'(?<![\w-])(?:CD|CT)-\d+(?![\w-])', question.upper()))
    codes = [code for code in re.findall(r'\bCT-[A-Z0-9]+(?:-[A-Z0-9]+)*\b', question.upper())
             if code not in citizen_codes or len(re.findall(r'\bCT-[A-Z0-9]+(?:-[A-Z0-9]+)*\b', question.upper())) == 1]
    if len(set(codes)) > 1:
        raise QueryError('Bạn cho mình mã của một chương trình cần tra cứu nhé.')
    program = codes[0] if codes else (
        context.get('record') if context.get('doctype') == 'Support Program' else None)
    if not program:
        raise QueryError('Bạn cho mình mã chương trình cần tra cứu, ví dụ CT-CN01 nhé.')
    program = _resolve('Support Program', program)
    paid = bool(re.search(r'\b(?:da nhan|da chi tra|da huong)\b', text))
    if citizen_codes and not paid:
        if len(citizen_codes) != 1:
            raise QueryError('Bạn cho mình một mã công dân cần kiểm tra nhé.')
        citizen = _resolve('Citizen', next(iter(citizen_codes)))
        runs = _rows('Eligibility Run', filters=[['support_program', '=', program], ['status', '=', 'COMPLETED']],
                     fields=['name', 'started_at'], order_by='started_at desc, name desc')
        context_value = {'doctype': 'Support Program', 'record': program}
        if not runs:
            return _reply(f'Chưa tìm thấy lần rà soát hoàn tất của chương trình {program} trong phạm vi bạn được xem.',
                          _erp_context=context_value)
        if len(runs) > 1 and (not runs[0].get('started_at') or runs[0].get('started_at') == runs[1].get('started_at')):
            return _reply(f'Chưa xác định được lần rà soát gần nhất của {program}. Bạn cho mình mã lần rà soát nhé.',
                          _erp_context=context_value)
        run = runs[0]['name']
        results = _rows('Eligibility Result', filters=[['eligibility_run', '=', run], ['citizen', '=', citizen]],
                        fields=['name', 'result_status'])
        if not results:
            return _reply(f'Không tìm thấy kết quả của công dân {citizen} trong lần rà soát {run} của chương trình {program}, trong phạm vi bạn được xem.',
                          _erp_context=context_value)
        if len(results) != 1:
            return _reply(f'Có nhiều kết quả của công dân {citizen} trong lần rà soát {run}; cần kiểm tra mã kết quả cụ thể.',
                          _erp_context=context_value)
        result = results[0]
        status = result.get('result_status')
        if status not in ('ELIGIBLE', 'NOT_ELIGIBLE', 'NEED_VERIFICATION'):
            raise QueryError('Chưa xác định được trạng thái kết quả rà soát của công dân.')
        status_label = {'ELIGIBLE': 'đủ điều kiện', 'NOT_ELIGIBLE': 'không đủ điều kiện',
                        'NEED_VERIFICATION': 'cần xác minh'}[status]
        intro = (f"Công dân {citizen}, chương trình {program}, lần rà soát hoàn tất gần nhất {run}: "
                 f"{status_label} (kết quả {result['name']}).")
        if status == 'ELIGIBLE':
            return _reply(intro, _erp_fallback=intro, _erp_context=context_value)
        detail = execute(Plan('Eligibility Result', action='explain', record=result['name'],
                              child_evaluation='FAIL' if status == 'NOT_ELIGIBLE' else 'UNKNOWN'))
        answer = intro + '\n' + detail['answer']
        return _reply(answer, _erp_fallback=answer, _erp_context=context_value,
                      _llm_literals=[citizen, program, run, status_label])
    if paid:
        batches = _rows('Approval Batch', filters=[['support_program', '=', program]], fields=['name'])
        records = _rows('Disbursement', filters=[['approval_batch', 'in', [r['name'] for r in batches]],
            ['status', '=', 'PAID']], fields=['citizen']) if batches else []
        label = 'đã được chi trả'
    else:
        runs = _rows('Eligibility Run', filters=[['support_program', '=', program]], fields=['name'])
        status = ('NOT_ELIGIBLE' if re.search(r'\b(?:khong|chua) du dieu kien\b', text)
                  else 'NEED_VERIFICATION' if 'can xac minh' in text else 'ELIGIBLE')
        records = _rows('Eligibility Result', filters=[['eligibility_run', 'in', [r['name'] for r in runs]],
            ['result_status', '=', status]], fields=['citizen']) if runs else []
        label = {'ELIGIBLE': 'đủ điều kiện', 'NOT_ELIGIBLE': 'không đủ điều kiện',
                 'NEED_VERIFICATION': 'cần xác minh'}[status] + ' theo kết quả các lần rà soát'
    ids = sorted({row['citizen'] for row in records if row.get('citizen')})
    if citizen_codes:
        if len(citizen_codes) != 1:
            raise QueryError('Bạn cho mình một mã công dân cần kiểm tra nhé.')
        citizen = _resolve('Citizen', next(iter(citizen_codes)))
        ids = [value for value in ids if value == citizen]
    fields = fields_for('Citizen')
    selected = ['name'] + (['full_name'] if 'full_name' in fields else [])
    citizens = _rows('Citizen', filters=[['name', 'in', ids]], fields=selected, order_by='name asc') if ids else []
    if not citizens:
        answer = f'Chưa tìm thấy công dân {label} cho chương trình {program} trong phạm vi bạn được xem.'
    else:
        lines = [f"{row.get('full_name') or row['name']} ({row['name']})" if row.get('full_name')
                 else row['name'] for row in citizens[:MAX_DISPLAY]]
        answer = f'Công dân {label} cho chương trình {program} trong phạm vi bạn được xem'
        if len(citizens) > MAX_DISPLAY:
            answer += f' gồm {len(citizens)} người, hiển thị {MAX_DISPLAY} người đầu tiên'
        answer += '.\n' + '\n'.join('- ' + line for line in lines)
    metadata = {'_erp_fallback': answer, '_llm_literals': [program, label],
                '_erp_context': {'doctype': 'Support Program', 'record': program}}
    if len(citizens) > 1:
        metadata['_list_size'] = min(len(citizens), MAX_DISPLAY)
        metadata['_llm_literals'].extend(row.get('full_name') or row['name'] for row in citizens[:MAX_DISPLAY])
    return _reply(answer, **metadata)


def is_policy_structure_question(question):
    text = plain(question)
    return bool(re.search(r'\b(?:erp|trong he thong|cau hinh)\b', text)
                and 'phien ban' in text
                and re.search(r'\b(?:quy tac|dieu kien)\b', text))


def is_policy_rules_question(question, context=None):
    text = plain(question)
    if not re.search(r'\b(?:quy tac|dieu kien)\b', text):
        return False
    record = (context or {}).get('record')
    context_type = (context or {}).get('doctype')
    followup = re.search(r'\b(?:quy tac|chinh sach nay|chinh sach do|phien ban nay|phien ban do)\b', text)
    return bool((record and context_type in ('Policy', 'Policy Version', 'Policy Rule')
                 and followup and not codes_in(question))
                or re.search(r'\b(?:PR|PV)-[A-Z0-9-]+\b', question, re.IGNORECASE)
                or (re.search(r'\b(?:erp|trong he thong|cau hinh)\b', text)
                    and re.search(r'(?<![\w-])(?:CN|HG)\d{1,4}(?![\w-])', question, re.IGNORECASE)))


def _policy_rule_details(question, context):
    from social_welfare.policy_comparison import _child_values

    rule_codes = set(re.findall(r'\bPR-[A-Z0-9-]+\b', question, re.IGNORECASE))
    version_codes = set(re.findall(r'\bPV-[A-Z0-9-]+\b', question, re.IGNORECASE))
    policy_codes = set(re.findall(r'(?<![\w-])(?:CN|HG)\d{1,4}(?![\w-])', question, re.IGNORECASE))
    if sum(map(len, (rule_codes, version_codes, policy_codes))) > 1:
        raise QueryError('Bạn cho mình một mã chính sách, phiên bản hoặc quy tắc cần xem nhé.')
    if rule_codes:
        target_type, target = 'Policy Rule', next(iter(rule_codes)).upper()
    elif version_codes:
        target_type, target = 'Policy Version', next(iter(version_codes)).upper()
    elif policy_codes:
        target_type, target = 'Policy', next(iter(policy_codes)).upper()
    else:
        target_type, target = context.get('doctype'), context.get('record')
    if target_type not in ('Policy', 'Policy Version', 'Policy Rule') or not target:
        raise QueryError('Bạn cho mình mã chính sách, phiên bản hoặc quy tắc cần xem nhé.')
    target = _resolve(target_type, target)
    if target_type == 'Policy':
        versions = _rows('Policy Version', filters=[['policy', '=', target]], fields=['name'])
        version_ids = [row['name'] for row in versions]
    elif target_type == 'Policy Version':
        version_ids = [target]
    else:
        version_ids = []
    allowed = fields_for('Policy Rule')
    fields = [field for field in ENTITIES['Policy Rule'].fields
              if field in allowed and field not in ('is_required', 'priority', 'message')]
    filters = [['name', '=', target]] if target_type == 'Policy Rule' else [['policy_version', 'in', version_ids]]
    rules = _rows('Policy Rule', filters=filters, fields=['name', *fields], order_by='name asc') if target_type == 'Policy Rule' or version_ids else []
    if len(rules) > MAX_DISPLAY:
        raise QueryError('Có quá nhiều quy tắc để trình bày đầy đủ. Bạn cho mình mã phiên bản cần xem nhé.')
    if not rules:
        answer = f'Chưa tìm thấy quy tắc cho {target} trong phạm vi bạn được xem.'
        return _reply(answer, _erp_fallback=answer)

    lines = []
    for rule in rules:
        lines.append(f"- Quy tắc {rule['name']} thuộc phiên bản {_display(rule.get('policy_version'))}.")
        for field, label in (('rule_name', 'Tên điều kiện'), ('rule_code', 'Mã điều kiện'),
                             ('beneficiary_type', 'Áp dụng cho')):
            if field in allowed and rule.get(field):
                lines.append(f"- {label}: {_display(rule[field])}.")
        parent = frappe.get_doc('Policy Rule', rule['name'])
        parent.check_permission('read')
        for table, child_field, label, doctype, title in (
            ('target_groups', 'target_group', 'Nhóm đối tượng', 'Target Group', 'group_name'),
            ('residential_groups', 'residential_group', 'Nơi lưu trú', 'Residential Group', 'group_name'),
        ):
            values = _child_values(parent, table, child_field)
            if values is None:
                display = 'không có quyền xem'
            elif not values:
                display = 'không áp dụng điều kiện này'
            elif frappe.has_permission(doctype, 'read') and title in fields_for(doctype):
                linked = _rows(doctype, filters=[['name', 'in', values]], fields=['name', title])
                names = {row['name']: row.get(title) for row in linked}
                display = ', '.join(f'{names[value]} ({value})' if names.get(value) else value for value in values)
            else:
                display = ', '.join(values)
            lines.append(f'- {label}: {display}.')
        if 'household_classification' in allowed:
            value = rule.get('household_classification')
            lines.append(f"- Phân loại hộ: {_display(value) if value else 'không áp dụng điều kiện này'}.")
        if rule.get('beneficiary_type') == 'Citizen' and 'age_operator' in allowed:
            operator = rule.get('age_operator')
            if not operator:
                age = 'không áp dụng điều kiện tuổi'
            elif operator == 'BETWEEN':
                age = f"từ {_display(rule.get('age_from'))} đến {_display(rule.get('age_to'))} tuổi"
            else:
                relation = {'GTE': 'từ', 'LTE': 'không quá', 'EQ': 'bằng'}.get(operator, operator)
                age = f"{relation} {_display(rule.get('age_from'))} tuổi"
            lines.append(f'- Độ tuổi: {age}.')
        if 'missing_behavior' in allowed and rule.get('missing_behavior'):
            lines.append(f"- Khi thiếu dữ liệu: {_display(rule['missing_behavior'])}.")
    answer = '\n'.join(lines)
    return _reply(answer, _erp_fallback=answer, _list_size=len(lines),
                  _llm_literals=[line[2:] for line in lines],
                  _erp_context={'doctype': target_type, 'record': target})


def _policy_structure(question, version_name=None):
    codes = set(re.findall(r'(?<![\w-])(?:CN|HG)\d{1,4}(?![\w-])', question.upper()))
    if len(codes) > 1:
        raise QueryError('Bạn cho mình mã của một chính sách cần xem nhé.')
    if codes:
        policy_name = _resolve('Policy', codes.pop())
    else:
        candidates = _rows('Policy', fields=['name', 'policy_name'])
        matches = [row for row in candidates if row.get('policy_name')
                   and contains(plain(question), plain(row['policy_name']))]
        if len(matches) != 1:
            raise QueryError('Bạn cho mình mã chính sách ERP cần xem, ví dụ CN01 nhé.')
        policy_name = matches[0]['name']

    def read_fields(doctype):
        allowed = fields_for(doctype)
        return [name for name in ENTITIES[doctype].fields if name in allowed
                and (doctype != 'Policy Rule' or name not in ('is_required', 'priority', 'message'))]

    def describe(row, doctype, omitted=()):
        allowed = fields_for(doctype)
        values = []
        for name in ENTITIES[doctype].fields:
            if name in omitted or name not in allowed or row.get(name) in (None, ''):
                continue
            if name in ('age_from', 'age_to') and not row.get('age_operator'):
                continue
            value = row[name]
            if name in ('is_active', 'is_required'):
                value = 'Có' if value else 'Không'
            values.append(f"{allowed[name].label or name}: {_display(value)}")
        return values

    policies = _rows('Policy', filters=[['name', '=', policy_name]], fields=['name', *read_fields('Policy')])
    versions = _rows('Policy Version', filters=[['policy', '=', policy_name]],
                     fields=['name', *read_fields('Policy Version')], order_by='name asc')
    if version_name:
        versions = [version for version in versions if version['name'] == version_name]
    lines = [f"- Chính sách {policy_name}:"]
    lines.extend(f'- {value}' for value in describe(policies[0], 'Policy'))
    rule_names = []
    if len(versions) > MAX_DISPLAY:
        raise QueryError('Chính sách có quá nhiều phiên bản để trình bày đầy đủ. Bạn cho mình mã phiên bản cần xem nhé.')
    if not versions:
        lines.append('- Chưa có phiên bản chính sách trong phạm vi bạn được xem.')
    from social_welfare.policy_comparison import _child_values
    for version in versions:
        lines.append(f"- Phiên bản {version['name']}:")
        lines.extend(f'- {value}' for value in describe(version, 'Policy Version', ('policy',)))
        rules = _rows('Policy Rule', filters=[['policy_version', '=', version['name']]],
                      fields=['name', *read_fields('Policy Rule')], order_by='name asc')
        if len(rules) > MAX_DISPLAY:
            raise QueryError(f"Phiên bản {version['name']} có quá nhiều quy tắc để trình bày đầy đủ.")
        if not rules:
            lines.append(f"- Phiên bản {version['name']} chưa có quy tắc trong phạm vi bạn được xem.")
        for rule in rules:
            details = describe(rule, 'Policy Rule', ('policy_version',))
            rule_names.append(rule['name'])
            parent = frappe.get_doc('Policy Rule', rule['name'])
            parent.check_permission('read')
            for table, field, label, doctype, title in (
                ('target_groups', 'target_group', 'Nhóm đối tượng', 'Target Group', 'group_name'),
                ('residential_groups', 'residential_group', 'Tổ dân phố', 'Residential Group', 'group_name'),
            ):
                values = _child_values(parent, table, field)
                if values is None:
                    details.append(f'{label}: không có quyền xem')
                elif values:
                    available = fields_for(doctype)
                    if frappe.has_permission(doctype, 'read') and title in available:
                        extra = [title]
                        if doctype == 'Target Group':
                            extra.extend(name for name in ('beneficiary_type', 'description') if name in available)
                        linked = _rows(doctype, filters=[['name', 'in', values]], fields=['name', *extra])
                        names = {}
                        for item in linked:
                            parts = [str(item[name]) for name in extra if item.get(name)]
                            names[item['name']] = ', '.join(_display(part) for part in parts)
                        values = [f"{value} ({names[value]})" if names.get(value) else value for value in values]
                    details.append(f"{label}: {', '.join(values)}")
            lines.append(f"- Quy tắc {rule['name']} của {version['name']}:")
            lines.extend(f'- {value}' for value in details)
    answer = '\n'.join(lines)
    return _reply(answer, _erp_fallback=answer, _list_size=len(lines), _grouped_structure=True,
                  _llm_literals=[policy_name, *(v['name'] for v in versions), *rule_names],
                  _erp_context={'doctype': 'Policy', 'record': policy_name})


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
    if any(contains(text, a) for a in ('ket qua ra soat', 'ket qua sang loc', 'ket qua can xac minh')):
        doctype = 'Eligibility Result'
    if len(codes) == 1 and code_type(codes[0]) in ('Verification Case', 'Eligibility Run', 'Approval Batch', 'Disbursement', 'Eligibility Result'):
        if (not re.search(r'\b(?:ket qua|lich su|chi tra|ho so ho tro|du dieu kien|can xac minh)\b', text)
                or code_type(codes[0]) in ('Verification Case', 'Eligibility Result')):
            doctype = code_type(codes[0])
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
    if doctype == 'Support Application':
        if 'tien de nghi' in text:
            p.fields.append('requested_amount')
        if 'tien duoc duyet' in text or 'tien da duyet' in text:
            p.fields.append('approved_amount')
    if doctype == 'Verification Case':
        if 'ket luan' in text:
            p.fields.append('conclusion')
        if 'can cu' in text:
            p.fields.append('basis')
    if doctype == 'Approval Batch':
        if 'doi tuong' in text and ('de xuat' in text or 'bao nhieu' in text):
            p.fields = ['total_beneficiaries', 'status']
        if re.search(r'\b(?:ai|nguoi)\b', text) and re.search(r'\b(?:quyet dinh|phe duyet)\b', text):
            p.fields = ['decided_by', 'decided_at', 'status']
    p.fields = list(dict.fromkeys(p.fields))
    if doctype == 'Eligibility Result' and p.fields == ['result_status'] and re.search(
            r'\bket qua (?:ra soat|sang loc)\b', text) and not re.search(r'\btrang thai\b', text):
        p.fields = []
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
    if doctype == 'Approval Batch' and re.search(r'\b(?:danh sach doi tuong|danh sach.*doi tuong|gom nhung ai|chi tiet doi tuong)\b', text):
        p.action = 'children'
    p.current = doctype in ('Household Classification', 'Target Group Assignment') and 'lich su' not in text
    if doctype == 'Support Program' and any(x in text for x in ('dang mo', 'dang dien ra', 'dang trien khai', 'con hieu luc')):
        p.current = True
    if doctype in STATUSES:
        status_field, aliases = STATUSES[doctype]
        matched = [(phrase, value) for phrase, value in aliases.items() if contains(text, phrase)]
        if matched and not (p.record and re.search(r'\b(?:chua|khong)\s*[?.!]*$', text)):
            # Longest phrase prevents 'khong du dieu kien' matching ELIGIBLE.
            value = max(matched, key=lambda item: len(item[0]))[1]
            p.filters.append([status_field, '=', value])
    if doctype == 'Disbursement' and 'hoan tat' in text and not p.record:
        p.filters.append(['status', '=', 'PAID'])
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
    if p.child_evaluation not in ('', 'UNKNOWN', 'FAIL') or (p.child_evaluation and (p.doctype != 'Eligibility Result' or p.action != 'explain')):
        raise QueryError('Điều kiện lọc chi tiết không hợp lệ.')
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


def _household_summary(row):
    """Format only household fields returned by the permission-checked query."""
    identity = f"Hộ {row['name']}"
    if row.get('member_count') is not None:
        identity += f" có {row['member_count']} thành viên"
    if row.get('head_name'):
        identity += f", do {row['head_name']} làm chủ hộ"
    sentences = [identity + '.']
    if row.get('address'):
        sentences.append(f"Địa chỉ của hộ là {row['address']}.")
    group = row.get('residential_group') or row.get('residential_group_ref')
    if group:
        sentences.append(f"Hộ thuộc tổ dân phố {group}.")
    if row.get('average_income') is not None:
        income = Decimal(str(row['average_income']))
        whole, _, fraction = format(income, ',f').partition('.')
        amount = whole.replace(',', '.') + (',' + fraction.rstrip('0') if fraction.rstrip('0') else '')
        sentences.append(f"Thu nhập bình quân là {amount} đồng/người/tháng.")
    return ' '.join(' '.join(sentences).split())


def _reply(answer, **metadata):
    # The chat layer uses these permission-filtered facts to compose its reply.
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
    list_size = min(len(rows), p.limit) if p.action == 'list' else 0
    if list_size > 1:
        metadata['_list_size'] = list_size
    if not rows:
        return _reply(f'Không tìm thấy bản ghi phù hợp ({scope}). Điều này không khẳng định hồ sơ không tồn tại ngoài phạm vi bạn được xem.', **metadata)
    if p.doctype == 'Household Classification' and p.action in ('list', 'detail') and len(selected) > 2:
        parts = []
        for row in rows[:p.limit]:
            parts.append(f"- Phân loại hộ {row['name']}:")
            for name in selected:
                if name == 'name' or row.get(name) in (None, ''):
                    continue
                if name == 'is_legacy':
                    value = 'dữ liệu cũ, cần kiểm tra' if row[name] else 'Không'
                elif name == 'is_void':
                    value = 'đã hủy hiệu lực' if row[name] else 'Không'
                else:
                    value = _display(row[name])
                parts.append(f"- {(allowed[name].label if allowed[name] else name) or name}: {value}")
        if len(rows) > p.limit:
            parts.append(f'- Đang hiển thị {p.limit} trong số {len(rows)} kỳ.')
        summary = '\n'.join(parts)
        metadata['_erp_fallback'] = summary
        metadata['_list_size'] = len(parts)
        metadata['_llm_literals'] = [row['name'] for row in rows[:p.limit]]
        metadata['_grouped_structure'] = True
        return _reply(summary, **metadata)
    if p.doctype == 'Household' and p.action == 'detail' and p.record and not p.fields and len(rows) == 1:
        row = rows[0]
        details = [f"- Hộ gia đình {row['name']}:"]
        for name, label in (('head_name', 'Chủ hộ'), ('member_count', 'Số thành viên'), ('address', 'Địa chỉ')):
            if row.get(name) not in (None, ''):
                details.append(f'- {label}: {_display(row[name])}')
        group = row.get('residential_group') or row.get('residential_group_ref')
        if group:
            details.append(f'- Tổ dân phố: {_display(group)}')
        if row.get('average_income') is not None:
            income = Decimal(str(row['average_income']))
            whole, _, fraction = format(income, ',f').partition('.')
            amount = whole.replace(',', '.') + (',' + fraction.rstrip('0') if fraction.rstrip('0') else '')
            details.append(f'- Thu nhập bình quân: {amount} đồng/người/tháng')
        summary = '\n'.join(details)
        return _reply(summary, _erp_fallback=summary, _llm_literals=[row['name']],
                      _list_size=len(details), _grouped_structure=True, **metadata)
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
        return _reply(answer, _erp_fallback=answer, **metadata)
    if p.action == 'group':
        counts = Counter(_display(row.get(p.group_by)) for row in rows)
        summary = '\n'.join(f'- {key}: {count}' for key, count in counts.most_common(MAX_DISPLAY))
        if len(counts) > MAX_DISPLAY:
            summary += f'\nChỉ hiển thị {MAX_DISPLAY} nhóm có nhiều bản ghi nhất.'
        return _reply(f'Thống kê {len(rows)} bản ghi ({scope}):\n{summary}', **metadata)
    lines = []
    if p.action in ('explain', 'children') and len(rows) != 1:
        raise QueryError('Bạn cung cấp mã một bản ghi cụ thể để xem chi tiết hoặc lý do nhé.')
    if p.action == 'list':
        metadata['_llm_literals'] = [str(row.get(spec.title) or row['name']) for row in rows[:p.limit]]
        if p.doctype in ('Citizen', 'Household') and not p.fields:
            summary = []
            for row in rows[:p.limit]:
                if p.doctype == 'Household':
                    summary.append(_household_summary(row))
                else:
                    person = row['name']
                    if row.get('full_name'):
                        person = f"{row['full_name']} ({person})"
                    if row.get('household'):
                        person += f", thuộc hộ {row['household']}"
                    summary.append(person + '.')
            label = 'công dân' if p.doctype == 'Citizen' else 'hộ gia đình'
            area = next((ref['record'] for ref in p.references if ref['doctype'] == 'Residential Group'), None)
            location = f' ở tổ dân phố {area}' if area else ''
            intro = f'Trong phạm vi bạn được xem có {len(rows)} {label}{location}.'
            if len(rows) > p.limit:
                intro += f' Dưới đây là {p.limit} trường hợp đầu tiên.'
            metadata['_erp_fallback'] = (intro + '\n' + '\n'.join('- ' + item for item in summary)
                                         if list_size > 1 else ' '.join([intro, *summary]))
        if len(rows) > p.limit:
            metadata['_llm_literals'].append(str(len(rows)))
    for row in rows[:p.limit]:
        parts = [f"{(allowed[name].label if allowed[name] else name) or name}: {_display(row.get(name))}" for name in selected if name != 'name']
        lines.append(f"- {row['name']}: " + '; '.join(parts))
    if (p.doctype == 'Support Program' and p.record and len(rows) == 1
            and p.action in ('list', 'detail') and len(selected) > 2):
        row = rows[0]
        details = [f"- {(allowed[name].label if allowed[name] else name) or name}: {_display(row[name])}"
                   for name in selected if name not in ('name', 'code') and row.get(name) not in (None, '')]
        if details:
            answer = f"Chương trình hỗ trợ {row['name']}:\n" + '\n'.join(details)
            metadata['_erp_fallback'] = answer
            metadata['_list_size'] = len(details)
            metadata['_llm_literals'] = [row['name']]
            return _reply(answer, **metadata)
    if p.doctype == 'Policy Version' and len(rows) == 1 and p.action in ('list', 'detail') and len(selected) > 2:
        row = rows[0]
        details = [f"- {(allowed[name].label if allowed[name] else name) or name}: {_display(row.get(name))}"
                   for name in selected if name != 'name']
        answer = f"Phiên bản chính sách {row['name']} trong phạm vi bạn được xem.\n" + '\n'.join(details)
        metadata['_erp_fallback'] = answer
        metadata['_list_size'] = len(details)
        metadata['_llm_literals'] = [row['name']]
        return _reply(answer, **metadata)
    if p.action in ('explain', 'children'):
        table_field, child_type, child_fields = CHILDREN[p.doctype]
        parent = frappe.get_doc(p.doctype, rows[0]['name'])
        parent.check_permission('read')
        table_meta = parent.meta.get_field(table_field)
        permitted_levels = parent.meta.get_permlevel_access(user=frappe.session.user, permission_type='read')
        if not table_meta or (table_meta.permlevel or 0) not in permitted_levels:
            raise QueryError('Bạn không có quyền đọc phần chi tiết của hồ sơ này.')
        child_meta = frappe.get_meta(child_type)
        child_permitted = set(child_meta.get_permitted_fieldnames(user=frappe.session.user, permission_type='read', parenttype=p.doctype))
        visible = [name for name in child_fields if name in child_permitted and not child_meta.get_field(name).hidden]
        details = parent.get(table_field) or []
        if not visible:
            raise QueryError('Bạn không có quyền xem các trường chi tiết này.')
        if p.child_evaluation:
            if 'evaluation' not in visible:
                raise QueryError('Bạn không có quyền xem kết quả đánh giá điều kiện.')
            details = [item for item in details if item.get('evaluation') == p.child_evaluation]
        for item in details[:MAX_DISPLAY]:
            lines.append('  ' + '; '.join(f'{child_meta.get_field(name).label or name}: {_display(item.get(name))}' for name in visible))
        if not details:
            lines.append({'UNKNOWN': 'Không có điều kiện chưa đủ dữ kiện được ghi nhận trong kết quả này.',
                          'FAIL': 'Không có chi tiết điều kiện không đạt được ghi nhận trong kết quả này.'}.get(
                              p.child_evaluation, 'Chưa có dữ liệu chi tiết được ghi nhận.'))
        if len(details) > MAX_DISPLAY:
            lines.append(f'Chỉ hiển thị {MAX_DISPLAY} dòng chi tiết đầu tiên.')
        if p.doctype == 'Approval Batch':
            lines.insert(0, 'Số đối tượng và kinh phí là giá trị đề xuất của các đối tượng được chọn. Trạng thái đợt cho biết việc phê duyệt.')
        fallback = '\n'.join(lines)
        metadata['_erp_fallback'] = fallback
    elif p.action == 'detail':
        metadata['_erp_fallback'] = '\n'.join(lines)
        if p.doctype == 'Approval Batch' and 'total_beneficiaries' in selected:
            note = 'Số đối tượng được chọn là số đề xuất; trạng thái đợt cho biết việc phê duyệt.'
            lines.append(note)
            metadata['_erp_fallback'] += '\n' + note
    intro = f'Tìm thấy {len(rows)} bản ghi ({scope}).'
    if len(rows) > p.limit:
        intro += f' Hiển thị {p.limit} bản ghi đầu tiên.'
    if p.action == 'list' and '_erp_fallback' not in metadata:
        heading = f'{scope.capitalize()}.'
        if len(rows) > p.limit:
            heading += f' Hiển thị {p.limit} trong số {len(rows)} kết quả.'
        metadata['_erp_fallback'] = '\n'.join([heading, *lines])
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


def answer_question(question, model=None, conversation_id=None, turns=()):
    """Return None only for non-ERP questions, leaving them to the document RAG."""
    cache = frappe.cache()
    key = _context_key(conversation_id) if conversation_id else None
    context = cache.get_value(key, user=True) if key else None
    context = context if isinstance(context, dict) else {}
    try:
        if is_policy_structure_question(question):
            result = _policy_structure(question)
            next_context = result.pop('_erp_context')
            if key:
                _remember_context(cache, key, next_context)
            return result
        beneficiaries = _program_beneficiaries(question, context)
        if beneficiaries is not None:
            next_context = beneficiaries.pop('_erp_context')
            if key:
                _remember_context(cache, key, next_context)
            return beneficiaries
        if is_policy_rules_question(question, context):
            result = _policy_rule_details(question, context)
            next_context = result.pop('_erp_context', None)
            if key and next_context:
                _remember_context(cache, key, next_context)
            return result
        if re.search(r'^(?:hay |vui long |giup toi |giup minh )?(?:xoa|sua|cap nhat|tao moi|phe duyet|chi tra cho)\b', plain(question)):
            return _reply('Chatbot hiện hỗ trợ tra cứu. Bạn thực hiện thay đổi hoặc phê duyệt tại màn hình nghiệp vụ tương ứng nhé.')
        replay = re.fullmatch(
            r'(?:cho (?:toi|minh) )?(?:xem|tra|liet ke|chay) lai (?:ket qua |truy van )?'
            r'(?:cua )?(?:cau hoi |cach day )?(\d{1,2}) luot truoc[.?!]*', plain(question))
        if replay:
            distance = int(replay[1])
            previous = turns[-distance] if 1 <= distance <= len(turns) else {}
            if not previous.get('query'):
                return _reply('Mình chưa có truy vấn ERP ở lượt đó. Bạn nhắc lại đối tượng muốn tra nhé.')
            followup = validate_plan(deepcopy(previous['query']))
        else:
            followup = _operational_followup(question, context) or query_followup(question, context)
        # A request for one named household is unambiguous, including short demo codes.
        household = re.fullmatch(
            r'(?:(?:cho (?:toi|minh)|xem|tra cuu) )?(?:xem )?(?:thong tin|chi tiet) '
            r'(?:cua )?ho(?: gia dinh)? (?:ma )?(h\d+|hh-[a-z0-9-]+)[.?!]*', plain(question))
        explicit_plan = _residential_list(question) or _classification_history(question)
        if household:
            plan = Plan('Household', action='detail', record=household[1].upper())
        else:
            plan = followup or explicit_plan or recognize(question, context)
        operational_types = ('Support Application', 'Eligibility Run', 'Eligibility Result',
                             'Verification Case', 'Verification History', 'Approval Batch', 'Disbursement')
        operational = plan and plan.doctype in operational_types and (
            codes_in(question) or re.search(r'\b(?:liet ke|bao nhieu|tong tien|tong kinh phi)\b', plain(question)))
        if not household and not followup and not explicit_plan and not operational and model and model.configured:
            from social_welfare.rag_helpers import RAGError

            try:
                planner_context = {**context, 'recent_turns': turns} if turns else context
                candidate = model.plan_erp_question(question, planner_contract(), planner_context,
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
