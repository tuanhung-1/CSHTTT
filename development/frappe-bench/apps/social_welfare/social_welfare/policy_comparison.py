"""Read-only comparison of a beneficiary with ERP rules or an uploaded policy.

ERP checks are deterministic and permission-aware. Document comparisons are explicitly
reference-only and use cited text, never an LLM-created official eligibility decision.
"""

import re
from dataclasses import asdict, dataclass, replace
from datetime import date

import frappe
from frappe.utils import nowdate

from social_welfare.erp_questions import (
    QueryError, _context_key, _display, _remember_context, _resolve, _rows,
    codes_in, fields_for, mentioned_type, plain,
)
from social_welfare.rag_helpers import RAGError, cited_sources, source_context

SUBJECT_TYPES = {'Household', 'Citizen', 'Support Application', 'Eligibility Result', 'Verification Case'}
POLICY_TYPES = {'Policy', 'Policy Version', 'Support Program', 'Document'}
CLASSIFICATIONS = {
    'Poor Household': ('Poor Household',), 'Near-poor Household': ('Near-poor Household',),
    'Poor or Near-poor Household': ('Poor Household', 'Near-poor Household'),
}
COMPARE_INTENT = r'\b(?:doi chieu|so sanh|du dieu kien|dat dieu kien|duoc huong|co duoc|duoc ho tro|duoc nhan|thoa man|phu hop|ap dung cho|co dat|duoc ap dung)\b'
FOLLOWUP = r'(?:vi sao|tai sao|giai thich(?: ro hon)?|doi chieu lai|kiem tra lai|thieu (?:gi|thong tin gi|du kien gi)|(?:liet ke )?dieu kien (?:dat|chua dat|khong dat|con thieu)|(?:con )?(?:ho|nguoi|cong dan|chinh sach|phien ban) (?:nay|do)(?: thi sao)?)'


@dataclass
class Comparison:
    subject_type: str = ''
    subject: str = ''
    policy_type: str = ''
    policy: str = ''
    on_date: str = ''
    focus: str = 'all'
    document: str = ''


def _date_in(question):
    text = plain(question)
    match = re.search(r'\b(?:ngay|tai|tinh den|chot)\s+(\d{1,2})/(\d{1,2})/(20\d{2})\b', text)
    iso = re.search(r'\b(?:ngay|tai|tinh den|chot)\s+(20\d{2}-\d{2}-\d{2})\b', text)
    try:
        if match:
            return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
        if iso:
            return date.fromisoformat(iso[1]).isoformat()
    except ValueError as exc:
        raise QueryError('Ngày đối chiếu không hợp lệ. Bạn nhập ngày theo dạng DD/MM/YYYY nhé.') from exc
    return nowdate() if 'hom nay' in text else ''


def _previous(context):
    data = context.get('comparison')
    if not isinstance(data, dict) or set(data) - set(Comparison.__dataclass_fields__):
        return Comparison()
    result = Comparison(**data)
    if result.subject_type not in SUBJECT_TYPES | {''} or result.policy_type not in POLICY_TYPES | {''}:
        return Comparison()
    return result


