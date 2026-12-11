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
        pkg.has_chat_permission = lambda: True
        cls.fake.whitelist = lambda *args, **kwargs: lambda fn: fn
        modules = {'frappe': cls.fake, 'frappe.utils': utils, 'frappe.sessions': sessions, 'social_welfare': pkg}
        for name in ('erp_questions', 'erp_chat_schema', 'rag_helpers', 'chat_intents', 'policy_comparison', 'rag'):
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
        cls.rag = importlib.import_module('social_welfare.rag')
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

    def test_operational_plans_and_context_preserve_the_selected_run(self):
        self.rows['Eligibility Run'] = [dict(name='ER-001', status='RUNNING')]
        self.rows['Eligibility Result'] = [
            dict(name='RES-001', eligibility_run='ER-001', result_status='ELIGIBLE'),
            dict(name='RES-002', eligibility_run='ER-001', result_status='NEED_VERIFICATION'),
            dict(name='RES-003', eligibility_run='ER-002', result_status='NEED_VERIFICATION')]
        model = Mock(configured=False)
        with patch.object(self.rag, '_model', return_value=model):
            first = self.rag.ask('Đợt ER-001 đã hoàn tất chưa?', conversation_id='run')
            self.assertEqual(first['erp_query']['count'], 1)
            count = self.rag.ask('Đợt này có bao nhiêu đối tượng đủ điều kiện?', conversation_id='run')
            self.assertEqual(count['erp_query']['count'], 1)
            results = self.rag.ask('Liệt kê kết quả cần xác minh của đợt này.', conversation_id='run')
            self.assertEqual(results['erp_query']['count'], 1)
            self.assertIn('RES-002', results['answer'])
            self.assertNotIn('RES-003', results['answer'])
        plan = self.plan('Hồ sơ VC-001 đang giao cho ai?')
        self.assertEqual((plan.doctype, plan.record, plan.fields), ('Verification Case', 'VC-001', ['assigned_reviewer']))
        plan = self.plan('Số tiền đề nghị và số tiền được duyệt của hồ sơ HS-001 là bao nhiêu?')
        self.assertEqual(set(plan.fields), {'requested_amount', 'approved_amount'})
        plan = self.plan('Hộ HH-2026-001 có khoản chi trả nào đã hoàn tất?')
        self.assertIn(['status', '=', 'PAID'], plan.filters)

    def test_only_unknown_child_conditions_are_returned_for_followup(self):
        self.rows['Eligibility Result'] = [dict(name='RES-001', result_status='NOT_ELIGIBLE')]
        doc = Mock(); doc.meta = self.fake.get_meta('Eligibility Result')
        doc.get.return_value = [
            dict(rule_name='Chưa rõ', evaluation='UNKNOWN', rule_code='A'),
            dict(rule_name='Không đạt', evaluation='FAIL', rule_code='B')]
        self.documents[('Eligibility Result', 'RES-001')] = doc
        result = self.erp.execute(self.erp.Plan('Eligibility Result', action='explain', record='RES-001', child_evaluation='UNKNOWN'))
        self.assertIn('Chưa rõ', result['answer'])
        self.assertNotIn('Không đạt', result['answer'])

    def test_program_policy_join_and_history(self):
        self.seed()
        result = self.erp.execute(self.plan('Chương trình CTHT-01 áp dụng phiên bản chính sách nào?'))
        self.assertIn('PV-001', result['answer'])
        result = self.erp.execute(self.plan('Lịch sử xử lý của hộ HH-2026-001'))
        self.assertIn('LSXM-001', result['answer'])

    def test_policy_structure_includes_versions_rules_and_restricted_children(self):
        self.rows.update({
            'Policy': [dict(name='CN01', policy_code='CN01', policy_name='Trợ cấp người khuyết tật',
                            policy_type='Citizen', is_active=1)],
            'Policy Version': [dict(name='PV-1', policy='CN01', version_number='1', status='ACTIVE'),
                               dict(name='PV-2', policy='CN01', version_number='2', status='DRAFT')],
            'Policy Rule': [dict(name='PR-1', policy_version='PV-1', rule_name='Độ tuổi',
                                 age_operator='GTE', age_from=60, is_required=1),
                            dict(name='PR-2', policy_version='PV-2', rule_name='Nhóm đối tượng')],
        })
        for code in ('PR-1', 'PR-2'):
            self.documents[('Policy Rule', code)] = Field()
        with patch.object(self.rag, '_model', return_value=Mock(configured=False)), \
             patch.object(self.comparison, '_child_values', side_effect=lambda parent, table, field:
                          ['CN01-KT'] if table == 'target_groups' else None):
            result = self.rag.ask('Xem chính sách CN01 gồm phiên bản và quy tắc trong ERP')
            for value in ('CN01', 'PV-1', 'PV-2', 'PR-1', 'PR-2', '60', 'CN01-KT', 'không có quyền xem'):
                self.assertIn(value, result['answer'])
            self.assertIn('**Chính sách CN01**\n- ', result['answer'])
            self.assertIn('\n\n**Phiên bản PV-1**\n- ', result['answer'])
            self.assertIn('\n\n**Quy tắc PR-1 của PV-1**\n- ', result['answer'])
            for label in ('Bắt buộc:', 'Thứ tự kiểm tra:', 'Giải thích:'):
                self.assertNotIn(label, result['answer'])
            named = self.rag.ask('xem Trợ cấp người khuyết tật gồm những phiên bản nào điều kiện kèm theo trong ERP')
            self.assertIn('PR-1', named['answer'])
            self.assertIn('PR-2', named['answer'])
            self.denied.add('Policy Rule')
            self.assertIn('không có quyền', self.rag.ask('Chính sách CN01 phiên bản và quy tắc trong ERP')['answer'])

    def test_policy_rule_followup_includes_linked_conditions_and_age(self):
        self.rows.update({
            'Policy': [dict(name='CN01', policy_code='CN01', policy_name='Chính sách CN01')],
            'Policy Version': [dict(name='PV-1', policy='CN01', version_number='1')],
            'Policy Rule': [dict(name='PR-1', policy_version='PV-1', rule_name='Điều kiện',
                                 beneficiary_type='Citizen', age_operator='BETWEEN', age_from=6, age_to=18,
                                 household_classification='Poor Household')],
            'Target Group': [dict(name='CN01-KT', group_name='Khuyết tật')],
            'Residential Group': [dict(name='TDP-1', group_name='Hòa Mỹ 1')],
        })
        self.documents[('Policy Rule', 'PR-1')] = Field()
        with patch.object(self.rag, '_model', return_value=Mock(configured=False)), \
             patch.object(self.comparison, '_child_values', side_effect=lambda parent, table, field:
                          ['CN01-KT'] if table == 'target_groups' else ['TDP-1']):
            self.rag.ask('Chính sách CN01 có phiên bản và quy tắc nào trong ERP?', conversation_id='rules')
            result = self.rag.ask('quy tác của chính sách đó', conversation_id='rules')
            for value in ('PR-1', 'Khuyết tật', 'Hòa Mỹ 1', 'hộ nghèo', 'từ 6 đến 18 tuổi'):
                self.assertIn(value, result['answer'])
            for label in ('Bắt buộc:', 'Thứ tự kiểm tra:', 'Giải thích:'):
                self.assertNotIn(label, result['answer'])
            self.assertTrue(all(line.startswith('- ') for line in result['answer'].splitlines()))
            self.denied.add('Policy Rule')
            self.assertIn('không có quyền', self.rag.ask('quy tắc của chính sách đó', conversation_id='rules')['answer'])

    def test_compare_policy_configuration_routes_to_both_sources(self):
        self.rows.update({
            'Policy': [dict(name='HG05', policy_code='HG05', policy_name='Di dời', policy_type='Household')],
            'Policy Version': [dict(name='PV-1', policy='HG05', version_number='1', status='ACTIVE')],
            'Policy Rule': [dict(name='PR-1', policy_version='PV-1', rule_name='Di dời',
                                 beneficiary_type='Household')],
            'Target Group': [dict(name='HG05-DD', group_name='Thuộc quyết định di dời khẩn cấp',
                                  beneficiary_type='Household')],
        })
        self.documents[('Policy Rule', 'PR-1')] = Field()
        self.fake.db = types.SimpleNamespace(sql=Mock(side_effect=[
            [Field(name='doc1', file_name='HG05.docx')],
            [Field(document='doc1', file_name='HG05.docx', page='', content='Quyết định di dời.')],
        ]))
        model = Mock(configured=True)
        model.chat_policy_configuration.return_value = '- Điều kiện di dời có trong tài liệu [1].'
        question = 'Dựa trên tài liệu HG05 trong RAG, các trường đã nhập cho chính sách HG05 trong ERP có phù hợp không?'
        with patch.object(self.rag, '_model', return_value=model), \
             patch.object(self.comparison, '_child_values', side_effect=lambda parent, table, field:
                          ['HG05-DD'] if table == 'target_groups' else []), \
             patch.object(self.rag, '_compare_policy', side_effect=AssertionError('Sai đường đối chiếu')):
            result = self.rag.ask(question)
        self.assertIn('di dời', result['answer'])
        self.assertEqual(result['sources'][0]['filename'], 'HG05.docx')
        args = model.chat_policy_configuration.call_args.args
        self.assertIn('PV-1', args[1])
        self.assertIn('PR-1', args[1])
        self.assertIn('HG05-DD (Thuộc quyết định di dời khẩn cấp, Hộ gia đình)', args[1])
        self.assertIn('Quyết định di dời', args[2])

    def test_compare_policy_and_rules_from_doctype_questions(self):
        self.rows.update({
            'Policy': [dict(name='CN01', policy_code='CN01', policy_name='Trợ cấp', policy_type='Citizen')],
            'Policy Version': [dict(name='PV-1', policy='CN01', version_number='1', status='ACTIVE')],
            'Policy Rule': [dict(name='PR-1', policy_version='PV-1', rule_name='Khuyết tật', beneficiary_type='Citizen')],
            'Target Group': [],
        })
        self.documents[('Policy Rule', 'PR-1')] = Field()
        model = Mock(configured=True)
        model.chat_policy_configuration.return_value = '- Kết quả đối chiếu theo tài liệu [1].'
        questions = (
            'Dựa trên tài liệu CN01 trong RAG, kiểm tra các trường tôi nhập trong doctype chính sách và phiên bản có phù hợp không',
            'Dựa trên tài liệu CN01 trong RAG, kiểm tra các trường tôi nhập trong doctype quy tắc có phù hợp không',
        )
        with patch.object(self.rag, '_model', return_value=model), \
             patch.object(self.comparison, '_child_values', return_value=[]):
            for question in questions:
                self.fake.db = types.SimpleNamespace(sql=Mock(side_effect=[
                    [Field(name='doc-cn01', file_name='CN01.docx')],
                    [Field(document='doc-cn01', file_name='CN01.docx', page='', content='Nội dung chính sách')],
                ]))
                result = self.rag.ask(question)
                self.assertEqual(result['sources'][0]['document'], 'doc-cn01')
                self.assertEqual(model.chat_policy_configuration.call_args.args[0], question)

    def test_compare_different_erp_policy_and_rag_document(self):
        self.rows.update({
            'Policy': [dict(name='HG05', policy_code='HG05', policy_name='Di dời', policy_type='Household')],
            'Policy Version': [dict(name='PV-1', policy='HG05', version_number='1', status='ACTIVE')],
            'Policy Rule': [dict(name='PR-1', policy_version='PV-1', rule_name='Di dời', beneficiary_type='Household')],
            'Target Group': [],
        })
        self.documents[('Policy Rule', 'PR-1')] = Field()
        model = Mock(configured=True)
        model.chat_policy_configuration.return_value = '- Đối chiếu đối tượng theo tài liệu CN01 [1].'
        questions = (
            'Kiểm tra các trường tôi nhập trong doctype quy tắc HG05 có phù hợp với CN01 trong RAG?',
            'Dựa trên tài liệu CN01 trong RAG, so sánh quy tắc HG05 trong ERP.',
        )
        with patch.object(self.rag, '_model', return_value=model), \
             patch.object(self.comparison, '_child_values', return_value=[]):
            for question in questions:
                self.fake.db = types.SimpleNamespace(sql=Mock(side_effect=[
                    [Field(name='doc-cn01', file_name='CN01.docx')],
                    [Field(document='doc-cn01', file_name='CN01.docx', page='', content='Người khuyết tật')],
                ]))
                result = self.rag.ask(question)
                self.assertEqual(result['sources'][0]['document'], 'doc-cn01')
                self.assertIn('CN01', self.fake.db.sql.call_args_list[0].args[1][0])
                self.assertIn('PR-1', model.chat_policy_configuration.call_args.args[1])
                self.assertEqual(result['erp_sources'][0], {'doctype': 'Policy Rule', 'name': 'PR-1'})
                facts = model.chat_policy_configuration.call_args.args[1]
                self.assertNotIn('Mã chính sách:', facts)
                self.assertNotIn('Căn cứ pháp lý:', facts)
                self.assertNotIn('Nơi lưu trú:', facts)

    def test_compare_configuration_requires_specific_version_document_and_citations(self):
        self.rows.update({
            'Policy': [dict(name='HG05', policy_code='HG05', policy_name='Di dời')],
            'Policy Version': [dict(name='PV-1', policy='HG05', version_number='1'),
                               dict(name='PV-2', policy='HG05', version_number='2')],
            'Policy Rule': [],
        })
        question = 'So sánh chính sách HG05 trong ERP với tài liệu HG05 trong RAG có phù hợp không?'
        model = Mock(configured=True)
        with patch.object(self.rag, '_model', return_value=model):
            self.assertIn('nhiều phiên bản', self.rag.ask(question)['answer'])
            self.fake.db = types.SimpleNamespace(sql=Mock(return_value=[
                Field(name='d1', file_name='HG05-a.docx'), Field(name='d2', file_name='HG05-b.docx')]))
            self.assertIn('nhiều tài liệu', self.rag.ask(question + ' Phiên bản 1')['answer'])
            self.fake.db.sql.side_effect = [
                [Field(name='d1', file_name='HG05-a.docx')],
                [Field(document='d1', file_name='HG05-a.docx', page='', content='Điều kiện hỗ trợ.')]
            ]
            model.chat_policy_configuration.return_value = 'Đã so sánh.'
            self.assertIn('chưa tạo được', self.rag.ask(question + ' Phiên bản 1')['answer'].lower())

    def test_program_beneficiaries_followup_uses_eligibility_or_paid_status(self):
        self.rows.update({
            'Support Program': [dict(name='CT-CN01', code='CT-CN01', is_archived=0)],
            'Eligibility Run': [dict(name='ER-1', support_program='CT-CN01')],
            'Eligibility Result': [
                dict(name='RES-1', eligibility_run='ER-1', citizen='CT-1', result_status='ELIGIBLE'),
                dict(name='RES-2', eligibility_run='ER-1', citizen='CT-2', result_status='NEED_VERIFICATION')],
            'Approval Batch': [dict(name='AB-1', support_program='CT-CN01')],
            'Disbursement': [
                dict(name='DIS-1', approval_batch='AB-1', citizen='CT-2', status='PAID'),
                dict(name='DIS-2', approval_batch='AB-1', citizen='CT-1', status='PENDING')],
            'Citizen': [dict(name='CT-1', full_name='An'), dict(name='CT-2', full_name='Bình')],
        })
        context = {'doctype': 'Support Program', 'record': 'CT-CN01'}
        result = self.erp._program_beneficiaries('danh sách các công dân được hưởng chính sách này', context)
        self.assertIn('đủ điều kiện', result['answer'])
        self.assertIn('An', result['answer'])
        self.assertNotIn('Bình', result['answer'])
        result = self.erp._program_beneficiaries('danh sách công dân đã nhận chương trình CT-CN01', {})
        self.assertIn('Bình', result['answer'])
        self.assertNotIn('An', result['answer'])
        self.denied.add('Eligibility Result')
        with self.assertRaises(self.erp.QueryError):
            self.erp._program_beneficiaries('danh sách công dân được hưởng chương trình CT-CN01', {})
        with self.assertRaises(self.erp.QueryError):
            self.erp._program_beneficiaries('danh sách công dân được hưởng chính sách này', {})

    def test_program_citizen_reason_uses_latest_completed_run_and_failed_details(self):
        self.rows.update({
            'Support Program': [dict(name='CT-CN01', code='CT-CN01', is_archived=0)],
            'Citizen': [dict(name='CD-11', citizen_code='CD-11', full_name='Ngô Thị Thu', is_archived=0),
                        dict(name='CD-12', citizen_code='CD-12', full_name='Người khác', is_archived=0)],
            'Eligibility Run': [dict(name='ER-1', support_program='CT-CN01', status='COMPLETED', started_at='2026-12-01'),
                                dict(name='ER-2', support_program='CT-CN01', status='COMPLETED', started_at='2026-12-02'),
                                dict(name='ER-3', support_program='CT-CN01', status='RUNNING', started_at='2026-12-03')],
            'Eligibility Result': [dict(name='RES-1', eligibility_run='ER-1', citizen='CD-11', result_status='ELIGIBLE'),
                                   dict(name='RES-2', eligibility_run='ER-2', citizen='CD-11', result_status='NOT_ELIGIBLE'),
                                   dict(name='RES-3', eligibility_run='ER-2', citizen='CD-12', result_status='NOT_ELIGIBLE')],
        })
        doc = Mock(); doc.meta = self.fake.get_meta('Eligibility Result')
        doc.get.return_value = [dict(rule_code='A', rule_name='Xác nhận khuyết tật', evaluation='FAIL', reason='Không có xác nhận'),
                                dict(rule_code='B', rule_name='Điều kiện khác', evaluation='PASS')]
        self.documents[('Eligibility Result', 'RES-2')] = doc
        with patch.object(self.rag, '_model', return_value=Mock(configured=False)):
            result = self.rag.ask('Vì sao công dân CD-11 không đủ điều kiện trong chương trình CT-CN01?')
        self.assertIn('CD-11', result['answer'])
        self.assertIn('ER-2', result['answer'])
        self.assertIn('Không có xác nhận', result['answer'])
        self.assertNotIn('Điều kiện khác', result['answer'])
        self.assertNotIn('CD-12', result['answer'])
        self.denied.add('Eligibility Result')
        with self.assertRaises(self.erp.QueryError):
            self.erp._program_beneficiaries('Vì sao công dân CD-11 không đủ điều kiện trong chương trình CT-CN01?', {})

    def test_program_citizen_reason_does_not_assume_outdated_result(self):
        self.rows.update({
            'Support Program': [dict(name='CT-CN01', code='CT-CN01', is_archived=0)],
            'Citizen': [dict(name='CD-11', citizen_code='CD-11', is_archived=0)],
            'Eligibility Run': [dict(name='ER-1', support_program='CT-CN01', status='COMPLETED', started_at='2026-12-01'),
                                dict(name='ER-2', support_program='CT-CN01', status='COMPLETED', started_at='2026-12-02')],
            'Eligibility Result': [dict(name='RES-1', eligibility_run='ER-1', citizen='CD-11', result_status='NOT_ELIGIBLE')],
        })
        result = self.erp._program_beneficiaries('Vì sao công dân CD-11 không đủ điều kiện trong chương trình CT-CN01?', {})
        self.assertIn('Không tìm thấy kết quả', result['answer'])
        self.assertIn('ER-2', result['answer'])
        self.assertNotIn('RES-1', result['answer'])

    def test_program_question_replaces_previous_policy_context(self):
        self.rows.update({
            'Support Program': [dict(name='CT-CN01', code='CT-CN01', is_archived=0)],
            'Eligibility Run': [dict(name='ER-1', support_program='CT-CN01')],
            'Eligibility Result': [dict(name='RES-1', eligibility_run='ER-1', citizen='CT-1', result_status='ELIGIBLE')],
            'Citizen': [dict(name='CT-1', full_name='Nguyễn An')],
        })
        self.erp._remember_context(self.cache, self.erp._context_key('switch'),
                                   {'doctype': 'Policy', 'record': 'HG05'})
        with patch.object(self.rag, '_model', return_value=Mock(configured=False)):
            result = self.rag.ask('Danh sách công dân đủ điều kiện theo chương trình CT-CN01.', conversation_id='switch')
        self.assertIn('CT-CN01', result['answer'])
        self.assertIn('Nguyễn An', result['answer'])
        self.assertNotIn('HG05', result['answer'])
        context = self.cache.get_value(self.erp._context_key('switch'))
        self.assertEqual((context['doctype'], context['record']), ('Support Program', 'CT-CN01'))

    def test_program_code_and_ineligible_followup(self):
        self.rows.update({
            'Support Program': [dict(name='CT-CN02', code='CT-CN02', is_archived=0)],
            'Eligibility Run': [dict(name='ER-2', support_program='CT-CN02')],
            'Eligibility Result': [
                dict(name='RES-1', eligibility_run='ER-2', citizen='CT-1', result_status='ELIGIBLE'),
                dict(name='RES-2', eligibility_run='ER-2', citizen='CT-2', result_status='NOT_ELIGIBLE')],
            'Citizen': [dict(name='CT-1', full_name='An'), dict(name='CT-2', full_name='Bình')],
        })
        self.assertEqual(self.erp.code_type('CT-CN02'), 'Support Program')
        self.assertEqual(self.erp.code_type('CT-000001'), 'Citizen')
        with patch.object(self.rag, '_model', return_value=Mock(configured=False)):
            result = self.rag.ask('những ai không đủ điều kiện của chương trinhg CT-CN02', conversation_id='program')
            self.assertIn('Bình', result['answer'])
            self.assertNotIn('An (', result['answer'])
            result = self.rag.ask('những ai không đủ điều kiện', conversation_id='program')
            self.assertIn('CT-CN02', result['answer'])
            self.assertIn('Bình', result['answer'])

    def test_household_classification_history_by_short_code(self):
        self.rows['Household'] = [dict(name=code, is_archived=0) for code in ('H09', 'H07', 'HG7')]
        self.rows['Household Classification'] = [
            dict(name='HC-1', household='H09', period='2025', valid_from='2025-01-01',
                 valid_to='2025-12-31', classification='Poor Household', is_void=1),
            dict(name='HC-2', household='H09', period='2026', valid_from='2026-01-01',
                 valid_to='2026-12-31', classification='Normal'),
            dict(name='HC-3', household='HG7', period='2024', classification='Near-poor Household', is_legacy=1),
        ]
        model = Mock(configured=True)
        question = '- Lịch sử phân loại của hộ HG9 này thế nào?'
        reply = self.erp.answer_question(question, model)
        self.assertEqual(reply['erp_query']['count'], 2)
        self.assertIn('H09', reply['answer'])
        self.assertLess(reply['answer'].index('2026'), reply['answer'].index('2025'))
        self.assertIn('đã hủy hiệu lực', reply['answer'])
        with patch.object(self.rag, '_model', return_value=Mock(configured=False)):
            formatted = self.rag.ask(question)['answer']
            self.assertIn('**Phân loại hộ HC-2**', formatted)
            self.assertIn('\n\n**Phân loại hộ HC-1**', formatted)
            self.assertIn('\n- Kỳ phân loại: 2026', formatted)
        exact = self.erp.answer_question(question.replace('HG9', 'HG7'), model)
        self.assertIn('HG7', exact['answer'])
        self.assertIn('dữ liệu cũ', exact['answer'])
        model.plan_erp_question.assert_not_called()
        self.denied.add('Household Classification')
        denied = self.erp.answer_question(question, model)
        self.assertNotIn('erp_query', denied)
        self.assertNotIn('2026', denied['answer'])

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

    def test_rag_history_is_context_not_additional_questions_to_answer(self):
        client = self.helpers.GeminiClient('test', 'test', 'test')
        client._request = Mock(return_value={'candidates': [{'content': {'parts': [{'text': 'Đáp án [1]'}]}}]})
        history = [{'role': 'user', 'content': 'Nhóm 05 và 06 là gì?'}]
        client.chat('Điều kiện phân loại hộ nghèo là gì?', 'NGUỒN [1] nội dung hộ nghèo', history)
        payload = client._request.call_args.args[1]
        self.assertEqual(len(payload['contents']), 1)
        text = payload['contents'][0]['parts'][0]['text']
        self.assertIn('không trả lời lại', text)
        self.assertIn('Nhóm 05 và 06 là gì?', text)
        self.assertTrue(text.endswith('Câu hỏi hiện tại cần trả lời:\nĐiều kiện phân loại hộ nghèo là gì?'))
        self.assertIn('không nhắc đến chủ đề cũ', payload['systemInstruction']['parts'][0]['text'])
        client.chat('Điều kiện phân loại hộ nghèo là gì?', 'NGUỒN [1]', [])
        self.assertEqual(client._request.call_args.args[1]['contents'][0]['parts'][0]['text'], 'Điều kiện phân loại hộ nghèo là gì?')

    def test_policy_form_suggestion_uses_matching_rag_document(self):
        document = Field(name='doc-cn01', file_name='CN01-tro-cap.docx')
        chunk = Field(document='doc-cn01', file_name=document.file_name, page='', content='Trợ cấp người khuyết tật nặng.')
        self.fake.db = types.SimpleNamespace(sql=Mock(side_effect=[[document], [chunk]]))
        model = Mock(configured=True)
        model.propose_policy_fields.return_value = '- Mã chính sách: CN01\n- Nội dung: trợ cấp người khuyết tật [1]'
        question = 'Dựa trên tài liệu CN01 trong RAG, đề xuất các trường để nhập DocType Chính sách ERP.'
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag.ask(question)
        self.assertEqual(result['sources'][0]['document'], 'doc-cn01')
        self.assertEqual(model.propose_policy_fields.call_args.args[1], 'CN01')
        self.assertIn('người khuyết tật', model.propose_policy_fields.call_args.args[2])
        self.assertEqual(self.fake.db.sql.call_count, 2)

    def test_program_form_suggestion_uses_named_rag_document(self):
        document = Field(name='doc-cn01', file_name='CN01-tro-cap.docx')
        chunk = Field(document='doc-cn01', file_name=document.file_name, page='', content='Trợ cấp người khuyết tật.')
        self.fake.db = types.SimpleNamespace(sql=Mock(side_effect=[[document], [chunk]]))
        model = Mock(configured=True)
        model.propose_program_fields.return_value = '- Đối tượng nhận hỗ trợ: Công dân [1]'
        question = 'Dựa trên tài liệu CN01 trong RAG, hãy đề xuất các trường để tôi nhập vào DocType chương trình hỗ trợ trong ERP.'
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag.ask(question)
        self.assertEqual(result['sources'][0]['document'], 'doc-cn01')
        self.assertEqual(model.propose_program_fields.call_args.args[1], 'CN01')
        model.propose_policy_fields.assert_not_called()
        model.propose_rule_fields.assert_not_called()

    def test_program_suggestion_lists_accessible_policy_versions(self):
        self.rows.update({
            'Policy': [dict(name='CN01', policy_code='CN01')],
            'Policy Version': [dict(name='PV-00104', policy='CN01', status='ACTIVE', effective_from='2026-12-01'),
                               dict(name='PV-00105', policy='CN01', status='DRAFT')],
        })
        doc = Field(name='doc-cn01', file_name='CN01.docx')
        chunk = Field(document='doc-cn01', file_name='CN01.docx', page='', content='Hỗ trợ người khuyết tật.')
        self.fake.db = types.SimpleNamespace(sql=Mock(side_effect=[[doc], [chunk]]))
        model = Mock(configured=True)
        model.propose_program_fields.return_value = '- Đối tượng: Công dân [1]'
        question = 'Dựa trên tài liệu CN01 trong RAG đề xuất các trường nhập chương trình hỗ trợ ERP.'
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag.ask(question)
        self.assertIn('PV-00104', result['answer'])
        self.assertIn('PV-00105', result['answer'])
        self.assertIn('kiểm tra phê duyệt', result['answer'])
        self.assertEqual([source['name'] for source in result['erp_sources']], ['PV-00104', 'PV-00105'])
        self.assertTrue(model.propose_program_fields.call_args.kwargs['omit_version'])

    def test_program_suggestion_does_not_expose_inaccessible_versions(self):
        self.rows['Policy'] = [dict(name='CN01', policy_code='CN01')]
        self.denied.add('Policy Version')
        doc = Field(name='doc-cn01', file_name='CN01.docx')
        chunk = Field(document='doc-cn01', file_name='CN01.docx', page='', content='Hỗ trợ người khuyết tật.')
        self.fake.db = types.SimpleNamespace(sql=Mock(side_effect=[[doc], [chunk]]))
        model = Mock(configured=True)
        model.propose_program_fields.return_value = '- Đối tượng: Công dân [1]'
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag.ask('Dựa trên tài liệu CN01 trong RAG đề xuất các trường nhập chương trình hỗ trợ ERP.')
        self.assertIn('Chưa thể xác định phiên bản', result['answer'])
        self.assertNotIn('erp_sources', result)

    def test_program_form_prompt_handles_variable_amounts_and_unverified_links(self):
        client = self.helpers.GeminiClient('test', 'test', 'test')
        client._request = Mock(return_value={'candidates': [{'content': {'parts': [{'text': 'Đề xuất [1]'}]}}]})
        client.propose_program_fields('nhập CN01', 'CN01', 'NGUỒN [1]')
        prompt = client._request.call_args.args[1]['systemInstruction']['parts'][0]['text']
        self.assertIn('không tự chọn một mức chung', prompt)
        self.assertIn('không bịa mã PV', prompt)
        self.assertIn('không tạo hay sửa bản ghi ERP', prompt)

    def test_program_configuration_comparison_requires_program_and_document(self):
        question = 'Dựa trên tài liệu CN01 trong RAG, kiểm tra các trường tôi nhập trong doctype chương trình hỗ trợ có đúng không?'
        missing = self.rag._compare_program_configuration(question)
        self.assertIn('mã chương trình', missing['answer'])
        self.rows.update({
            'Support Program': [dict(name='CT-CN01', code='CT-CN01', program_name='Trợ cấp',
                                     beneficiary_type='Citizen', policy_version='PV-1', support_amount=810000, is_archived=0)],
            'Policy Version': [dict(name='PV-1', policy='CN01', status='ACTIVE')],
        })
        doc = Field(name='doc-cn01', file_name='CN01.docx')
        chunk = Field(document='doc-cn01', file_name='CN01.docx', page='', content='Mức hỗ trợ theo tình huống.')
        self.fake.db = types.SimpleNamespace(sql=Mock(side_effect=[[doc], [chunk]]))
        model = Mock(configured=True)
        model.chat_program_configuration.return_value = '- Mức hỗ trợ: cần kiểm tra từng trường hợp [1].'
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag.ask(question + ' Chương trình CT-CN01.')
        self.assertEqual(result['sources'][0]['document'], 'doc-cn01')
        self.assertEqual(result['erp_sources'][0]['name'], 'CT-CN01')
        self.assertEqual(result['erp_sources'], [{'doctype': 'Support Program', 'name': 'CT-CN01'}])
        facts = model.chat_program_configuration.call_args.args[1]
        self.assertNotIn('policy_version', facts)
        self.assertNotIn('policy_version_details', facts)
        self.assertEqual(facts['support_amount'], 810000)

    def test_program_configuration_comparison_respects_program_permission(self):
        self.denied.add('Support Program')
        result = self.rag._compare_program_configuration(
            'Kiểm tra các trường chương trình CT-CN01 trong ERP có phù hợp tài liệu CN01 trong RAG không?')
        self.assertIn('không có quyền', result['answer'])

    def test_program_configuration_comparison_prompt_is_concise_and_does_not_require_matching_names(self):
        client = self.helpers.GeminiClient('test', 'test', 'test')
        client._request = Mock(return_value={'candidates': [{'content': {'parts': [{'text': 'Đối chiếu [1]'}]}}]})
        client.chat_program_configuration('Câu hỏi', {}, 'NGUỒN [1]')
        system = client._request.call_args.args[1]['systemInstruction']['parts'][0]['text']
        self.assertIn('Mỗi mục một dòng', system)
        self.assertIn('không giống nguyên văn tên chính sách', system)
        self.assertIn('Không kiểm tra hay nhắc đến phiên bản chính sách', system)

    def test_program_form_from_version_uses_parent_policy_rag_document(self):
        self.rows.update({
            'Policy': [dict(name='HG01', policy_code='HG01', policy_name='Hỗ trợ tiền điện')],
            'Policy Version': [dict(name='PV-00114', policy='HG01', version_number='1', status='ACTIVE')],
        })
        document = Field(name='doc-hg01', file_name='HG01-ho-tro.docx')
        chunk = Field(document='doc-hg01', file_name=document.file_name, page='', content='Hỗ trợ tiền điện cho hộ nghèo.')
        self.fake.db = types.SimpleNamespace(sql=Mock(side_effect=[[document], [chunk]]))
        model = Mock(configured=True)
        model.propose_program_fields.return_value = '- Đối tượng nhận hỗ trợ: Hộ gia đình [1]'
        question = 'Dựa trên tài liệu PV-00114 trong ERP, hãy đề xuất các trường để tôi nhập vào DocType chương trình hỗ trợ trong ERP.'
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag.ask(question)
        self.assertEqual(result['sources'][0]['document'], 'doc-hg01')
        self.assertEqual(model.propose_program_fields.call_args.args[1], 'HG01')
        self.assertEqual(model.propose_program_fields.call_args.kwargs['verified_version']['name'], 'PV-00114')
        self.assertEqual(result['erp_sources'][0]['name'], 'PV-00114')

    def test_program_form_from_version_respects_parent_policy_permissions(self):
        self.rows.update({'Policy': [dict(name='HG01', policy_code='HG01')],
                          'Policy Version': [dict(name='PV-00114', policy='HG01')]})
        self.denied.add('Policy')
        with patch.object(self.rag, '_model', return_value=Mock(configured=True)):
            result = self.rag.ask('Dựa trên PV-00114, đề xuất các trường nhập chương trình hỗ trợ ERP')
        self.assertIn('không có quyền', result['answer'])

    def test_policy_form_suggestion_refuses_ambiguous_document(self):
        documents = [Field(name='d1', file_name='CN01-a.docx'), Field(name='d2', file_name='CN01-b.docx')]
        self.fake.db = types.SimpleNamespace(sql=Mock(return_value=documents))
        model = Mock(configured=True)
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag._propose_policy_fields('Gợi ý các trường để nhập chính sách CN01 trong ERP')
        self.assertIn('nhiều tài liệu', result['answer'])
        model.propose_policy_fields.assert_not_called()

    def test_rule_form_suggestion_uses_only_named_policy_document(self):
        document = Field(name='doc-cn01', file_name='CN01-tro-cap.docx')
        chunk = Field(document='doc-cn01', file_name=document.file_name, page='', content='Người khuyết tật nặng.')
        self.fake.db = types.SimpleNamespace(sql=Mock(side_effect=[[document], [chunk]]))
        model = Mock(configured=True)
        model.propose_rule_fields.return_value = '- Hỗ trợ cho: Công dân [1]\n- Nhóm cư dân: Người khuyết tật nặng [1]'
        question = 'Dựa trên tài liệu CN01, đề xuất các trường quy tắc xét duyệt để cán bộ nhập.'
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag.ask(question)
        self.assertEqual(result['sources'][0]['document'], 'doc-cn01')
        self.assertEqual(model.propose_rule_fields.call_args.args[1], 'CN01')
        model.propose_policy_fields.assert_not_called()

    def test_rule_form_prompt_omits_unsubstantiated_fields(self):
        client = self.helpers.GeminiClient('test', 'test', 'test')
        client._request = Mock(return_value={'candidates': [{'content': {'parts': [{'text': 'Đề xuất [1]'}]}}]})
        client.propose_rule_fields('quy tắc CN01', 'CN01', 'NGUỒN [1]')
        prompt = client._request.call_args.args[1]['systemInstruction']['parts'][0]['text']
        self.assertIn('Bỏ qua trường không có thông tin', prompt)
        self.assertIn('không bịa mã', prompt)
        self.assertIn('hai đầu bao gồm', prompt)

    def test_policy_form_prompt_limits_inference(self):
        client = self.helpers.GeminiClient('test', 'test', 'test')
        client._request = Mock(return_value={'candidates': [{'content': {'parts': [{'text': 'Đề xuất [1]'}]}}]})
        client.propose_policy_fields('nhập CN01', 'CN01', 'NGUỒN [1]')
        prompt = client._request.call_args.args[1]['systemInstruction']['parts'][0]['text']
        self.assertIn('không suy từ tiền tố mã', prompt)
        self.assertIn('không tự tạo hay sửa dữ liệu ERP', prompt)
        self.assertIn('chưa đủ căn cứ', prompt)
        for field in ('Thời gian', 'Căn cứ pháp lý'):
            self.assertIn(field, prompt)
        self.assertIn('không tạo hai dòng riêng', prompt)
        self.assertIn('không tự động là ngày hiệu lực của phiên bản ERP', prompt)

    def test_write_requests_never_execute(self):
        for q in ('Xóa hộ HH-2026-001', 'Hãy phê duyệt hồ sơ HS-01', 'Cập nhật thu nhập hộ HH-2026-001'):
            self.assertIn('tra cứu', self.erp.answer_question(q)['answer'])
        self.assertEqual(self.calls, [])

    def test_single_program_details_are_formatted_on_separate_lines(self):
        self.rows['Support Program'] = [dict(name='CT-CN01', code='CT-CN01',
            program_name='Khuyết tật đã đối chiếu', description='Đối chiếu giấy xác nhận.',
            start_date='2026-12-01', end_date='2026-12-31', support_amount=810000,
            beneficiary_type='Citizen', is_archived=0)]
        plan = self.erp.Plan('Support Program', action='detail', record='CT-CN01')
        result = self.erp.execute(plan)
        self.assertIn('Chương trình hỗ trợ CT-CN01:', result['answer'])
        self.assertIn('\n- Tên chương trình:', result['answer'])
        self.assertIn('\n- Mức hỗ trợ:', result['answer'])
        self.assertGreater(result['_list_size'], 1)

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

    def test_policy_explanation_uses_matching_rag_document(self):
        document = Field(name='doc-hg05', file_name='HG05-policy.docx')
        chunk = Field(document='doc-hg05', file_name='HG05-policy.docx', page='', content='Điều kiện di dời khẩn cấp.')
        self.fake.db = types.SimpleNamespace(sql=Mock(side_effect=[[document], [chunk]]))
        model = Mock(configured=True, embedding_model='gemini-embedding-001')
        model.chat.return_value = 'HG05 hỗ trợ hộ phải di dời khẩn cấp [1].'
        question = 'Mã chính sách HG05 giải thích thông tin chính sách này'
        with patch.object(self.rag, '_model', return_value=model), \
             patch.object(self.rag, '_compare_policy', return_value=None), \
             patch.object(self.erp, 'answer_question') as erp_answer:
            result = self.rag.ask(question)
        erp_answer.assert_not_called()
        self.assertIn('di dời khẩn cấp', result['answer'])
        self.assertEqual(result['sources'], [{'document': 'doc-hg05', 'filename': 'HG05-policy.docx', 'page': ''}])
        self.assertIn('HG05', self.fake.db.sql.call_args_list[0].args[1][1])

    def test_policy_explanation_does_not_mix_documents_with_same_code(self):
        documents = [Field(name='a', file_name='HG05-v1.docx'), Field(name='b', file_name='HG05-v2.docx')]
        self.fake.db = types.SimpleNamespace(sql=Mock(return_value=documents))
        model = Mock(configured=True, embedding_model='gemini-embedding-001')
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag._explain_policy_document('Giải thích chính sách HG05')
        self.assertIn('nhiều tài liệu', result['answer'])
        self.assertEqual(self.fake.db.sql.call_count, 1)
        model.chat.assert_not_called()

    def test_policy_explanation_can_select_named_document(self):
        document = Field(name='doc-v2', file_name='HG05-v2.docx')
        chunk = Field(document='doc-v2', file_name='HG05-v2.docx', page='', content='Điều kiện phiên bản hai.')
        self.fake.db = types.SimpleNamespace(sql=Mock(side_effect=[[document], [chunk]]))
        model = Mock(configured=True, embedding_model='gemini-embedding-001')
        model.chat.return_value = 'Phiên bản hai [1].'
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag._explain_policy_document('Giải thích chính sách HG05 theo "HG05-v2.docx"')
        self.assertEqual(self.fake.db.sql.call_args_list[0].args[1][-1], 'HG05-v2.docx')
        self.assertEqual(result['sources'][0]['document'], 'doc-v2')

    def test_rag_document_inventory_lists_every_document_without_vector_search(self):
        rows = [Field(name=f'doc-{index}', file_name=f'DOC-{index}.docx',
            status='ready' if index < 6 else 'pending', error='') for index in range(1, 7)]
        self.fake.db = types.SimpleNamespace(sql=Mock(return_value=rows))
        key = self.erp._context_key('rag-list')
        self.cache.set_value(key, {'doctype': 'Policy', 'record': 'CN07'}, user=True)
        with patch.object(self.rag, '_model', side_effect=AssertionError('Gemini must not be called')), \
             patch.object(self.rag, '_compare_policy', side_effect=AssertionError('Comparison must not be called')):
            result = self.rag.ask('Liệt kê các tài liệu trong RAG', conversation_id='rag-list')
        self.assertIn('6 tài liệu', result['answer'])
        for row in rows:
            self.assertIn(row.file_name, result['answer'])
        self.assertIn('Đang xử lý', result['answer'])
        self.assertEqual(len(result['sources']), 5)
        self.assertIsNone(self.cache.get_value(key))
        self.fake.db.sql.assert_called_once()
        self.assertIsNone(self.rag._list_rag_documents('Theo tài liệu HG05, liệt kê điều kiện'))

    def test_rag_policy_count_uses_unique_ready_codes(self):
        names = ['CN03-a.docx', 'HG05-a.docx', 'HG04-a.docx', 'HG01-a.docx',
            'CN07-a.docx', 'CN01-a.docx', 'CN03-v2.docx', 'HG07-pending.docx', 'Doi-tuong.md']
        rows = [Field(name=f'doc-{index}', file_name=name,
            category='subject' if name == 'Doi-tuong.md' else 'individual' if name.startswith('CN') else 'household',
            status='pending' if name == 'HG07-pending.docx' else 'ready', error='')
            for index, name in enumerate(names)]
        self.fake.db = types.SimpleNamespace(sql=Mock(return_value=rows))
        with patch.object(self.rag, '_model', side_effect=AssertionError('Gemini must not be called')), \
             patch.object(self.rag, '_compare_policy', side_effect=AssertionError('Comparison must not be called')):
            result = self.rag.ask('Có bao nhiêu chính sách trong RAG?')
        self.assertIn('6 chính sách sẵn sàng', result['answer'])
        self.assertIn('7 tài liệu', result['answer'])
        self.assertNotIn('HG07', result['answer'])
        self.assertNotIn('Doi-tuong', result['answer'])
        self.assertEqual(len(result['sources']), 7)
        self.fake.db.sql.assert_called_once()

    def test_erp_reply_shows_only_model_paragraph(self):
        model = Mock(configured=True)
        cases = (
            ('Có bao nhiêu chính sách?', 'Có 6 bản ghi chính sách trong phạm vi bạn được xem.', 'Con số 6 chỉ tính các chính sách bạn được phép xem.'),
            ('Giải thích chính sách HG05', 'HG05: Loại đối tượng: Hộ gia đình; Đang áp dụng: 1.', 'HG05 dành cho hộ gia đình và hiện được đánh dấu đang áp dụng.'),
            ('Chính sách KHONGCO ở đâu?', 'Không tìm thấy bản ghi phù hợp trong phạm vi bạn được xem.', 'Chưa tìm thấy bản ghi phù hợp trong phạm vi bạn được xem.'),
        )
        with patch.object(self.rag, '_model', return_value=model):
            for question, facts, explanation in cases:
                with self.subTest(question=question):
                    model.chat_database.return_value = explanation
                    result = self.rag._naturalize_data_answer(question, {
                        'answer': facts, 'sources': [], '_erp_verified': True,
                        'erp_query': {'doctype': 'Policy', 'action': 'detail', 'count': 1},
                    })
                    self.assertEqual(result['answer'], explanation)
                    self.assertNotIn('_erp_verified', result)
                    self.assertEqual(result['erp_query']['doctype'], 'Policy')
                    model.chat_database.assert_called_with(question, facts, '', list_size=0)

    def test_named_neighborhood_list_and_followup(self):
        self.seed()
        self.rows['Residential Group'] = [dict(name='TDP-01', group_name='Hòa Mỹ 1'),
            dict(name='TDP-02', group_name='Hòa Mỹ 2')]
        self.rows['Household'].append(dict(name='HH-OTHER', residential_group_ref='TDP-02', is_archived=0))
        self.rows['Citizen'].append(dict(name='CT-OTHER', household='HH-OTHER', is_archived=0))
        model = Mock(configured=True)
        model.chat_database.side_effect = self.helpers.RAGError('unavailable')
        with patch.object(self.rag, '_model', return_value=model):
            for noun, dt in [('công dân', 'Citizen'), ('hộ công dân', 'Household')]:
                result = self.rag.ask(f'liệt kê thông tin các {noun} ở tổ dân phố Hoà Mỹ 1', conversation_id='area')
                self.assertEqual(result['erp_query'], dict(doctype=dt, action='list', count=1))
                self.assertIn('Nguyễn Văn An', result['answer'])
                self.assertNotIn('OTHER', result['answer'])
                again = self.rag.ask('liệt kê thông tin', conversation_id='area')
                self.assertEqual(again['erp_query'], result['erp_query'])
            self.assertIn('đối tượng nào', self.rag.ask('liệt kê thông tin')['answer'])
            short = self.rag.ask('liệt kê các công dân ở phố Hoà Mỹ 2')
            self.assertEqual(short['erp_query'], dict(doctype='Citizen', action='list', count=1))
            self.assertIn('CT-OTHER', short['answer'])
            self.assertNotIn('Nguyễn Văn An', short['answer'])
            self.denied.add('Household')
            denied = self.rag.ask('liệt kê các công dân tại tổ dân phố Hòa Mỹ 1')
            self.assertIn('không có quyền', denied['answer'])
        model.plan_erp_question.assert_not_called()

    def test_short_household_code_returns_readable_details_when_generation_fails(self):
        question = 'cho tôi thông tin hộ gia đình H09'
        self.rows['Household'] = [
            dict(name='H09', head_name='An', member_count=3, average_income=3200000, is_archived=0),
            dict(name='H10', head_name='Bình', is_archived=0)]
        model = Mock(configured=True)
        model.chat_database.side_effect = self.helpers.RAGError('unavailable')
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag.ask(question)
            self.assertEqual(result['answer'], '**Hộ gia đình H09**\n- Chủ hộ: An\n- Số thành viên: 3\n- Thu nhập bình quân: 3.200.000 đồng/người/tháng')
            self.field_denied['Household'] = {'average_income'}
            self.assertNotIn('thu nhập', self.rag.ask(question)['answer'].lower())
        model.plan_erp_question.assert_not_called()

    def test_household_members_answer_lists_every_name_on_its_own_line(self):
        names = ['An', 'Bình', 'Chi']
        self.rows['Citizen'] = [dict(name=f'CD-{i}', full_name=name, household='H09', is_archived=0)
            for i, name in enumerate(names, 1)]
        question = 'Hộ H09 có những thành viên nào?'
        model = Mock(configured=True)
        model.plan_erp_question.return_value = {'route': 'erp', 'plan': {'doctype': 'Citizen',
            'action': 'list', 'fields': ['full_name', 'household'], 'filters': [['household', '=', 'H09']]}}
        model.chat_database.side_effect = ['Hộ H09 gồm An, Bình và Chi.', 'Hộ H09 gồm\n- An\n- Bình\n- Chi']
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag.ask(question)
        self.assertEqual(result['answer'], 'Hộ H09 gồm\n- An\n- Bình\n- Chi')
        self.assertEqual(model.chat_database.call_count, 2)
        self.assertNotIn('_llm_literals', result)

    def test_target_group_list_preserves_display_limit_when_generation_fails(self):
        codes = ['CN01-KT', 'CN03-HT', 'CN07-HT', 'HG04-SN', 'HG05-DD']
        self.rows['Target Group'] = [dict(name=code, group_code=code, group_name=f'Nhóm {code}') for code in codes]
        plan = self.erp.Plan('Target Group', limit=3)
        with patch.object(self.rag, '_model', return_value=Mock(configured=False)):
            reply = self.rag._naturalize_data_answer('Liệt kê nhóm đối tượng', self.erp.execute(plan))
        heading, *items = reply['answer'].splitlines()
        self.assertIn('3 trong số 5', heading)
        self.assertEqual(len(items), 3)
        for line, code in zip(items, codes):
            self.assertTrue(line.startswith('- '))
            self.assertIn(code, line)
        self.assertNotIn('_list_size', reply)

    def test_erp_explanation_failure_is_visible_and_keeps_checked_facts(self):
        model = Mock(configured=True)
        model.chat_database.side_effect = self.helpers.RAGError('Gemini unavailable')
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag._naturalize_data_answer('Có bao nhiêu?', {
                'answer': 'Có 6 bản ghi.', 'sources': [], '_erp_verified': True,
            })
        self.assertEqual(result['answer'], 'Có 6 bản ghi.')

    def test_erp_explanation_rejects_new_numbers(self):
        model = Mock(configured=True)
        model.chat_database.return_value = 'Có 99 hồ sơ đủ điều kiện.'
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag._naturalize_data_answer('Có bao nhiêu?', {
                'answer': 'Có 6 bản ghi.', 'sources': [], '_erp_verified': True,
            })
        self.assertEqual(model.chat_database.call_count, 2)
        self.assertNotIn('99', result['answer'])

    def test_ask_adds_llm_explanation_to_erp_lookup_and_comparison(self):
        model = Mock(configured=True)
        lookup = {'answer': 'Có 6 chính sách trong phạm vi bạn được xem.', 'sources': [], '_erp_verified': True}
        comparison = {'answer': 'Kết quả tham khảo: Chưa đủ căn cứ đối chiếu.', 'sources': [],
            'comparison': {'mode': 'erp', 'status': 'INSUFFICIENT'}}
        with patch.object(self.rag, '_model', return_value=model), \
             patch.object(self.rag, '_explain_policy_document', return_value=None), \
             patch.object(self.rag, '_compare_policy', side_effect=[None, comparison]), \
             patch.object(self.erp, 'answer_question', return_value=lookup) as erp_answer:
            model.chat_database.return_value = 'Con số 6 chỉ gồm các chính sách bạn được phép xem.'
            first = self.rag.ask('Có bao nhiêu chính sách?')
            model.chat_database.return_value = 'Đối chiếu này chỉ mang tính tham khảo; cần thêm căn cứ.'
            second = self.rag.ask('Đối chiếu hộ với chính sách')
        self.assertIn('Con số 6', first['answer'])
        self.assertIn('Đối chiếu này', second['answer'])
        erp_answer.assert_called_once()

    def seed_policy_versions(self):
        self.rows['Policy'] = [dict(name='DEMO-POLICY-DISASTER-2026',policy_code='DEMO-POLICY-DISASTER-2026',policy_name='Thiên tai')]
        self.rows['Policy Version'] = [
            dict(name='PV-001',policy='DEMO-POLICY-DISASTER-2026',version_number='1',status='EXPIRED'),
            dict(name='PV-002',policy='DEMO-POLICY-DISASTER-2026',version_number='2',status='ACTIVE'),
            dict(name='PV-003',policy='OTHER-POLICY',version_number='1',status='ACTIVE'),
        ]

    def test_ask_can_revisit_an_older_query_and_recheck_current_data(self):
        self.seed()
        model = Mock(configured=False)
        with patch.object(self.rag, '_model', return_value=model):
            def ask(q, chat='history-test'):
                return self.rag.ask(q, conversation_id=chat)
            ask('Có bao nhiêu công dân?')
            ask('Có bao nhiêu hộ gia đình?')
            ask('Có bao nhiêu chương trình hỗ trợ?')
            self.rows['Citizen'].append(dict(name='CT-002', is_archived=0))
            recall = 'Xem lại kết quả 3 lượt trước'
            self.assertEqual(ask(recall)['erp_query'], dict(doctype='Citizen', action='count', count=2))
            self.assertNotIn('erp_query', ask(recall, 'other-chat'))
            self.denied.add('Citizen')
            self.assertIn('không có quyền', ask('Xem lại kết quả 1 lượt trước')['answer'])
            for _ in range(8):
                ask('Có bao nhiêu hộ gia đình?')
            key = self.erp._context_key('history-test') + ':turns'
            turns = self.cache.get_value(key, user=True)
            self.assertEqual(len(turns), 5)
            self.assertTrue(all(turn['query']['doctype'] == 'Household' for turn in turns))
            self.assertEqual(ask('Xem lại kết quả 5 lượt trước')['erp_query']['doctype'], 'Household')
            self.assertNotIn('erp_query', ask('Xem lại kết quả 6 lượt trước'))
            self.erp.clear_chat_session()
            self.assertIsNone(self.cache.get_value(key, user=True))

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

    def test_policy_audience_followup_uses_last_policy_not_comparison(self):
        self.rows['Policy'] = [dict(name='CN07', policy_code='CN07',
            policy_name='Hỗ trợ chi phí học tập', policy_type='Citizen', is_active=1)]
        first = self.erp.answer_question('Thông tin chính sách mã CN07 trong ERP', conversation_id='cn07-chat')
        self.assertEqual(first['erp_query']['doctype'], 'Policy')
        context = self.cache.get_value(self.erp._context_key('cn07-chat'))
        self.assertEqual(context['record'], 'CN07')
        question = 'Nó áp dụng cho đối tượng nào?'
        self.assertIsNone(self.comparison.recognize_comparison(question, context))
        self.assertIsNone(self.comparison.recognize_comparison('Chính sách CN07 áp dụng cho đối tượng nào?'))
        model = Mock(configured=True)
        result = self.erp.answer_question(question, model=model, conversation_id='cn07-chat')
        self.assertEqual(result['erp_query']['doctype'], 'Policy')
        self.assertIn('Loại đối tượng: Công dân', result['answer'])
        self.assertNotIn('mã công dân', result['answer'])
        model.plan_erp_question.assert_not_called()
        model.chat_database.return_value = 'CN07 dành cho công dân.'
        with patch.object(self.rag, '_model', return_value=model):
            full_reply = self.rag.ask(question, conversation_id='cn07-chat')
        self.assertEqual('CN07 dành cho công dân.', full_reply['answer'])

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

    def test_grouped_citations_keep_all_referenced_sources(self):
        rows = [Field(document=f'doc-{i}', file_name=f'file-{i}.pdf', page=str(i))
                for i in range(1, 5)]
        sources = self.helpers.cited_sources('Nội dung [1, 3]. Thông tin khác [2; 4].', rows)
        self.assertEqual([source['document'] for source in sources], ['doc-1', 'doc-2', 'doc-3', 'doc-4'])

    def test_short_household_code_in_rag_comparison(self):
        self.seed_comparison()
        self.rows['Household'].append(dict(name='H07', household_code='H07', is_archived=0))
        document = Field(name='doc-05', file_name='HG05-ho-tro.docx')
        chunk = Field(document='doc-05', file_name=document.file_name, page='', content='Điều kiện di dời.')
        self.fake.db = types.SimpleNamespace(sql=Mock(side_effect=[[document], [chunk]]))
        model = Mock(configured=True)
        model.chat.return_value = 'Cần kiểm tra căn cứ di dời theo tài liệu [1].'
        question = 'Hộ H07 có đủ điều kiện theo tài liệu HG05 trong RAG không?'
        with patch.object(self.rag, '_model', return_value=model):
            result = self.rag.ask(question)
        self.assertEqual(result['comparison']['subject'], 'H07')
        self.assertEqual(result['comparison']['status'], 'REFERENCE_ONLY')
        self.assertEqual(result['sources'][0]['document'], 'doc-05')
        self.assertEqual(model.chat.call_args.kwargs['comparison']['Dữ kiện ERP đọc được']['subject'], 'H07')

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
