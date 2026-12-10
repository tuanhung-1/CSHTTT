"""Explicit read contract for the ERP assistant. No system tables or private fields."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Entity:
    label: str
    aliases: tuple[str, ...]
    fields: tuple[str, ...]
    identifier: str = 'name'
    title: str = 'name'
    date: str = 'creation'
    metric: str = ''


def entity(label, aliases, fields, identifier='name', title='name', date='creation', metric=''):
    return Entity(label, tuple(aliases.split('|')), tuple(fields.split()), identifier, title, date, metric)


ENTITIES = {
    'Household': entity('Hộ gia đình', 'ho gia dinh|chu ho|gia dinh|ho',
        'household_code head_name member_count average_income address residential_group residential_group_ref is_archived',
        'household_code', 'head_name', metric='average_income'),
    'Citizen': entity('Công dân', 'cong dan|nguoi dan|nhan khau|thanh vien',
        'citizen_code full_name date_of_birth gender relationship relationship_detail household is_archived',
        'citizen_code', 'full_name'),
    'Residential Group': entity('Tổ dân phố', 'to dan pho|khu pho',
        'group_code group_name is_active', 'group_code', 'group_name'),
    'Household Classification': entity('Phân loại hộ', 'phan loai ho|lich su phan loai|dien ho',
        'household classification period valid_from valid_to basis notes is_legacy is_void verification_case', date='valid_from'),
    'Target Group': entity('Nhóm đối tượng', 'nhom doi tuong|danh muc nhom',
        'group_code group_name beneficiary_type description is_active', 'group_code', 'group_name'),
    'Target Group Assignment': entity('Gán nhóm đối tượng', 'gan nhom|thuoc nhom|duoc gan nhom',
        'target_group citizen household verification_case valid_from valid_to status', date='valid_from'),
    'Support Program': entity('Chương trình hỗ trợ', 'chuong trinh ho tro|chuong trinh|dot ho tro',
        'code program_name description start_date end_date support_amount beneficiary_type target_group target_group_ref policy_version cutoff_date support_type budget_estimate screening_status active is_archived',
        'code', 'program_name', 'start_date', 'support_amount'),
    'Support Application': entity('Hồ sơ hỗ trợ', 'ho so ho tro|ho so de nghi|don ho tro|don de nghi|don xin|ho so',
        'application_code beneficiary_type household citizen program application_date requested_amount approved_amount reason review_note workflow_state verification_note payment_note submitted_by decided_by paid_by decided_at paid_at',
        'application_code', date='application_date', metric='approved_amount'),
    'Eligibility Run': entity('Lần rà soát', 'lan ra soat|dot ra soat|dot sang loc',
        'support_program policy_version cutoff_date status total_count eligible_count not_eligible_count need_verification_count started_by started_at completed_at', date='cutoff_date', metric='eligible_count'),
    'Eligibility Result': entity('Kết quả rà soát', 'ket qua ra soat|ket qua sang loc|du dieu kien|can xac minh',
        'eligibility_run beneficiary_type household citizen result_status reason_summary evaluated_at', date='evaluated_at'),
    'Verification Case': entity('Hồ sơ xác minh', 'ho so xac minh|yeu cau xac minh|viec xac minh|xac minh',
        'case_code status eligibility_result beneficiary_type household citizen question_type target_group fact_date proposed_from proposed_to request_note assigned_reviewer review_started_at requested_by requested_at conclusion verified_value verified_from verified_to finding basis completed_by completed_at',
        'case_code', date='requested_at'),
    'Verification History': entity('Lịch sử xác minh', 'lich su xac minh|lich su xu ly|nhat ky xac minh|nhat ky xu ly',
        'event_type event_label verification_case event_at event_by status_after beneficiary_type household citizen subject_label question_type target_group fact_date conclusion verified_value verified_from verified_to finding basis', date='event_at'),
    'Approval Batch': entity('Đợt phê duyệt', 'dot phe duyet|dot duyet|danh sach phe duyet',
        'support_program eligibility_run status total_beneficiaries total_amount submitted_by submitted_at decided_by decided_at decision_note', date='decided_at', metric='total_amount'),
    'Disbursement': entity('Chi trả', 'chi tra|giai ngan|nhan tien|da nhan|chua nhan|duoc thanh toan|thanh toan',
        'approval_batch eligibility_result beneficiary_type household citizen support_type amount item_description quantity status paid_on confirmed_by payment_note', date='paid_on', metric='amount'),
    'Policy': entity('Chính sách', 'chinh sach',
        'policy_code policy_name description policy_type is_active', 'policy_code', 'policy_name'),
    'Policy Version': entity('Phiên bản chính sách', 'phien ban chinh sach|phien ban|hieu luc chinh sach',
        'policy version_number effective_from effective_to legal_reference status approved_by approved_on', date='effective_from'),
    'Policy Rule': entity('Quy tắc chính sách', 'quy tac chinh sach|quy tac|dieu kien cau hinh',
        'beneficiary_type policy_version rule_name rule_code age_operator age_from age_to household_classification missing_behavior priority is_required message',
        'rule_code', 'rule_name'),
}

PREFIXES = {
    'HH': 'Household', 'CT': 'Citizen', 'HC': 'Household Classification',
    'TGA': 'Target Group Assignment', 'ER': 'Eligibility Run', 'RES': 'Eligibility Result',
    'VC': 'Verification Case', 'LSXM': 'Verification History', 'AB': 'Approval Batch',
    'DIS': 'Disbursement', 'PV': 'Policy Version', 'PR': 'Policy Rule',
}

CHILDREN = {
    'Eligibility Result': ('rule_details', 'Eligibility Rule Detail',
        ('rule_code', 'rule_name', 'actual_value', 'expected_value', 'evaluation', 'reason')),
    'Approval Batch': ('items', 'Approval Batch Item',
        ('beneficiary_type', 'household', 'citizen', 'eligibility_result', 'proposed_amount',
         'item_description', 'quantity', 'selection_status', 'change_reason')),
    'Policy Rule': ('target_groups', 'Policy Rule Target Group', ('target_group',)),
}

# Each phrase maps to a real value in the corresponding DocType, not a shared status guess.
STATUSES = {
    'Support Application': ('workflow_state', {
        'chua duyet': 'Submitted', 'cho duyet': 'Pending Approval', 'cho phe duyet': 'Pending Approval',
        'dang xem xet': 'Reviewing', 'dang tham dinh': 'Reviewing', 'da nop': 'Submitted',
        'ban nhap': 'Draft', 'da duyet': 'Approved', 'da phe duyet': 'Approved',
        'bi tu choi': 'Rejected', 'tu choi': 'Rejected', 'tra lai': 'Returned', 'da chi tra': 'Paid',
    }),
    'Eligibility Result': ('result_status', {
        'khong du dieu kien': 'NOT_ELIGIBLE', 'chua du dieu kien': 'NOT_ELIGIBLE',
        'du dieu kien': 'ELIGIBLE', 'can xac minh': 'NEED_VERIFICATION',
    }),
    'Verification Case': ('status', {
        'cho xac minh': 'AWAITING_REVIEW', 'chua xac minh': 'AWAITING_REVIEW',
        'dang xac minh': 'IN_REVIEW', 'da xac minh': 'COMPLETED', 'hoan tat': 'COMPLETED',
    }),
    'Eligibility Run': ('status', {'dang chay': 'RUNNING', 'dang ra soat': 'RUNNING',
        'hoan tat': 'COMPLETED', 'hoan thanh': 'COMPLETED', 'that bai': 'FAILED', 'cho chay': 'QUEUED'}),
    'Approval Batch': ('status', {'ban nhap': 'DRAFT', 'da trinh': 'SUBMITTED',
        'cho duyet': 'SUBMITTED', 'da duyet': 'APPROVED', 'da phe duyet': 'APPROVED',
        'tu choi': 'REJECTED', 'tra lai': 'RETURNED'}),
    'Disbursement': ('status', {'chua nhan': 'PENDING', 'chua chi tra': 'PENDING',
        'cho chi tra': 'PENDING', 'da nhan': 'PAID', 'da chi tra': 'PAID',
        'nhan tien chua': 'PAID', 'chi tra chua': 'PAID', 'that bai': 'FAILED', 'da huy': 'CANCELLED'}),
    'Policy Version': ('status', {'ban nhap': 'DRAFT', 'het hieu luc': 'EXPIRED',
        'con hieu luc': 'ACTIVE', 'dang ap dung': 'ACTIVE'}),
    'Target Group Assignment': ('status', {'da huy': 'VOID', 'con hieu luc': 'ACTIVE'}),
}

CLASSIFICATIONS = {'ho can ngheo': 'Near-poor Household', 'ho khong ngheo': 'Normal',
    'ho binh thuong': 'Normal', 'ho ngheo': 'Poor Household'}

ACTIONS = {'detail', 'list', 'count', 'sum', 'avg', 'min', 'max', 'group', 'explain', 'children'}
NUMERIC_TYPES = {'Int', 'Float', 'Currency', 'Percent'}
SCALAR_TYPES = {'Data', 'Select', 'Link', 'Int', 'Float', 'Currency', 'Percent', 'Date',
    'Datetime', 'Check', 'Small Text', 'Text'}
OPERATORS = {'=', '!=', '>', '>=', '<', '<=', 'in', 'between', 'like'}
MAX_ROWS = 10000
MAX_DISPLAY = 50

# Multi-step joins must have a business meaning. Sharing a household alone does
# not prove that a payment belongs to a particular application or program.
RELATION_CHAINS = (
    ('Support Program', 'Eligibility Run', 'Eligibility Result'),
    ('Support Program', 'Eligibility Run', 'Eligibility Result', 'Verification Case'),
    ('Support Program', 'Approval Batch', 'Disbursement'),
    ('Support Program', 'Policy Version', 'Policy Rule'),
    ('Policy', 'Policy Version', 'Policy Rule'),
    ('Policy', 'Policy Version', 'Support Program'),
    ('Eligibility Run', 'Eligibility Result', 'Verification Case'),
    ('Eligibility Run', 'Eligibility Result', 'Disbursement'),
    ('Target Group', 'Target Group Assignment', 'Citizen'),
    ('Target Group', 'Target Group Assignment', 'Household'),
    ('Residential Group', 'Household', 'Citizen'),
)