def recognize_comparison(question, context=None):
    context = context or {}
    text = plain(question)
    previous = _previous(context)
    clean = re.sub(r'[?!.,;]+$', '', text).strip()
    intent = bool(re.search(COMPARE_INTENT, text))
    followup = bool(previous.subject and re.fullmatch(FOLLOWUP, clean))
    quoted = re.search(r'[“\"]([^”\"]+\.(?:pdf|docx|txt|md))[”\"]', question, re.I)
    subjects, policies = [], []
    for code in codes_in(question):
        if quoted and code in quoted[1]:
            continue
        dt = mentioned_type(question, code)
        if dt in SUBJECT_TYPES:
            subjects.append((dt, code))
        elif dt in POLICY_TYPES:
            policies.append((dt, code))
        elif not dt and not re.fullmatch(r'20\d{2}-\d{2}-\d{2}', code):
            policies.append(('Policy', code))
    policies += [('Document', code.upper()) for code in re.findall(r'\b(?:CN|HG)\d+\b', question, re.I)]
    subjects = list(dict.fromkeys(subjects)); policies = list(dict.fromkeys(policies))
    # Merely mentioning a subject and a policy in a list/count query is not comparison intent.
    bare_pair = bool(subjects and policies and not re.search(r'\b(?:dem|liet ke|bao nhieu|danh sach|trang thai|lich su)\b', text))
    continuation = bool(previous.subject and (subjects or policies) and re.search(r'\b(?:con|thi sao|dung|chon|phien ban)\b', text))
    continuation = continuation or bool(previous.subject and previous.policy_type == 'Document' and quoted)
    # "Áp dụng cho đối tượng nào?" asks for a policy's audience, not whether a
    # particular household or citizen satisfies that policy.
    if (re.search(r'\bap dung cho\b', text) and re.search(r'\b(?:doi tuong nao|ai)\b', text)
            and not subjects and not previous.subject):
        return None
    if re.search(r'\b(?:bao nhieu|so tien|da chi tra|trang thai|lich su)\b', text) and not re.search(r'\b(?:doi chieu|so sanh|du dieu kien)\b', text):
        return None
    if not (intent or followup or bare_pair or continuation):
        return None
    if not subjects and not policies and not previous.subject and not context.get('record'):
        # General questions about eligibility belong to document RAG, not a guessed person.
        if not re.search(r'\b(?:ho so|ho gia dinh|cong dan|nguoi nay|ho nay|doi chieu|so sanh)\b', text):
            return None
    if len(subjects) > 1 or len(policies) > 1:
        raise QueryError('Mỗi lần bạn chọn một hồ sơ và một chính sách hoặc phiên bản để đối chiếu nhé.')
    req = replace(previous) if (followup or continuation or intent) else Comparison()
    req.focus = 'missing' if re.search(r'\b(?:thieu|con thieu)\b', text) else (
        'failed' if re.search(r'\b(?:chua dat|khong dat)\b', text) else (
            'passed' if 'dieu kien dat' in text else 'all'))
    if subjects:
        req.subject_type, req.subject = subjects[0]
    elif context.get('record') and context.get('doctype') in SUBJECT_TYPES:
        req.subject_type, req.subject = context['doctype'], context['record']
    elif not req.subject:
        refs = [r for r in (context.get('query') or {}).get('references', []) if r.get('doctype') in SUBJECT_TYPES]
        if len(refs) == 1:
            req.subject_type, req.subject = refs[0]['doctype'], refs[0]['record']
    if policies:
        req.policy_type, req.policy = policies[0]
        req.document = ''
    elif not req.policy:
        query = context.get('query') or {}
        if context.get('record') and context.get('doctype') in POLICY_TYPES:
            req.policy_type, req.policy = context['doctype'], context['record']
        else:
            refs = [r for r in query.get('references', []) if r.get('doctype') in POLICY_TYPES]
            if len(refs) == 1:
                req.policy_type, req.policy = refs[0]['doctype'], refs[0]['record']
            elif query.get('doctype') == 'Policy Version':
                policy_filters = [f[2] for f in query.get('filters', []) if len(f) == 3 and f[0] == 'policy' and f[1] == '=' and isinstance(f[2], str)]
                if len(policy_filters) == 1:
                    req.policy_type, req.policy = 'Policy', policy_filters[0]
    explicit_date = _date_in(question)
    if explicit_date:
        req.on_date = explicit_date
    if quoted and req.policy_type == 'Document':
        req.document = quoted[1]
    return req


def _read(doctype, record, wanted, required=()):
    name = _resolve(doctype, record)
    allowed = fields_for(doctype)
    if any(field not in allowed for field in required):
        raise QueryError(f'Bạn chưa có quyền đọc đủ trường để đối chiếu {doctype}.')
    selected = ['name', *[field for field in wanted if field in allowed]]
    rows = _rows(doctype, filters=[['name', '=', name]], fields=list(dict.fromkeys(selected)))
    if not rows:
        raise QueryError('Hồ sơ không còn trong phạm vi bạn được xem.')
    return rows[0]


