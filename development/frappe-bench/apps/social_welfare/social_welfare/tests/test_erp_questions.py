"""Offline contract tests. Run: python3 path/to/test_erp_questions.py (no database writes)."""

import copy
import importlib
import io
import json
import sys
import types
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import Mock, patch

APP = Path(__file__).resolve().parents[1]


class Field(types.SimpleNamespace):
    def __getattr__(self, name):
        return None


class Meta:
    def __init__(self, data, denied=()):
        self.fields = [Field(**f) for f in data['fields'] if f.get('fieldname')]
        self.denied = denied
        for f in self.fields:
            if f.fieldname in denied:
                f.permlevel = 1

    def get_permitted_fieldnames(self, **kwargs):
        return [f.fieldname for f in self.fields if f.fieldname not in self.denied]

    def get_field(self, name):
        return next((f for f in self.fields if f.fieldname == name), None)

    def get_permlevel_access(self, **kwargs):
        return [0]


class Cache:
    def __init__(self):
        self.values = {}
        self.expiry = {}
        self.now = 0

    def get_value(self, key, **kwargs):
        if key in self.expiry and self.now >= self.expiry[key]:
            self.delete_value(key)
        return self.values.get(key)

    def set_value(self, key, value, **kwargs):
        self.values[key] = value
        if kwargs.get('expires_in_sec'):
            self.expiry[key] = self.now + kwargs['expires_in_sec']

    def delete_value(self, key, **kwargs):
        self.values.pop(key, None)
        self.expiry.pop(key, None)

    def make_key(self, key, **kwargs):
        return key

    def expire(self, key, ttl):
        if self.get_value(key) is not None:
            self.expiry[key] = self.now + ttl