def _subject(req):
    if req.subject_type in ('Citizen', 'Household'):
        return req.subject_type, req.subject
    row = _read(req.subject_type, req.subject, ['beneficiary_type', 'household', 'citizen'])
    kind = row.get('beneficiary_type')
    if kind not in ('Citizen', 'Household'):
        raise QueryError('Hồ sơ chưa xác định rõ loại đối tượng. Bạn cung cấp mã công dân hoặc hộ gia đình nhé.')
    value = row.get('citizen' if kind == 'Citizen' else 'household')
    if not value:
        raise QueryError('Bạn chưa đọc được đối tượng liên kết của hồ sơ này. Hãy cung cấp mã công dân hoặc hộ gia đình được phép xem.')
    return kind, value


def _as_date(value):
    return date.fromisoformat(str(value)[:10]) if value else None


def _choose_policy(req):
    """Resolve active approved version; never choose the newest draft as a fallback."""
    program = None
    cutoff = req.on_date or nowdate()
    version_fields = ['policy', 'version_number', 'status', 'effective_from', 'effective_to', 'approved_by', 'approved_on', 'legal_reference']
    required = ('policy', 'status', 'effective_from', 'effective_to', 'approved_by', 'approved_on')
    if req.policy_type == 'Support Program':
        program = _read('Support Program', req.policy,
            ['beneficiary_type', 'policy_version', 'cutoff_date', 'start_date', 'end_date', 'active', 'target_group', 'target_group_ref'],
            required=('beneficiary_type', 'policy_version', 'active', 'start_date', 'end_date', 'cutoff_date', 'target_group', 'target_group_ref'))
        cutoff = req.on_date or str(program.get('cutoff_date') or nowdate())[:10]
        if not program.get('active') or not program.get('policy_version'):
            raise QueryError('Chương trình chưa hoạt động hoặc chưa gắn phiên bản chính sách để đối chiếu.')
        if not program.get('start_date') or _as_date(program['start_date']) > _as_date(cutoff) or (program.get('end_date') and _as_date(program['end_date']) < _as_date(cutoff)):
            raise QueryError('Ngày đối chiếu không nằm trong thời gian triển khai chương trình.')
        version = _read('Policy Version', program['policy_version'], version_fields, required=required)
    elif req.policy_type == 'Policy Version':
        version = _read('Policy Version', req.policy, version_fields, required=required)
    else:
        policy = _read('Policy', req.policy, ['policy_type', 'is_active'], required=('is_active',))
        if not policy.get('is_active'):
            raise QueryError('Chính sách đang ngừng áp dụng, chưa thể đối chiếu như chính sách hiện hành.')
        allowed = fields_for('Policy Version')
        if any(f not in allowed for f in required):
            raise QueryError('Bạn chưa có quyền đọc đủ thông tin hiệu lực của phiên bản chính sách.')
        versions = _rows('Policy Version', filters=[['policy', '=', policy['name']], ['status', '=', 'ACTIVE']], fields=['name', *version_fields])
        versions = [v for v in versions if v.get('effective_from') and _as_date(v['effective_from']) <= _as_date(cutoff)
                    and (not v.get('effective_to') or _as_date(v['effective_to']) >= _as_date(cutoff))]
        if len(versions) != 1:
            if not versions:
                raise QueryError(f'Chưa tìm thấy phiên bản đang hiệu lực của {policy["name"]} tại ngày {cutoff}. Bạn chọn mã phiên bản cụ thể để kiểm tra nhé.')
            raise QueryError('Có nhiều phiên bản cùng hiệu lực. Bạn chọn mã phiên bản cụ thể: ' + ', '.join(v['name'] for v in versions[:10]))
        version = versions[0]
    if version.get('status') != 'ACTIVE' or not version.get('approved_by') or not version.get('approved_on'):
        raise QueryError(f'Phiên bản {version["name"]} chưa được phê duyệt và kích hoạt, hoặc đã hết hiệu lực; không dùng để kết luận đối chiếu hiện hành.')
    if _as_date(version['approved_on']) > _as_date(cutoff):
        raise QueryError(f'Phiên bản {version["name"]} chưa được phê duyệt tại ngày {cutoff}.')
    if not version.get('effective_from') or _as_date(version['effective_from']) > _as_date(cutoff) or (version.get('effective_to') and _as_date(version['effective_to']) < _as_date(cutoff)):
        raise QueryError(f'Phiên bản {version["name"]} không có hiệu lực tại ngày {cutoff}.')
    policy = _read('Policy', version['policy'], ['policy_type', 'is_active'], required=('policy_type', 'is_active'))
    if not policy.get('is_active'):
        raise QueryError('Chính sách của phiên bản đang ngừng áp dụng.')
    return policy, version, program, str(cutoff)[:10]


def _child_values(parent, table_field, child_field):
    permitted = set(parent.meta.get_permitted_fieldnames(user=frappe.session.user, permission_type='read'))
    table_meta = parent.meta.get_field(table_field)
    if table_meta.fieldtype == 'Table MultiSelect':
        # Frappe excludes MultiSelect containers from value-field names. Check
        # their permlevel explicitly, in addition to parent and child permissions.
        levels = parent.meta.get_permlevel_access(permission_type='read', user=frappe.session.user)
        if (table_meta.permlevel or 0) not in levels:
            return None
    elif table_field not in permitted:
        return None
    child_meta = frappe.get_meta(table_meta.options)
    allowed = set(child_meta.get_permitted_fieldnames(user=frappe.session.user, permission_type='read', parenttype=parent.doctype))
    if child_field not in allowed:
        return None
    rows = parent.get(table_field) or []
    if len(rows) > 100:
        raise QueryError('Điều kiện có quá nhiều dòng chi tiết để đối chiếu đầy đủ. Cần thu hẹp cấu hình trước.')
    return list(dict.fromkeys(row.get(child_field) for row in rows if row.get(child_field)))


def _rules(version, kind):
    fields = ['rule_code', 'rule_name', 'beneficiary_type', 'age_operator', 'age_from', 'age_to',
        'household_classification', 'missing_behavior', 'priority', 'is_required', 'message']
    allowed = fields_for('Policy Rule')
    if any(f not in allowed for f in fields):
        raise QueryError('Bạn chưa đọc được đầy đủ cấu hình quy tắc để đối chiếu.')
    rules = _rows('Policy Rule', filters=[['policy_version', '=', version]], fields=['name', *fields])
    untyped = [rule['name'] for rule in rules if rule.get('beneficiary_type') not in ('Citizen', 'Household')]
    if untyped:
        raise QueryError('Quy tắc chưa khai báo loại đối tượng: ' + ', '.join(untyped[:10]) + '. Cần rà soát cấu hình chính sách trước khi đối chiếu; không thể tự bỏ qua các quy tắc này.')
    rules = [rule for rule in rules if rule['beneficiary_type'] == kind]
    if not rules:
        raise QueryError('Phiên bản chưa có quy tắc đọc được cho loại đối tượng này, nên chưa thể kết luận.')
    if len(rules) > 100:
        raise QueryError('Phiên bản có quá nhiều quy tắc; chưa thể đối chiếu đầy đủ trong một lượt.')
    for rule in rules:
        parent = frappe.get_doc('Policy Rule', rule['name']); parent.check_permission('read')
        rule['target_groups'] = _child_values(parent, 'target_groups', 'target_group')
        rule['residential_groups'] = _child_values(parent, 'residential_groups', 'residential_group')
    return sorted(rules, key=lambda r: (r.get('priority') or 0, r['name']))