class TestERPQuestions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Isolate imports so running these offline tests never replaces an actual Frappe session.
        cls.fake = types.ModuleType('frappe')
        utils = types.ModuleType('frappe.utils'); utils.nowdate = lambda: '2026-12-10'
        sessions = types.ModuleType('frappe.sessions')
        sessions.get_expiry_in_seconds = lambda expiry=None: sum(int(p) * factor for p, factor in zip((expiry or '10:00:00').split(':'), (3600, 60, 1)))
        pkg = types.ModuleType('social_welfare'); pkg.__path__ = [str(APP)]
        modules = {'frappe': cls.fake, 'frappe.utils': utils, 'frappe.sessions': sessions, 'social_welfare': pkg}
        for name in ('erp_questions', 'erp_chat_schema', 'rag_helpers', 'chat_intents', 'policy_comparison'):
            modules['social_welfare.' + name] = None
        cls.saved = {name: sys.modules.get(name) for name in modules}
        for name, value in modules.items():
            if value is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = value
        cls.erp = importlib.import_module('social_welfare.erp_questions')
        cls.helpers = importlib.import_module('social_welfare.rag_helpers')
        cls.comparison = importlib.import_module('social_welfare.policy_comparison')
        cls.schemas = {}
        for path in (APP / 'social_welfare/doctype').glob('*/*.json'):
            data = json.loads(path.read_text()); cls.schemas[data['name']] = data

    @classmethod
    def tearDownClass(cls):
        for name, value in cls.saved.items():
            if value is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = value

    def setUp(self):
        self.denied = set(); self.field_denied = {}; self.rows = {}; self.calls = []
        self.fake.session = types.SimpleNamespace(user='officer@example.test', sid='session-one')
        self.fake.get_meta = lambda dt: Meta(self.schemas[dt], self.field_denied.get(dt, ()))
        self.fake.has_permission = lambda dt, *args, **kwargs: dt not in self.denied
        self.fake.get_roles = lambda: ['Social Welfare Officer']
        self.fake.get_list = self.get_list
        self.cache = Cache(); self.fake.cache = lambda: self.cache
        self.fake.get_doc = self.get_doc
        self.documents = {}

    def get_doc(self, dt, name):
        doc = self.documents[(dt, name)]
        doc.check_permission = Mock()
        return doc

    def get_list(self, dt, filters=(), fields=(), limit_page_length=None, order_by='', **kwargs):
        self.calls.append((dt, copy.deepcopy(filters), list(fields)))
        self.assertNotIn(dt, self.denied)
        self.assertNotIn('ignore_permissions', kwargs)
        rows = copy.deepcopy(self.rows.get(dt, []))
        for name, op, value in filters:
            def matches(row):
                actual = row.get(name)
                if op == '=': return actual == value
                if op == '!=': return actual != value
                if op == 'in': return actual in value
                if actual is None: return False
                if op == '>': return actual > value
                if op == '>=': return actual >= value
                if op == '<': return actual < value
                if op == '<=': return actual <= value
                if op == 'between': return value[0] <= actual <= value[1]
                if op == 'like': return str(value).strip('%') in str(actual)
                raise AssertionError(op)
            rows = [r for r in rows if matches(r)]
        if order_by:
            for order in reversed(order_by.split(',')):
                name, direction = order.strip().split()
                rows.sort(key=lambda r: str(r.get(name) or ''), reverse=direction == 'desc')
        return [{f: r.get(f) for f in fields} for r in rows[:limit_page_length]]

    def plan(self, q):
        return self.erp.recognize(q, today='2026-12-10')

    def seed(self):
        self.rows.update({
            'Household': [dict(name='HH-2026-001', household_code='HH-2026-001', head_name='Nguyễn Văn An',
                member_count=3, average_income=900000, is_archived=0, residential_group_ref='TDP-01')],
            'Citizen': [dict(name='CT-001', citizen_code='CT-001', full_name='Nguyễn Văn An', household='HH-2026-001', is_archived=0)],
            'Household Classification': [dict(name='HC-001', household='HH-2026-001', classification='Poor Household',
                is_legacy=0, is_void=0, valid_from='2026-01-01', valid_to='2026-12-31')],
            'Support Program': [dict(name='CTHT-01', code='CTHT-01', program_name='Hỗ trợ', policy_version='PV-001',
                active=1, is_archived=0, start_date='2026-01-01', end_date='2026-12-31')],
            'Policy Version': [dict(name='PV-001', policy='CS-01', version_number='1', status='ACTIVE')],
            'Disbursement': [dict(name='DIS-001', household='HH-2026-001', amount=1000000, status='PAID', paid_on='2026-12-01 08:00:00'),
                dict(name='DIS-002', household='HH-2026-001', amount=500000, status='PENDING', paid_on=None)],
            'Verification History': [dict(name='LSXM-001', household='HH-2026-001', event_type='CONCLUDED', event_at='2026-12-01')],
        })

    def test_recognize_all_business_groups(self):
        cases = [
            ('Liệt kê hộ gia đình', 'Household', 'list'),
            ('Có bao nhiêu công dân?', 'Citizen', 'count'),
            ('Danh sách tổ dân phố', 'Residential Group', 'list'),
            ('Phân loại hộ HH-2026-001 hiện tại', 'Household Classification', 'list'),
            ('Liệt kê nhóm đối tượng', 'Target Group', 'list'),
            ('CT-001 thuộc nhóm nào?', 'Target Group Assignment', 'list'),
            ('Chương trình nào đang mở?', 'Support Program', 'list'),
            ('Hồ sơ hỗ trợ nào chờ duyệt?', 'Support Application', 'list'),
            ('Các đợt rà soát đã hoàn tất', 'Eligibility Run', 'list'),
            ('Đợt ER-001 có bao nhiêu người đủ điều kiện?', 'Eligibility Result', 'count'),
            ('Vì sao kết quả rà soát RES-001 cần xác minh?', 'Eligibility Result', 'explain'),
            ('Hồ sơ xác minh VC-001 đang giao cho ai?', 'Verification Case', 'detail'),
            ('Lịch sử xử lý của hộ HH-2026-001', 'Verification History', 'list'),
            ('Danh sách đối tượng trong đợt phê duyệt AB-001', 'Approval Batch', 'children'),
            ('Hộ HH-2026-001 đã nhận tiền chưa?', 'Disbursement', 'list'),
            ('Danh sách chính sách trong hệ thống', 'Policy', 'list'),
            ('Chương trình CTHT-01 áp dụng phiên bản chính sách nào?', 'Policy Version', 'list'),
            ('Liệt kê quy tắc chính sách PV-001', 'Policy Rule', 'list'),
        ]
        for q, dt, action in cases:
            with self.subTest(q=q):
                p = self.plan(q); self.assertIsNotNone(p)
                self.assertEqual((p.doctype, p.action), (dt, action))
                self.erp.validate_plan(self.erp.asdict(p))

    def test_dates_filters_aggregations(self):
        self.assertIn(['status', '=', 'PAID'], self.plan('Chi trả đã nhận tháng 12 năm 2026').filters)
        self.assertIn(['paid_on', 'between', ['2026-12-01', '2026-12-31']], self.plan('Chi trả tháng 12 năm 2026').filters)
        self.assertIn(['result_status', '=', 'NOT_ELIGIBLE'], self.plan('Kết quả rà soát không đủ điều kiện').filters)
        self.assertIn(['average_income', '<', 1500000.0], self.plan('Liệt kê hộ thu nhập dưới 1,5 triệu').filters)
        self.assertIn(['member_count', '>=', 4], self.plan('Hộ có từ 4 thành viên').filters)
        self.assertEqual(self.plan('Tổng chi trả tháng này').action, 'sum')
        self.assertEqual(self.plan('Hộ có thu nhập cao nhất').action, 'max')
        self.assertEqual(self.plan('Thu nhập trung bình các hộ').action, 'avg')
        self.assertEqual(self.plan('Thống kê hồ sơ hỗ trợ theo từng trạng thái').action, 'group')
        self.assertIn(['assigned_reviewer', '=', '__current_user__'], self.plan('Hồ sơ xác minh giao cho tôi').filters)
        self.assertIn(['gender', '=', 'Female'], self.plan('Liệt kê công dân nữ').filters)
        self.assertIn(['date_of_birth', '<=', '1966-12-10'], self.plan('Công dân từ 60 tuổi').filters)
        self.assertEqual(self.erp.date_range('thang truoc', date(2026, 1, 1)), ('2025-12-01','2025-12-31'))
        self.assertEqual(self.erp.date_range('thang 2 nam 2024', date(2026, 1, 1)), ('2024-02-01','2024-02-29'))

    def test_document_questions_stay_rag(self):
        for q in ('Điều kiện nhận hỗ trợ là gì?', 'Thủ tục hỗ trợ hộ nghèo', 'Tài liệu CN01 quy định gì?', 'Xin chào'):
            with self.subTest(q=q): self.assertIsNone(self.plan(q))

    def test_reads_join_and_effective_classification(self):
        self.seed()
        result = self.erp.execute(self.plan('Hộ HH-2026-001 đã nhận tiền chưa?'))
        self.assertIn('DIS-001', result['answer']); self.assertNotIn('DIS-002', result['answer'])
        result = self.erp.execute(self.plan('Có bao nhiêu hộ nghèo và cận nghèo?'))
        self.assertEqual(result['erp_query']['count'], 1)
        self.rows['Household Classification'][0]['valid_to'] = '2025-12-31'
        result = self.erp.execute(self.plan('Có bao nhiêu hộ nghèo?'))
        self.assertEqual(result['erp_query']['count'], 0)

    def test_program_policy_join_and_history(self):
        self.seed()
        result = self.erp.execute(self.plan('Chương trình CTHT-01 áp dụng phiên bản chính sách nào?'))
        self.assertIn('PV-001', result['answer'])
        result = self.erp.execute(self.plan('Lịch sử xử lý của hộ HH-2026-001'))
        self.assertIn('LSXM-001', result['answer'])

    def test_exact_aggregate_and_date_endpoint(self):
        self.seed()
        result = self.erp.execute(self.plan('Tổng chi trả đã nhận tháng 12 năm 2026'))
        self.assertIn('1,000,000.00', result['answer'])
        self.assertTrue(any(['paid_on', 'between', ['2026-12-01', '2026-12-31 23:59:59']] in filters for _,filters,_ in self.calls))

    def test_denied_doctype_field_and_row(self):
        self.seed(); self.denied.add('Household')
        with self.assertRaises(self.erp.QueryError):
            self.erp.execute(self.plan('Hộ HH-2026-001 đã nhận tiền chưa?'))
        self.denied.clear(); self.field_denied['Household'] = {'average_income'}
        with self.assertRaises(self.erp.QueryError):
            self.erp.execute(self.plan('Hộ có thu nhập cao nhất'))
        self.field_denied.clear()
        # Absence represents Frappe's row filtering; no db.get_value/get_all fallback is available.
        self.rows['Household'] = []
        with self.assertRaises(self.erp.QueryError):
            self.erp.execute(self.plan('Hộ HH-2026-001 đã nhận tiền chưa?'))

    def test_ambiguous_name_asks_for_code(self):
        self.seed()
        self.rows['Household'].append(dict(self.rows['Household'][0], name='HH-2026-002', household_code='HH-2026-002'))
        with self.assertRaisesRegex(self.erp.QueryError, 'nhiều'):
            self.erp.execute(self.erp.Plan('Household', record='Nguyễn Văn An'))

    def test_invalid_plans_cannot_query_arbitrary_data(self):
        cases = [
            {'doctype':'User'}, {'doctype':'Citizen', 'action':'delete'},
            {'doctype':'Citizen','fields':['national_id']}, {'doctype':'Household','fields':['head_member_phone']},
            {'doctype':'Household', 'order_by':'name; DROP TABLE x'},
            {'doctype':'Citizen', 'filters':[['password','=','x']]},
            {'doctype':'Disbursement', 'filters':[['status','=','APPROVED']]},
            {'doctype':'Disbursement', 'filters':[['amount','>',float('inf')]]},
            {'doctype':'Household', 'sql':'select *'}, {'doctype':['User']},
            {'doctype':'Citizen', 'references':[{'doctype':'User','record':'Administrator'}]},
            {'doctype':'Disbursement','filters':[['paid_on','between',[1,2]]]},
        ]
        for data in cases:
            with self.subTest(data=data), self.assertRaises(self.erp.QueryError): self.erp.execute(data)
        self.assertEqual(self.calls, [])

    def test_explicit_child_read_with_parent_permission(self):
        self.rows['Eligibility Result'] = [dict(name='RES-001', result_status='NEED_VERIFICATION')]
        doc = Mock(); doc.meta = self.fake.get_meta('Eligibility Result')
        doc.get.return_value = [dict(rule_code='AGE',rule_name='Tuổi',evaluation='UNKNOWN',reason='Thiếu ngày sinh')]
        self.documents[('Eligibility Result','RES-001')] = doc
        result = self.erp.execute(self.erp.Plan('Eligibility Result', action='explain', record='RES-001'))
        self.assertIn('Thiếu ngày sinh', result['answer']); doc.check_permission.assert_called_once_with('read')
        self.field_denied['Eligibility Result'] = {'rule_details'}
        doc.meta = self.fake.get_meta('Eligibility Result')
        with self.assertRaises(self.erp.QueryError):
            self.erp.execute(self.erp.Plan('Eligibility Result', action='explain', record='RES-001'))

    def test_session_context_isolated_and_ambiguous_results_clear_it(self):
        self.seed()
        self.erp.answer_question('Hộ HH-2026-001', conversation_id='chat-a')
        self.assertEqual(self.cache.get_value(self.erp._context_key('chat-a'))['record'], 'HH-2026-001')
        followup = self.erp.answer_question('Hộ này đã nhận tiền chưa?', conversation_id='chat-a')
        self.assertIn('DIS-001', followup['answer'])
        other = self.erp.answer_question('Hộ này đã nhận tiền chưa?', conversation_id='chat-b')
        self.assertIn('mã hồ sơ', other['answer'])
        self.fake.session.sid = 'session-two'
        other = self.erp.answer_question('Hộ này đã nhận tiền chưa?', conversation_id='chat-a')
        self.assertIn('mã hồ sơ', other['answer'])

    def test_row_cap_never_reports_partial_count(self):
        self.rows['Household'] = [dict(name=f'HH-{i}',is_archived=0) for i in range(self.erp.MAX_ROWS + 1)]
        with self.assertRaisesRegex(self.erp.QueryError, 'vượt'):
            self.erp.execute(self.erp.Plan('Household', action='count'))

    def test_semantic_planner_and_unavailable_api(self):
        self.seed()
        model = Mock(configured=True)
        model.plan_erp_question.return_value = {'route':'erp', 'plan':{'doctype':'Citizen','action':'count'}}
        result = self.erp.answer_question('Trong danh sách có mấy người nhỉ?', model)
        self.assertEqual(result['erp_query']['doctype'], 'Citizen')
        model.plan_erp_question.return_value = {'route':'rag'}
        self.assertIsNone(self.erp.answer_question('Điều kiện nhận hỗ trợ là gì?', model))
        model.plan_erp_question.return_value = {'route':'erp', 'clarification':'Bạn muốn hỏi chương trình nào?'}
        self.assertIn('chương trình nào', self.erp.answer_question('Tôi muốn tìm hồ sơ hỗ trợ',model)['answer'])
        model.plan_erp_question.side_effect = self.helpers.RAGError('unavailable')
        self.assertIn('HH-2026-001', self.erp.answer_question('Hộ HH-2026-001', model)['answer'])

    def test_planner_payload_and_json_validation(self):
        client = self.helpers.GeminiClient('test', 'test', 'test')
        client._request = Mock(return_value={'candidates':[{'content':{'parts':[{'text':'{"route":"rag"}'}]}}]})
        self.assertEqual(client.plan_erp_question('question', {}, {}, today='2026-12-10')['route'], 'rag')
        payload = client._request.call_args.args[1]
        self.assertEqual(payload['generationConfig']['responseMimeType'], 'application/json')
        self.assertIn('2026-12-10',payload['contents'][0]['parts'][0]['text'])
        client._request.return_value = {'candidates':[]}
        with self.assertRaises(self.helpers.RAGError): client.plan_erp_question('question', {}, {})

    def test_write_requests_never_execute(self):
        for q in ('Xóa hộ HH-2026-001', 'Hãy phê duyệt hồ sơ HS-01', 'Cập nhật thu nhập hộ HH-2026-001'):
            self.assertIn('tra cứu', self.erp.answer_question(q)['answer'])
        self.assertEqual(self.calls, [])

    def test_business_links_cannot_guess_via_shared_household(self):
        with self.assertRaises(self.erp.QueryError):
            self.erp._path('Support Application', 'Disbursement')
        path = self.erp._path('Support Program', 'Disbursement')
        self.assertEqual([path[0][0], *[edge[1] for edge in path]], ['Support Program','Approval Batch','Disbursement'])

    def test_followup_member_count_is_not_count_of_households(self):
        self.seed()
        self.erp.answer_question('Hộ HH-2026-001', conversation_id='members')
        result = self.erp.answer_question('Hộ này có bao nhiêu thành viên?', conversation_id='members')
        self.assertIn('Số thành viên: 3', result['answer'])
        self.assertNotEqual(result['erp_query']['action'], 'count')

    def test_named_subject_is_not_dropped_from_payment_query(self):
        self.seed()
        plan = self.plan('Hộ Nguyễn Văn An đã nhận tiền chưa?')
        self.assertEqual(plan.references, [{'doctype':'Household','record':'Nguyễn Văn An'}])
        result = self.erp.execute(plan)
        self.assertEqual(result['erp_query']['count'], 1)

    def test_historical_classification_does_not_use_creation_date(self):
        plan = self.plan('Có bao nhiêu hộ nghèo tại ngày 10/12/2025?')
        self.assertEqual(plan.on_date, '2025-12-10')
        self.assertFalse(any(f[0] == 'creation' for f in plan.filters))
        with self.assertRaises(self.erp.QueryError):
            self.plan('Có bao nhiêu hộ nghèo năm 2025?')

    def test_flash_thinking_budget_and_embedding_payload(self):
        client = self.helpers.GeminiClient('test', 'gemini-3.8-flash', 'gemini-embedding-001')
        payload = {'generationConfig': {'maxOutputTokens': 256, 'temperature': 0.9}}
        with patch.object(self.helpers.urllib.request, 'urlopen', side_effect=lambda *a, **k: io.BytesIO(b'{}')) as request:
            client._request('/models/gemini-3.8-flash:generateContent', payload)
            sent = json.loads(request.call_args.args[0].data)
            self.assertEqual(sent['generationConfig']['thinkingConfig'], {'thinkingLevel':'low'})
            self.assertEqual(sent['generationConfig']['maxOutputTokens'], 2048)
            self.assertEqual(payload['generationConfig']['maxOutputTokens'], 256)
            client._request('/models/gemini-embedding-001:batchEmbedContents', {'requests': []})
            sent = json.loads(request.call_args.args[0].data)
            self.assertNotIn('generationConfig', sent)

    def seed_policy_versions(self):
        self.rows['Policy'] = [dict(name='DEMO-POLICY-DISASTER-2026',policy_code='DEMO-POLICY-DISASTER-2026',policy_name='Thiên tai')]
        self.rows['Policy Version'] = [
            dict(name='PV-001',policy='DEMO-POLICY-DISASTER-2026',version_number='1',status='EXPIRED'),
            dict(name='PV-002',policy='DEMO-POLICY-DISASTER-2026',version_number='2',status='ACTIVE'),
            dict(name='PV-003',policy='OTHER-POLICY',version_number='1',status='ACTIVE'),
        ]

    def test_count_then_list_keeps_policy_in_same_chat(self):
        self.seed_policy_versions()
        result = self.erp.answer_question('DEMO-POLICY-DISASTER-2026 có bao nhiêu phiên bản?',conversation_id='policy-chat')
        self.assertEqual(result['erp_query'], {'doctype':'Policy Version','action':'count','count':2})
        # Simple follow-ups preserve the checked scope even if the LLM would misroute the short utterance.
        model = Mock(configured=True)
        for question in ('liệt kê giúp tôi', 'kể tên các phiên bản đó', 'cho tôi xem danh sách', 'vậy liệt kê cho tôi với nhé'):
            with self.subTest(question=question):
                result = self.erp.answer_question(question,model=model,conversation_id='policy-chat')
                self.assertEqual(result['erp_query']['action'],'list')
                self.assertEqual(result['erp_query']['count'],2)
                self.assertIn('PV-001',result['answer']); self.assertIn('PV-002',result['answer'])
                self.assertNotIn('PV-003',result['answer'])
        model.plan_erp_question.assert_not_called()

    def test_followup_reuses_semantic_filters_and_rechecks_permissions(self):
        self.seed_policy_versions()
        model = Mock(configured=True)
        model.plan_erp_question.return_value={'route':'erp','plan':{
            'doctype':'Policy Version','action':'count',
            'filters':[['policy','=','DEMO-POLICY-DISASTER-2026'],['status','=','ACTIVE']]}}
        first = self.erp.answer_question('Chính sách DEMO-POLICY-DISASTER-2026 có mấy phiên bản đang áp dụng?',model,conversation_id='filtered')
        self.assertEqual(first['erp_query']['count'],1)
        follow = self.erp.answer_question('Liệt kê giúp tôi',conversation_id='filtered')
        self.assertIn('PV-002',follow['answer']); self.assertNotIn('PV-001',follow['answer'])
        self.denied.add('Policy Version')
        follow = self.erp.answer_question('Liệt kê giúp tôi',conversation_id='filtered')
        self.assertIn('không có quyền',follow['answer'])

    def test_query_context_never_picks_one_of_multiple_rows(self):
        self.seed_policy_versions()
        self.erp.answer_question('DEMO-POLICY-DISASTER-2026 có bao nhiêu phiên bản?',conversation_id='many')
        context = next(iter(self.cache.values.values()))
        self.assertIn('query',context); self.assertNotIn('record',context)
        result = self.erp.answer_question('Hồ sơ này đang ở bước nào?',conversation_id='many')
        self.assertIn('mã hồ sơ',result['answer'])

    def test_query_followup_isolated_and_reset_after_topic_change(self):
        self.seed_policy_versions()
        self.erp.answer_question('DEMO-POLICY-DISASTER-2026 có bao nhiêu phiên bản?',conversation_id='a')
        result = self.erp.answer_question('Liệt kê giúp tôi',conversation_id='b')
        self.assertIn('đối tượng nào',result['answer'])
        self.fake.session.sid = 'another-session'
        result = self.erp.answer_question('Liệt kê giúp tôi',conversation_id='a')
        self.assertIn('đối tượng nào',result['answer'])
        self.fake.session.sid = 'session-one'
        self.erp.answer_question('Điều kiện nhận hỗ trợ là gì?',conversation_id='a')
        result = self.erp.answer_question('Liệt kê giúp tôi',conversation_id='a')
        self.assertIn('đối tượng nào',result['answer'])

    def test_new_query_replaces_scope_and_zero_results_stay_empty(self):
        self.seed_policy_versions(); self.seed()
        self.erp.answer_question('DEMO-POLICY-DISASTER-2026 có bao nhiêu phiên bản?',conversation_id='switch')
        self.erp.answer_question('Có bao nhiêu công dân?',conversation_id='switch')
        result = self.erp.answer_question('Liệt kê giúp tôi',conversation_id='switch')
        self.assertEqual(result['erp_query']['doctype'],'Citizen')
        self.assertNotIn('PV-001',result['answer'])

    def test_context_follows_login_session_not_thirty_minutes(self):
        self.seed_policy_versions()
        self.fake.session.data = {'session_expiry': '02:00:00'}
        self.erp.answer_question('DEMO-POLICY-DISASTER-2026 có bao nhiêu phiên bản?',conversation_id='long-session')
        self.cache.now += 31 * 60
        result = self.erp.answer_question('Liệt kê giúp tôi',conversation_id='long-session')
        self.assertEqual(result['erp_query']['count'], 2)
        # Activity elsewhere in ERP extends context too, without issuing a chat query.
        self.cache.now += 110 * 60
        self.erp.refresh_chat_session()
        self.cache.now += 20 * 60
        result = self.erp.answer_question('Liệt kê giúp tôi',conversation_id='long-session')
        self.assertEqual(result['erp_query']['count'], 2)

    def test_logout_clears_only_current_login_contexts(self):
        self.seed_policy_versions()
        self.erp.answer_question('DEMO-POLICY-DISASTER-2026 có bao nhiêu phiên bản?',conversation_id='logout')
        self.fake.session.sid = 'other-login'
        self.erp.answer_question('DEMO-POLICY-DISASTER-2026 có bao nhiêu phiên bản?',conversation_id='logout')
        self.erp.clear_chat_session()
        result = self.erp.answer_question('Liệt kê giúp tôi',conversation_id='logout')
        self.assertIn('đối tượng nào',result['answer'])
        self.fake.session.sid = 'session-one'
        result = self.erp.answer_question('Liệt kê giúp tôi',conversation_id='logout')
        self.assertEqual(result['erp_query']['count'],2)

    def seed_comparison(self):
        self.seed()
        self.rows['Policy'] = [dict(name='CS-01',policy_code='CS-01',policy_name='Chính sách thử',policy_type='Both',is_active=1)]
        self.rows['Policy Version'] = [dict(name='PV-001',policy='CS-01',version_number='1',status='ACTIVE',
            effective_from='2026-01-01',effective_to=None,approved_by='manager',approved_on='2026-01-01',legal_reference='VB-01')]
        self.rows['Support Program'][0].update(beneficiary_type='Household',target_group='poor',target_group_ref=None,cutoff_date='2026-06-01')
        self.rows['Citizen'][0]['date_of_birth'] = '1960-12-10'
        rule = dict(name='PR-001',rule_code='POOR',rule_name='Phân loại hộ',policy_version='PV-001',
            beneficiary_type='Household',age_operator='',age_from=0,age_to=0,
            household_classification='Poor Household',missing_behavior='NEED_VERIFICATION',priority=10,is_required=1,message='')
        self.rows['Policy Rule'] = [rule]
        self.rule_children = {'PR-001':{'target_groups':[], 'residential_groups':[]}}
        parent = Mock(); parent.doctype = 'Policy Rule'; parent.meta = self.fake.get_meta('Policy Rule')
        parent.get.side_effect = lambda key: self.rule_children['PR-001'][key]
        self.documents[('Policy Rule','PR-001')] = parent
        return rule

    def test_comparison_router_requires_intent_not_just_two_ids(self):
        cases = [
            ('Đối chiếu hộ HH-2026-001 với chính sách CS-01', 'Household', 'Policy'),
            ('CT-001 có đủ điều kiện hưởng CN01 không?', 'Citizen', 'Document'),
            ('Hộ HH-2026-001 có được áp dụng PV-001 không?', 'Household', 'Policy Version'),
            ('Hộ HH-2026-001 có đủ điều kiện chương trình CTHT-01 không?', 'Household', 'Support Program'),
            ('Đối chiếu hồ sơ HS-001 với chính sách CS-01', 'Support Application', 'Policy'),
        ]
        for question,subject,policy in cases:
            with self.subTest(question=question):
                req=self.comparison.recognize_comparison(question)
                self.assertEqual((req.subject_type,req.policy_type),(subject,policy))
        for question in ('Liệt kê hồ sơ của HH-2026-001 theo chính sách CS-01', 'Điều kiện nhận hỗ trợ là gì?', 'Có bao nhiêu phiên bản của CS-01?'):
            self.assertIsNone(self.comparison.recognize_comparison(question))

    def test_erp_comparison_matches_and_explains_configured_rules(self):
        self.seed_comparison()
        result=self.comparison.answer_comparison('Đối chiếu hộ HH-2026-001 với chính sách CS-01',conversation_id='compare')
        self.assertEqual(result['comparison']['status'],'MATCH')
        self.assertEqual(result['comparison']['version'],'PV-001')
        self.assertIn('PR-001/POOR',result['answer'])
        self.assertIn('không thay thế',result['answer'])
        self.assertTrue(result['erp_sources'])
        self.assertEqual(result['sources'],[])

    def test_classification_mismatch_and_missing_are_distinct(self):
        self.seed_comparison()
        self.rows['Household Classification'][0]['classification']='Near-poor Household'
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với PV-001')
        self.assertEqual(result['comparison']['status'],'NOT_MATCH')
        self.rows['Household Classification'][0]['valid_to']='2025-12-31'
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với PV-001')
        self.assertEqual(result['comparison']['status'],'INSUFFICIENT')

    def test_age_is_computed_at_comparison_day(self):
        rule=self.seed_comparison()
        rule.update(beneficiary_type='Citizen',age_operator='GTE',age_from=66,household_classification='')
        before=self.comparison.answer_comparison('Đối chiếu CT-001 với PV-001 tại ngày 09/12/2026')
        birthday=self.comparison.answer_comparison('Đối chiếu CT-001 với PV-001 tại ngày 10/12/2026')
        self.assertEqual(before['comparison']['status'],'NOT_MATCH')
        self.assertEqual(birthday['comparison']['status'],'MATCH')

    def test_missing_group_needs_evidence_not_negative_guess(self):
        rule=self.seed_comparison(); rule.update(household_classification='')
        self.rule_children['PR-001']['target_groups']=[{'target_group':'TG-01'}]
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với PV-001')
        self.assertEqual(result['comparison']['status'],'INSUFFICIENT')
        self.rows['Verification Case']=[dict(name='VC-001',beneficiary_type='Household',household='HH-2026-001',
            question_type='TARGET_GROUP',fact_date='2026-12-10',status='COMPLETED',target_group='TG-01',
            conclusion='NOT_CONFIRMED',completed_at='2026-12-10',creation='2026-12-10')]
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với PV-001')
        self.assertEqual(result['comparison']['status'],'NOT_MATCH')
        self.rows['Target Group Assignment']=[dict(name='TGA-001',household='HH-2026-001',target_group='TG-01',status='ACTIVE',
            valid_from='2026-01-01',valid_to='2026-12-31')]
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với PV-001')
        self.assertEqual(result['comparison']['status'],'MATCH')

    def test_comparison_never_uses_draft_expired_or_ambiguous_version(self):
        self.seed_comparison()
        self.rows['Policy Version'].append(dict(self.rows['Policy Version'][0],name='PV-002',version_number='2',status='DRAFT'))
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với chính sách CS-01')
        self.assertEqual(result['comparison']['version'],'PV-001')
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với PV-002')
        self.assertEqual(result['comparison']['status'],'CLARIFICATION_REQUIRED')
        self.rows['Policy Version'][1]['status']='ACTIVE'
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với chính sách CS-01')
        self.assertIn('nhiều phiên bản',result['answer'])
        self.rows['Policy Version'][0]['status']='EXPIRED'
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với PV-001')
        self.assertEqual(result['comparison']['status'],'CLARIFICATION_REQUIRED')

    def test_program_uses_its_pinned_version_and_cutoff(self):
        self.seed_comparison()
        result=self.comparison.answer_comparison('Đối chiếu hộ HH-2026-001 với chương trình CTHT-01')
        self.assertEqual(result['comparison']['on_date'],'2026-06-01')
        self.assertEqual(result['comparison']['version'],'PV-001')
        self.assertEqual(result['comparison']['status'],'MATCH')

    def test_comparison_checks_row_field_and_child_permissions(self):
        self.seed_comparison(); self.denied.add('Household')
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với PV-001')
        self.assertIn('không có quyền',result['answer'])
        self.denied.clear(); self.field_denied['Policy Version']={'approved_on'}
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với PV-001')
        self.assertEqual(result['comparison']['status'],'CLARIFICATION_REQUIRED')
        self.field_denied.clear(); self.field_denied['Policy Rule']={'target_groups'}
        self.documents[('Policy Rule','PR-001')].meta=self.fake.get_meta('Policy Rule')
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với PV-001')
        self.assertEqual(result['comparison']['status'],'INSUFFICIENT')

    def test_comparison_followup_keeps_subject_policy_and_date(self):
        self.seed_comparison(); self.rows['Household Classification']=[]
        first=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với PV-001 tại ngày 01/06/2026',conversation_id='follow')
        follow=self.comparison.answer_comparison('Thiếu thông tin gì?',conversation_id='follow')
        self.assertEqual(follow['comparison']['on_date'],'2026-06-01')
        self.assertEqual(follow['comparison']['subject'],'HH-2026-001')
        self.assertEqual(follow['comparison']['version'],'PV-001')
        self.assertIn('Cần bổ sung/xác minh',follow['answer'])
        self.assertIsNone(self.comparison.answer_comparison('Vì sao?',conversation_id='other-chat'))

    def test_comparison_can_use_subject_from_previous_erp_lookup(self):
        self.seed_comparison()
        self.erp.answer_question('Hộ HH-2026-001',conversation_id='from-erp')
        result=self.comparison.answer_comparison('Hộ này có đủ điều kiện theo chính sách CS-01 không?',conversation_id='from-erp')
        self.assertEqual(result['comparison']['subject'],'HH-2026-001')
        self.assertEqual(result['comparison']['status'],'MATCH')

    def test_missing_policy_and_multiple_subjects_ask_for_clarification(self):
        self.seed_comparison()
        result=self.comparison.answer_comparison('Đối chiếu hộ HH-2026-001',conversation_id='missing')
        self.assertIn('mã chính sách',result['answer'])
        result=self.comparison.answer_comparison('Dùng PV-001',conversation_id='missing')
        self.assertEqual(result['comparison']['status'],'MATCH')
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 và CT-001 với PV-001')
        self.assertIn('một hồ sơ',result['answer'])

    def test_document_comparison_requires_citations_and_bounds_sources(self):
        self.seed_comparison()
        document=Field(name='doc-01',file_name='HG01-chinh-sach.pdf')
        chunk=Field(document='doc-01',file_name=document.file_name,page='1',content='Chính sách thử yêu cầu hộ nghèo.')
        self.fake.db=types.SimpleNamespace(sql=Mock(side_effect=[[document],[chunk]]))
        model=Mock(configured=True); model.chat.return_value='Hồ sơ cần được kiểm tra theo điều kiện trong tài liệu [1].'
        result=self.comparison.answer_comparison('Hộ HH-2026-001 có đủ điều kiện HG01 không?',model)
        self.assertEqual(result['comparison']['status'],'REFERENCE_ONLY')
        self.assertEqual(result['sources'][0]['document'],'doc-01')
        sent=model.chat.call_args.kwargs['comparison']['Dữ kiện ERP đọc được']
        self.assertNotIn('national_id',sent); self.assertNotIn('phone',sent)
        self.fake.db.sql.side_effect=[[document],[chunk]]; model.chat.return_value='Một kết luận không có nguồn.'
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với HG01',model)
        self.assertEqual(result['comparison']['status'],'CLARIFICATION_REQUIRED')

    def test_document_duplicates_are_not_silently_merged(self):
        self.seed_comparison()
        self.fake.db=types.SimpleNamespace(sql=Mock(return_value=[Field(name='d1',file_name='HG01-a.pdf'),Field(name='d2',file_name='HG01-b.pdf')]))
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với HG01')
        self.assertIn('nhiều tài liệu',result['answer'])
        self.assertEqual(self.fake.db.sql.call_count,1)

    def test_unreadable_data_never_becomes_missing_behavior_failure(self):
        rule=self.seed_comparison()
        rule.update(beneficiary_type='Citizen',household_classification='',age_operator='GTE',age_from=60,missing_behavior='FAIL')
        self.field_denied['Citizen']={'date_of_birth'}
        result=self.comparison.answer_comparison('Đối chiếu CT-001 với PV-001')
        self.assertEqual(result['comparison']['status'],'INSUFFICIENT')
        self.field_denied.clear(); self.rows['Citizen'][0]['date_of_birth']=None
        result=self.comparison.answer_comparison('Đối chiếu CT-001 với PV-001')
        self.assertEqual(result['comparison']['status'],'NOT_MATCH')

    def test_untyped_rule_is_never_silently_skipped(self):
        self.seed_comparison()
        self.rows['Policy Rule'].append(dict(self.rows['Policy Rule'][0], name='PR-LEGACY',beneficiary_type=None))
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với PV-001')
        self.assertIn('PR-LEGACY',result['answer'])
        self.assertEqual(result['comparison']['status'],'CLARIFICATION_REQUIRED')

    def test_multiple_document_selection_followup_uses_quoted_filename(self):
        self.seed_comparison()
        self.fake.db=types.SimpleNamespace(sql=Mock(return_value=[Field(name='d1',file_name='HG01-a.pdf'),Field(name='d2',file_name='HG01-b.pdf')]))
        self.comparison.answer_comparison('Đối chiếu HH-2026-001 với HG01',conversation_id='docs')
        context=self.cache.get_value(self.erp._context_key('docs'))
        req=self.comparison.recognize_comparison('Dùng "HG01-b.pdf"',context)
        self.assertEqual(req.document,'HG01-b.pdf')
        self.assertEqual(req.policy_type,'Document')
        self.assertEqual(req.subject,'HH-2026-001')

    def test_optional_failure_does_not_block_required_pass(self):
        rule=self.seed_comparison()
        facts=self.comparison._facts('Household','HH-2026-001','2026-12-10')
        required=dict(rule,target_groups=[],residential_groups=[])
        optional=dict(required,name='PR-OPTIONAL',is_required=0,household_classification='Near-poor Household')
        status,details=self.comparison.evaluate_rules([required,optional],facts,'2026-12-10')
        self.assertEqual(status,'MATCH')
        self.assertTrue(any(d['outcome']=='FAIL' and not d['required'] for d in details))

    def test_document_size_bound_reports_partial_evidence(self):
        self.seed_comparison()
        doc=Field(name='d1',file_name='HG01-test.txt')
        chunks=[Field(document='d1',file_name=doc.file_name,page='1',content='x'*1200) for _ in range(41)]
        self.fake.db=types.SimpleNamespace(sql=Mock(side_effect=[[doc],chunks]))
        model=Mock(configured=True);model.chat.return_value='Đối chiếu tham khảo từ nguồn [1].'
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với HG01',model)
        self.assertTrue(result['comparison']['truncated'])
        self.assertIn('chưa đủ căn cứ kết luận toàn bộ',result['answer'])

    def test_comparison_inherits_policy_filter_without_selecting_a_version(self):
        self.seed_comparison()
        context={'doctype':'Policy Version','result_count':2,'query':{
            'doctype':'Policy Version','action':'count','filters':[['policy','=','CS-01']]}}
        req=self.comparison.recognize_comparison('Hộ HH-2026-001 có đủ điều kiện theo chính sách đó không?',context)
        self.assertEqual((req.policy_type,req.policy),('Policy','CS-01'))
        self.assertEqual(req.subject,'HH-2026-001')

    def test_comparison_ambiguity_does_not_reuse_old_subject(self):
        self.seed_comparison()
        self.comparison.answer_comparison('Đối chiếu HH-2026-001 với PV-001',conversation_id='ambiguous')
        self.comparison.answer_comparison('Đối chiếu HH-2026-001 và CT-001 với PV-001',conversation_id='ambiguous')
        self.assertIsNone(self.cache.get_value(self.erp._context_key('ambiguous')))

    def test_gemini_quota_failure_is_not_an_eligibility_result(self):
        self.seed_comparison()
        doc=Field(name='d1',file_name='HG01-test.txt')
        chunk=Field(document='d1',file_name=doc.file_name,page='1',content='Tài liệu thử')
        self.fake.db=types.SimpleNamespace(sql=Mock(side_effect=[[doc],[chunk]]))
        model=Mock(configured=True);model.chat.side_effect=self.helpers.RAGError('Gemini chạm hạn mức API.',429)
        result=self.comparison.answer_comparison('Đối chiếu HH-2026-001 với HG01',model,conversation_id='quota')
        self.assertEqual(result['comparison']['status'],'MODEL_UNAVAILABLE')
        self.assertEqual(result['sources'],[])
        self.assertIn('hạn mức',result['answer'])
        self.assertIn('comparison',self.cache.get_value(self.erp._context_key('quota')))
        model = Mock(configured=True)
        model.plan_erp_question.return_value={'route':'erp','plan':{
            'doctype':'Policy Version','action':'count','filters':[['policy','=','NO-MATCH']]}}
        self.erp.answer_question('Đếm phiên bản chính sách khác',model,conversation_id='zero')
        result = self.erp.answer_question('Liệt kê giúp tôi',conversation_id='zero')
        self.assertEqual(result['erp_query']['count'],0)
        self.assertNotIn('PV-001',result['answer'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