def _facts(kind, name, cutoff):
    wanted = ['full_name', 'household', 'date_of_birth'] if kind == 'Citizen' else ['head_name', 'member_count', 'average_income', 'residential_group_ref', 'residential_group']
    subject = _read(kind, name, wanted)
    household = subject if kind == 'Household' else None
    restricted = []
    if kind == 'Citizen' and subject.get('household'):
        try:
            household = _read('Household', subject['household'], ['residential_group_ref', 'residential_group'])
        except QueryError:
            restricted.append('Không đọc được hộ gia đình liên kết.')
    age = None
    if subject.get('date_of_birth'):
        born, day = _as_date(subject['date_of_birth']), _as_date(cutoff)
        if born <= day:
            age = day.year - born.year - ((day.month, day.day) < (born.month, born.day))
    facts = {'subject_type': kind, 'subject': subject['name'], 'label': subject.get('full_name') or subject.get('head_name'),
        'household': household.get('name') if household else None, 'age': age,
        'member_count': subject.get('member_count'), 'average_income': subject.get('average_income'),
        'residential_group_ref': household.get('residential_group_ref') if household else None,
        'residential_group': household.get('residential_group') if household else None,
        'classification': None, 'classification_record': None, 'target_groups': None,
        'readable': {'age': 'date_of_birth' in subject, 'classification': False,
            'residency': household is not None and 'residential_group_ref' in household},
        'restricted': restricted}
    if household:
        try:
            classes = _rows('Household Classification', filters=[['household', '=', household['name']], ['is_legacy', '=', 0],
                ['is_void', '=', 0], ['valid_from', '<=', cutoff], ['valid_to', '>=', cutoff]],
                fields=['name', 'classification', 'valid_from', 'valid_to'])
            if len(classes) == 1:
                facts['classification'], facts['classification_record'] = classes[0]['classification'], classes[0]['name']
                facts['readable']['classification'] = True
            elif len(classes) > 1:
                restricted.append('Có nhiều kỳ phân loại cùng hiệu lực, cần xác minh kỳ áp dụng.')
            else:
                facts['readable']['classification'] = True
        except QueryError:
            restricted.append('Không có quyền đọc đầy đủ phân loại hộ.')
    try:
        assignments = _rows('Target Group Assignment', filters=[['citizen' if kind == 'Citizen' else 'household', '=', subject['name']],
            ['status', '=', 'ACTIVE'], ['valid_from', '<=', cutoff], ['valid_to', '>=', cutoff]], fields=['target_group'])
        facts['target_groups'] = sorted({r['target_group'] for r in assignments if r.get('target_group')})
    except QueryError:
        restricted.append('Không có quyền đọc đầy đủ nhóm đối tượng.')
    return facts


def _negative_groups(kind, name, groups, cutoff):
    if not groups:
        return False
    # Reviewers see only assigned cases: a visible negative may be superseded by
    # an unreadable later conclusion. Do not turn their partial view into FAIL.
    if frappe.session.user != 'Administrator' and not set(frappe.get_roles()).intersection(
        {'Social Welfare Officer', 'Social Welfare Manager'}
    ):
        return False
    try:
        rows = _rows('Verification Case', filters=[['beneficiary_type', '=', kind],
            ['citizen' if kind == 'Citizen' else 'household', '=', name], ['question_type', '=', 'TARGET_GROUP'],
            ['fact_date', '=', cutoff], ['status', '=', 'COMPLETED'], ['target_group', 'in', groups]],
            fields=['name', 'target_group', 'conclusion', 'completed_at', 'creation'], order_by='completed_at desc, creation desc')
    except QueryError:
        return False
    latest = {}
    for row in rows:
        latest.setdefault(row['target_group'], row['conclusion'])
    return all(latest.get(group) == 'NOT_CONFIRMED' for group in groups)


def evaluate_rules(rules, facts, cutoff, program=None):
    """Three-valued evaluation: lack of readable evidence never proves a negative."""
    details = []
    def add(rule, suffix, title, actual, expected, outcome, reason):
        details.append({'rule': rule['name'], 'code': rule.get('rule_code') or rule['name'], 'condition': suffix,
            'title': title, 'required': bool(rule.get('is_required', 1)), 'actual': actual, 'expected': expected,
            'outcome': outcome, 'reason': reason})
    def compare(rule, suffix, title, actual, expected, known=True, readable=True):
        if not known:
            outcome = 'FAIL' if readable and rule.get('missing_behavior') == 'FAIL' else 'UNKNOWN'
            reason = 'Chưa đọc được dữ kiện cần thiết hoặc chưa có dữ liệu còn hiệu lực.'
            if outcome == 'FAIL':
                reason += ' Quy tắc cấu hình không đạt khi thiếu dữ liệu.'
        elif actual in expected:
            outcome, reason = 'PASS', 'Dữ kiện khớp điều kiện đã cấu hình.'
        else:
            outcome, reason = 'FAIL', 'Dữ kiện đã ghi nhận không khớp điều kiện đã cấu hình.'
        add(rule, suffix, title, actual, expected, outcome, reason)
    if program:
        base = {'name': program['name'], 'rule_code': 'PROGRAM_TARGET', 'is_required': 1}
        if facts['subject_type'] == 'Citizen' and program.get('target_group_ref'):
            rules = [{'name': program['name'], 'rule_code': 'PROGRAM_TARGET', 'is_required': 1,
                'target_groups': [program['target_group_ref']], 'residential_groups': [], 'age_operator': '', 'household_classification': ''}, *rules]
        elif facts['subject_type'] == 'Household' and program.get('target_group') in ('poor', 'near_poor'):
            expected = ['Poor Household' if program['target_group'] == 'poor' else 'Near-poor Household']
            compare(base, 'classification', 'Phân loại hộ của chương trình', facts['classification'], expected, facts['classification'] is not None, facts['readable']['classification'])
    for rule in rules:
        before = len(details)
        groups = rule.get('target_groups')
        if groups is None:
            add(rule, 'groups', 'Nhóm đối tượng', None, None, 'UNKNOWN', 'Không đọc được đầy đủ cấu hình nhóm đối tượng của quy tắc.')
        elif groups:
            actual = facts['target_groups']
            if actual is not None and set(actual).intersection(groups):
                outcome, reason = 'PASS', 'Có bản gán nhóm còn hiệu lực tại ngày đối chiếu.'
            elif actual is not None and _negative_groups(facts['subject_type'], facts['subject'], groups, cutoff):
                outcome, reason = 'FAIL', 'Đã có kết luận xác minh không thuộc các nhóm yêu cầu tại ngày đối chiếu.'
            else:
                outcome, reason = 'UNKNOWN', 'Chưa đủ căn cứ xác định có thuộc nhóm yêu cầu; danh sách trống không chứng minh không thuộc nhóm.'
            add(rule, 'groups', 'Nhóm đối tượng', actual, groups, outcome, reason)
        operator = rule.get('age_operator')
        if operator and facts['subject_type'] == 'Citizen':
            age = facts['age']; low = rule.get('age_from'); high = rule.get('age_to')
            expected = {'GTE': f'>= {low}', 'LTE': f'<= {low}', 'EQ': f'= {low}', 'BETWEEN': f'{low}–{high}'}.get(operator, operator)
            valid_config = low is not None and operator in {'GTE', 'LTE', 'EQ', 'BETWEEN'} and (operator != 'BETWEEN' or high is not None)
            if age is None or not valid_config:
                outcome = 'FAIL' if valid_config and age is None and facts['readable']['age'] and rule.get('missing_behavior') == 'FAIL' else 'UNKNOWN'
            else:
                passed = {'GTE': lambda: age >= low, 'LTE': lambda: age <= low, 'EQ': lambda: age == low,
                    'BETWEEN': lambda: low <= age <= high}[operator]()
                outcome = 'PASS' if passed else 'FAIL'
            add(rule, 'age', 'Độ tuổi', age, expected, outcome,
                'Tuổi tròn tại ngày đối chiếu.' if age is not None else 'Thiếu ngày sinh hợp lệ để tính tuổi.')
        if rule.get('household_classification'):
            accepted = CLASSIFICATIONS.get(rule['household_classification'])
            compare(rule, 'classification', 'Phân loại hộ', facts['classification'], accepted or [],
                facts['classification'] is not None and accepted is not None,
                facts['readable']['classification'] and accepted is not None)
        places = rule.get('residential_groups')
        if places is None:
            add(rule, 'residency', 'Nơi lưu trú', None, None, 'UNKNOWN', 'Không đọc được đầy đủ cấu hình nơi lưu trú của quy tắc.')
        elif places:
            actual = facts['residential_group_ref']
            # Only compare canonical codes; a free-text address alone is insufficient.
            compare(rule, 'residency', 'Tổ dân phố', actual, places, actual is not None and actual != '', facts['readable']['residency'])
        if len(details) == before:
            add(rule, 'configuration', rule.get('rule_name') or 'Điều kiện', None, None, 'UNKNOWN', 'Chưa có điều kiện có thể kiểm tra đầy đủ trong quy tắc này.')
    blocking = [d for d in details if d['required']]
    status = 'NOT_MATCH' if any(d['outcome'] == 'FAIL' for d in blocking) else (
        'INSUFFICIENT' if not blocking or any(d['outcome'] == 'UNKNOWN' for d in blocking) else 'MATCH')
    return status, details


def _erp_comparison(req):
    kind, name = _subject(req)
    policy, version, program, cutoff = _choose_policy(req)
    if policy.get('policy_type') not in (kind, 'Both'):
        raise QueryError(f'Chính sách này dành cho {_display(policy.get("policy_type"))}, không phù hợp loại hồ sơ {_display(kind)} bạn chọn.')
    if program and program.get('beneficiary_type') != kind:
        raise QueryError('Loại đối tượng của chương trình không trùng với hồ sơ cần đối chiếu.')
    facts = _facts(kind, name, cutoff)
    rules = _rules(version['name'], kind)
    status, details = evaluate_rules(rules, facts, cutoff, program)
    labels = {'MATCH': 'Khớp các điều kiện bắt buộc đã cấu hình', 'NOT_MATCH': 'Có điều kiện bắt buộc chưa khớp', 'INSUFFICIENT': 'Chưa đủ căn cứ đối chiếu'}
    answer = [f'Đối chiếu {_display(kind)} {facts["subject"]} với {policy["name"]}, phiên bản {version["name"]}, tại ngày {cutoff}.',
        'Kết quả tham khảo: ' + labels[status] + '.']
    filtered = [d for d in details if req.focus == 'all' or (req.focus == 'missing' and d['outcome'] == 'UNKNOWN')
        or (req.focus == 'failed' and d['outcome'] == 'FAIL') or (req.focus == 'passed' and d['outcome'] == 'PASS')]
    for d in filtered:
        outcome = {'PASS': 'Đạt', 'FAIL': 'Chưa đạt', 'UNKNOWN': 'Cần bổ sung/xác minh'}[d['outcome']]
        actual = ', '.join(_display(v) for v in d['actual']) if isinstance(d['actual'], list) else _display(d['actual'])
        expected = ', '.join(_display(v) for v in d['expected']) if isinstance(d['expected'], list) else _display(d['expected'])
        answer.append(f'- {d["title"]}: {outcome}. Dữ kiện: {actual}; yêu cầu: {expected}. {d["reason"]} Căn cứ: {d["rule"]}/{d["code"]}.' + (' (Tham khảo, không bắt buộc.)' if not d['required'] else ''))
    if not filtered:
        answer.append('Không có điều kiện thuộc nhóm bạn vừa yêu cầu trong kết quả đối chiếu này.')
    answer.extend(f'- Lưu ý dữ liệu: {note}' for note in facts['restricted'])
    answer.append('Đây là đối chiếu theo cấu hình ERP, không thay thế kết quả rà soát hoặc phê duyệt chính thức.')
    return {'answer': '\n'.join(answer), 'sources': [], 'comparison': {'mode': 'erp', 'status': status,
        'subject': facts['subject'], 'subject_type': kind, 'policy': policy['name'], 'version': version['name'],
        'on_date': cutoff, 'details': details}, 'erp_sources': [
            {'doctype': 'Policy', 'name': policy['name']}, {'doctype': 'Policy Version', 'name': version['name']},
            *[{'doctype': 'Policy Rule', 'name': r['name']} for r in rules]],
        '_subject': {'doctype': kind, 'record': facts['subject']}}


def _document_comparison(req, model):
    kind, name = _subject(req)
    if (req.policy.upper().startswith('HG') and kind != 'Household') or (req.policy.upper().startswith('CN') and kind != 'Citizen'):
        raise QueryError('Mã HG dùng đối chiếu hộ gia đình, mã CN dùng đối chiếu công dân. Bạn chọn đúng loại hồ sơ nhé.')
    cutoff = req.on_date or nowdate()
    facts = _facts(kind, name, cutoff)
    where = " AND file_name=%s" if req.document else ''
    params = [rf'^{re.escape(req.policy.upper())}([^[:alnum:]]|$)']
    if req.document:
        params.append(req.document)
    documents = frappe.db.sql("SELECT name,file_name FROM sw_rag_document WHERE status='ready' AND UPPER(file_name) REGEXP %s"
        + where + ' ORDER BY file_name,name LIMIT 11', tuple(params), as_dict=True)
    if not documents:
        raise QueryError(f'Chưa có tài liệu {req.policy} sẵn sàng trong kho RAG để đối chiếu.')
    if len(documents) != 1:
        raise QueryError('Có nhiều tài liệu cùng mã. Bạn chọn tên tệp cụ thể trong dấu ngoặc kép: ' + '; '.join(d.file_name for d in documents[:10]))
    rows = frappe.db.sql('''SELECT d.name AS document,d.file_name,c.page,c.content
        FROM sw_rag_document d JOIN sw_rag_chunk c ON c.document=d.name WHERE d.name=%s
        ORDER BY CAST(SUBSTRING_INDEX(c.name, ':', -1) AS UNSIGNED),c.name LIMIT 41''', documents[0].name, as_dict=True)
    if not rows:
        raise QueryError('Tài liệu chưa có đoạn nội dung để đối chiếu.')
    if not model or not model.configured:
        raise QueryError('Đối chiếu tài liệu cần cấu hình Gemini trên máy chủ. Đối chiếu quy tắc ERP vẫn có thể dùng khi không có Gemini.')
    selected, size = [], 0
    for row in rows[:40]:
        if len(row.content) > 48000:
            raise QueryError('Đoạn tài liệu vượt giới hạn đối chiếu. Bạn nạp lại tài liệu để chia đoạn nhỏ hơn nhé.')
        if size + len(row.content) > 48000:
            break
        selected.append(row); size += len(row.content)
    truncated = len(selected) < len(rows)
    comparison = {'Mã chính sách': req.policy, 'Ngày đối chiếu': cutoff, 'Dữ kiện ERP đọc được': facts,
        'Tài liệu bị giới hạn': truncated,
        'Giới hạn kết luận': 'Chỉ đối chiếu tham khảo từ phần tài liệu đọc được, không xác nhận đủ điều kiện chính thức.',
        'Nội dung muốn làm rõ': req.focus}
    answer = model.chat('Đối chiếu hồ sơ theo tài liệu; giải thích điều kiện đạt, chưa khớp và dữ kiện còn thiếu.',
        source_context(selected), [], comparison=comparison)
    sources = cited_sources(answer, selected)
    if not sources:
        raise QueryError('Chưa tạo được đối chiếu có trích dẫn từ tài liệu. Bạn thử lại hoặc kiểm tra nội dung tệp nhé.')
    if truncated:
        answer += '\nLưu ý: chỉ đối chiếu phần đầu tài liệu trong giới hạn 40 đoạn/48.000 ký tự; chưa đủ căn cứ kết luận toàn bộ điều kiện.'
    answer += '\nĐây là đối chiếu tài liệu tham khảo, không phải quyết định phê duyệt.'
    return {'answer': answer, 'sources': sources, 'comparison': {'mode': 'document', 'status': 'REFERENCE_ONLY',
        'subject': facts['subject'], 'subject_type': kind, 'policy': req.policy, 'on_date': cutoff,
        'truncated': truncated}, '_subject': {'doctype': kind, 'record': facts['subject']}}


def answer_comparison(question, model=None, conversation_id=None):
    cache = frappe.cache(); key = _context_key(conversation_id) if conversation_id else None
    context = cache.get_value(key, user=True) if key else {}
    context = context if isinstance(context, dict) else {}
    req = None
    try:
        req = recognize_comparison(question, context)
        if req is None:
            return None
        if not req.subject or not req.policy:
            missing = 'mã công dân, hộ gia đình hoặc hồ sơ cần đối chiếu' if not req.subject else 'mã chính sách, phiên bản hoặc chương trình cần đối chiếu'
            raise QueryError('Bạn cung cấp thêm ' + missing + ' nhé.')
        result = _document_comparison(req, model) if req.policy_type == 'Document' else _erp_comparison(req)
        subject = result.pop('_subject')
        req.on_date = result['comparison']['on_date']
        if key:
            _remember_context(cache, key, {**subject, 'comparison': asdict(req)})
        return result
    except (QueryError, RAGError) as exc:
        if key and req is not None:
            _remember_context(cache, key, {'comparison': asdict(req)})
        elif key:
            cache.delete_value(key, user=True)
        status = 'MODEL_UNAVAILABLE' if isinstance(exc, RAGError) else 'CLARIFICATION_REQUIRED'
        return {'answer': str(exc), 'sources': [], 'comparison': {'status': status}}
