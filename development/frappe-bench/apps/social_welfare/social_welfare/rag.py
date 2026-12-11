"""Shared policy-document RAG for authenticated users."""

import json
import os
import re
import sqlite3
import uuid
from pathlib import Path

import frappe

from social_welfare import has_chat_permission
from social_welfare.chat_intents import fallback_small_talk, small_talk_intent
from social_welfare.rag_helpers import (
	MAX_CHAT_TURNS, GeminiClient, RAGError, extract_pages, render_docx_preview, split_text,
	cited_sources as _cited_sources, source_context as _source_context,
)


def _model():
	key = frappe.conf.get("gemini_api_key") or os.environ.get("GEMINI_API_KEY", "")
	return GeminiClient(
		key,
		frappe.conf.get("rag_chat_model") or "gemini-3.5-flash-lite",
		frappe.conf.get("rag_embed_model") or "gemini-embedding-001",
	)


def _require_user():
	if not has_chat_permission():
		frappe.throw("Bạn không có quyền sử dụng trợ lý tài liệu.", frappe.PermissionError)


def _can_manage_documents():
	return has_chat_permission() and (
		frappe.session.user == "Administrator" or "Social Welfare Manager" in frappe.get_roles()
	)


def _require_manager():
	_require_user()
	if not _can_manage_documents():
		frappe.throw("Chỉ quản trị viên hoặc quản lý an sinh được quản lý tài liệu chung.", frappe.PermissionError)


def _format_policy_structure(answer):
	"""Emphasize section headings while keeping individual fields on separate lines."""
	lines = []
	for line in answer.splitlines():
		line = line.strip()
		if not line:
			continue
		content = re.sub(r"^[-*•]\s+", "", line).strip()
		if re.match(r"^(?:Chính sách|Phiên bản|Quy tắc|Phân loại hộ|Hộ gia đình)\s+(?:CN|HG|PV-|PR-|HC-|H\d|HH-)[\w-]*", content, re.IGNORECASE):
			if lines:
				lines.append("")
			lines.append(f"**{content.rstrip(':')}**")
		else:
			lines.append(f"- {content}")
	return "\n".join(lines)


def _naturalize_data_answer(question, result):
	"""Return one conversational answer based on the checked ERP facts."""
	result.pop("_erp_verified", None)
	required = list(result.pop("_llm_literals", ()))
	count = result.pop("_llm_count", None)
	list_size = result.pop("_list_size", 0)
	grouped_structure = result.pop("_grouped_structure", False)
	query = result.get("erp_query", {})
	if query.get("action") == "count":
		count = query["count"]
	if count:
		required.append(str(count))
	model = _model()
	facts = result["answer"]
	is_comparison = result.get("comparison", {}).get("mode") == "erp"
	# Simple permission, clarification and count messages already work as plain prose.
	fallback = facts if "\n" not in facts and ":" not in facts else "Mình chưa thể trả lời chính xác câu hỏi này lúc này. Bạn thử lại nhé."
	fallback = result.pop("_erp_fallback", fallback)
	if grouped_structure:
		fallback = _format_policy_structure(fallback)
	if not model.configured:
		return {**result, "answer": fallback}
	correction = ""
	for _ in range(2):
		try:
			answer = model.chat_database(question, facts, correction, list_size=list_size)
		except RAGError:
			return {**result, "answer": fallback}
		plain_answer = answer.strip().replace("\\`", "`").replace("\\|", "|")
		numbers = r"\d+(?:[.,]\d+)*"
		source = facts.casefold()
		generated = plain_answer.casefold()
		lines = [" ".join(line.split()) for line in plain_answer.splitlines() if line.strip()]
		if list_size:
			items = lines[-list_size:]
			layout_ok = len(lines) in (list_size, list_size + 1) and all(re.fullmatch(r"[-*•] .+", line) for line in items)
			if len(lines) > list_size:
				layout_ok = layout_ok and not re.match(r"[-*•#]|\d+[.)]\s", lines[0])
			formatted = "\n".join([*lines[:-list_size], *("- " + line[2:] for line in items)])
		else:
			layout_ok = not re.search(r"(?m)^\s*(?:[-*•#]|\d+[.)]\s)", generated)
			formatted = " ".join(lines)
		valid = (
			bool(plain_answer.strip())
			and layout_ok
			and not re.search(r"tìm thấy \d+ bản ghi|giải thích\s*:", generated)
			and all(re.search(rf"(?<!\w){re.escape(str(value).casefold())}(?!\w)", generated) for value in required)
			and set(re.findall(numbers, plain_answer)).issubset(set(re.findall(numbers, facts)))
			and ("không có quyền" not in source or any(word in generated for word in ("không có quyền", "không được phép", "chưa được phép", "không thể xem")))
			and (not (source.startswith("không tìm thấy") or source.startswith("không có ")) or any(word in generated for word in ("không", "chưa")))
			and (not is_comparison or any(word in generated for word in ("tham khảo", "không thay thế", "chưa đủ căn cứ")))
		)
		if valid:
			if grouped_structure:
				expected = sum(bool(re.match(r"^- (?:Chính sách|Phiên bản|Quy tắc|Phân loại hộ|Hộ gia đình)\s+", line, re.IGNORECASE)) for line in facts.splitlines())
				actual = sum(bool(re.match(r"^[-*•] (?:Chính sách|Phiên bản|Quy tắc|Phân loại hộ|Hộ gia đình)\s+", line, re.IGNORECASE)) for line in formatted.splitlines())
				return {**result, "answer": _format_policy_structure(formatted) if actual == expected else fallback}
			return {**result, "answer": formatted}
		correction = (f"Viết đúng {list_size} mục, mỗi mục một dòng bắt đầu bằng '- '."
		              if list_size else "Viết một đoạn trả lời thẳng câu hỏi, giữ đúng dữ kiện và giới hạn đã nêu.")
		if required:
			correction += " Giữ đủ các giá trị: " + ", ".join(map(str, required))
	return {**result, "answer": fallback}


RAG_CATEGORIES = {"subject", "individual", "household"}


def _category_for_filename(filename):
	match = re.match(r"^(CN|HG)\d+", filename or "", re.IGNORECASE)
	return {"CN": "individual", "HG": "household"}.get(match.group(1).upper(), "subject") if match else "subject"


def create_tables():
	"""Run during site migration; vectors stay in the site's MariaDB database."""
	frappe.db.sql_ddl("""CREATE TABLE IF NOT EXISTS `sw_rag_document` (
		`name` varchar(36) PRIMARY KEY, `file_name` varchar(255) NOT NULL,
		`file_url` varchar(500) NOT NULL, `model` varchar(100) NOT NULL,
		`category` varchar(20) NOT NULL DEFAULT 'subject',
		`status` varchar(20) NOT NULL, `error` varchar(500) NOT NULL DEFAULT '',
		`file_data` longblob NULL,
		`created_at` datetime NOT NULL
	) ENGINE=InnoDB""")
	if not frappe.db.sql("SHOW COLUMNS FROM `sw_rag_document` LIKE 'file_data'"):
		frappe.db.sql_ddl("ALTER TABLE `sw_rag_document` ADD COLUMN `file_data` longblob NULL")
	if not frappe.db.sql("SHOW COLUMNS FROM `sw_rag_document` LIKE 'category'"):
		frappe.db.sql_ddl("ALTER TABLE `sw_rag_document` ADD COLUMN `category` varchar(20) NOT NULL DEFAULT 'subject'")
		frappe.db.sql("""UPDATE sw_rag_document SET category=CASE
			WHEN UPPER(file_name) REGEXP '^CN[0-9]+' THEN 'individual'
			WHEN UPPER(file_name) REGEXP '^HG[0-9]+' THEN 'household'
			ELSE 'subject' END""")
	frappe.db.sql_ddl("""CREATE TABLE IF NOT EXISTS `sw_rag_chunk` (
		`name` varchar(60) PRIMARY KEY, `document` varchar(36) NOT NULL,
		`page` varchar(20) NOT NULL DEFAULT '', `content` text NOT NULL,
		`embedding` VECTOR(768) NOT NULL,
		KEY `document_idx` (`document`),
		VECTOR INDEX (`embedding`) DISTANCE=cosine
	) ENGINE=InnoDB""")


def import_legacy_sqlite(path):
	"""One-time CLI migration of the old standalone RAG index; safe to rerun."""
	legacy = sqlite3.connect(path)
	legacy.row_factory = sqlite3.Row
	imported = 0
	for document in legacy.execute("SELECT * FROM documents WHERE status='ready'"):
		if frappe.db.sql("SELECT 1 FROM sw_rag_document WHERE name=%s", document["id"]):
			continue
		chunks = legacy.execute("SELECT * FROM chunks WHERE document_id=? ORDER BY ordinal", (document["id"],)).fetchall()
		if any(len(json.loads(chunk["vector"])) != 768 for chunk in chunks):
			raise ValueError("Legacy embedding dimensions differ from 768")
		frappe.db.sql(
			"INSERT INTO sw_rag_document (name,file_name,file_url,model,category,status,created_at) VALUES (%s,%s,%s,%s,%s,'ready',NOW())",
			(document["id"], document["filename"], "legacy:RAG", document["embedding_model"], _category_for_filename(document["filename"])),
		)
		for chunk in chunks:
			frappe.db.sql(
				"INSERT INTO sw_rag_chunk (name,document,page,content,embedding) VALUES (%s,%s,%s,%s,VEC_FromText(%s))",
				(chunk["id"], document["id"], chunk["page"], chunk["content"], chunk["vector"]),
			)
		imported += 1
	frappe.db.commit()
	legacy.close()
	return imported


@frappe.whitelist()
def status():
	_require_user()
	rows = frappe.db.sql(
		"SELECT name, file_name, status, error FROM sw_rag_document ORDER BY created_at DESC",
		as_dict=True,
	)
	return {"configured": bool(_model().configured), "documents": rows, "can_index": _can_manage_documents()}


@frappe.whitelist()
def document_status(document):
	"""Return indexing progress for one document."""
	_require_user()
	rows = frappe.db.sql(
		"SELECT name, file_name, status, error FROM sw_rag_document WHERE name=%s",
		document,
		as_dict=True,
	)
	if not rows:
		frappe.throw("Không tìm thấy tài liệu đã nạp.")
	return rows[0]


@frappe.whitelist()
def manage_documents():
	"""List shared RAG documents for any signed-in user."""
	_require_user()
	rows = frappe.db.sql(
		"""SELECT name, file_name, category, status, error, created_at
		FROM sw_rag_document ORDER BY created_at DESC, name DESC""",
		as_dict=True,
	)
	if not _can_manage_documents():
		for row in rows:
			row.error = ""
	return rows


@frappe.whitelist(methods=["POST"])
def delete_document(document):
	"""Remove a document and its vectors from the shared RAG index."""
	_require_manager()
	rows = frappe.db.sql("SELECT status FROM sw_rag_document WHERE name=%s FOR UPDATE", document, as_dict=True)
	if not rows:
		frappe.throw("Không tìm thấy tài liệu RAG.")
	if rows[0].status == "pending":
		frappe.throw("Tài liệu đang được xử lý. Hãy chờ xử lý xong rồi xóa.")
	frappe.db.sql("DELETE FROM sw_rag_chunk WHERE document=%s", document)
	frappe.db.sql("DELETE FROM sw_rag_document WHERE name=%s", document)
	return {"deleted": True}


@frappe.whitelist(methods=["POST"])
def index_file(file_url, category=None):
	_require_manager()
	model = _model()
	if not model.configured:
		frappe.throw("Chưa cấu hình gemini_api_key trong site_config.json.")
	file_name = frappe.db.get_value("File", {"file_url": file_url}, "name")
	if not file_name:
		frappe.throw("Không tìm thấy tệp đã tải lên.")
	file_doc = frappe.get_doc("File", file_name)
	category = category or _category_for_filename(file_doc.file_name)
	if category not in RAG_CATEGORIES:
		frappe.throw("Mục tài liệu RAG không hợp lệ.")
	if not file_doc.is_private:
		frappe.throw("Chỉ nạp tệp riêng tư để tài liệu không công khai ngoài chat.", frappe.PermissionError)
	if frappe.session.user != "Administrator" and (file_doc.owner != frappe.session.user or file_doc.attached_to_doctype):
		frappe.throw("Bạn chỉ được nạp tệp riêng tư do mình tải lên để quản lý RAG.", frappe.PermissionError)
	path = Path(file_doc.get_full_path())
	if path.suffix.lower() not in {".pdf", ".docx", ".txt", ".md"} or path.stat().st_size > 12 * 1024 * 1024:
		frappe.throw("Chỉ hỗ trợ PDF, DOCX, TXT, Markdown tối đa 12 MB.")
	doc_id = str(uuid.uuid4())
	frappe.db.sql(
		"INSERT INTO sw_rag_document (name, file_name, file_url, model, category, status, file_data, created_at) VALUES (%s,%s,%s,%s,%s,'pending',UNHEX(''),NOW())",
		(doc_id, file_doc.file_name, file_url, model.embedding_model, category),
	)
	# SQL parameters containing arbitrary binary can be decoded as UTF-8 by the driver.
	# Send bounded ASCII hex blocks and let MariaDB append their original bytes.
	with path.open("rb") as source:
		while block := source.read(512 * 1024):
			frappe.db.sql(
				"UPDATE sw_rag_document SET file_data=CONCAT(file_data, UNHEX(%s)) WHERE name=%s",
				(block.hex(), doc_id),
			)
	frappe.enqueue("social_welfare.rag._index_file", queue="long", enqueue_after_commit=True, document=doc_id)
	return {"name": doc_id, "status": "pending"}


def _index_file(document):
	row = frappe.db.sql("SELECT file_url FROM sw_rag_document WHERE name=%s", document, as_dict=True)
	if not row:
		return
	try:
		file_name = frappe.db.get_value("File", {"file_url": row[0].file_url}, "name")
		if not file_name:
			raise RAGError("Tệp nguồn đã bị xóa.")
		file_doc = frappe.get_doc("File", file_name)
		pieces = [(page, chunk) for page, content in extract_pages(Path(file_doc.get_full_path()), file_doc.file_name) for chunk in split_text(content)]
		if not pieces or len(pieces) > 500:
			raise RAGError("Tài liệu trống hoặc vượt quá 500 đoạn.")
		model = _model()
		for start in range(0, len(pieces), 8):
			vectors = model.embed([chunk for _, chunk in pieces[start:start + 8]])
			for offset, (page, content) in enumerate(pieces[start:start + 8]):
				frappe.db.sql(
					"INSERT INTO sw_rag_chunk (name, document, page, content, embedding) VALUES (%s,%s,%s,%s,VEC_FromText(%s))",
					(f"{document}:{start + offset}", document, page, content, json.dumps(vectors[offset])),
				)
		frappe.db.sql("UPDATE sw_rag_document SET status='ready', error='' WHERE name=%s", document)
		frappe.db.commit()
	except Exception as exc:
		frappe.db.rollback()
		frappe.db.sql("UPDATE sw_rag_document SET status='failed', error=%s WHERE name=%s", (str(exc)[:500], document))
		frappe.db.commit()
		frappe.log_error(title="Social Welfare RAG indexing", message=frappe.get_traceback())


def _source_path(document):
	_require_user()
	row = frappe.db.sql(
		"SELECT name, file_name, file_url, status FROM sw_rag_document WHERE name=%s",
		document,
		as_dict=True,
	)
	if not row:
		frappe.throw("Không tìm thấy tài liệu nguồn.")
	row = row[0]
	if row.status != "ready":
		_require_manager()
	if row.file_url == "legacy:RAG":
		if not re.fullmatch(r"[0-9a-f]{32}", row.name):
			frappe.throw("Mã tài liệu nguồn không hợp lệ.")
		path = Path("/workspace/RAG/data/uploads") / row.name
	else:
		file_name = frappe.db.get_value("File", {"file_url": row.file_url}, "name")
		if not file_name:
			frappe.throw("Tệp nguồn không còn tồn tại.")
		path = Path(frappe.get_doc("File", file_name).get_full_path())
	if not path.is_file():
		frappe.throw("Tệp nguồn không còn tồn tại.")
	return row, path


@frappe.whitelist()
def source_preview(document):
	"""Return safe plain text for the in-page document reader."""
	row, path = _source_path(document)
	if Path(row.file_name).suffix.lower() == ".pdf":
		return {"filename": row.file_name, "pdf": True}
	pages = extract_pages(path, row.file_name)
	content = "\n\n".join(text for _, text in pages)
	return {"filename": row.file_name, "pdf": False, "content": content[:300000], "truncated": len(content) > 300000}


@frappe.whitelist(methods=["GET"])
def source_word_preview(document):
	"""Send a formatted preview using the same access checks as its source."""
	row, path = _source_path(document)
	if Path(row.file_name).suffix.lower() != ".docx":
		frappe.throw("Bản xem theo bố cục Word chỉ hỗ trợ tệp DOCX.")

	try:
		pdf = render_docx_preview(path)
	except RAGError:
		frappe.local.response.http_status_code = 422
		return {"available": False}

	frappe.local.response.update(
		type="download",
		filename="word-preview.pdf",
		filecontent=pdf,
		content_type="application/pdf",
		display_content_as="inline",
	)


@frappe.whitelist()
def source_file(document):
	"""Serve an indexed source to any authenticated user."""
	row, path = _source_path(document)
	frappe.local.response.filename = row.file_name
	frappe.local.response.filecontent = path.read_bytes()
	frappe.local.response.display_content_as = "inline" if Path(row.file_name).suffix.lower() in {".pdf", ".txt", ".md"} else "attachment"
	frappe.local.response.type = "download"


def _attachment_context(attachment):
	"""Read a private upload owned by the current user for one question."""
	file_doc = frappe.get_doc("File", attachment)
	if not file_doc.is_private or file_doc.owner != frappe.session.user or file_doc.attached_to_doctype:
		frappe.throw("Bạn không có quyền dùng tệp đính kèm này.", frappe.PermissionError)
	path = Path(file_doc.get_full_path())
	if path.suffix.lower() not in {".pdf", ".docx", ".txt", ".md"} or not path.is_file() or path.stat().st_size > 12 * 1024 * 1024:
		frappe.throw("Chỉ hỗ trợ PDF, DOCX, TXT, Markdown tối đa 12 MB.")
	text = "\n\n".join(f"Trang {page}:\n{content}" if page else content for page, content in extract_pages(path, file_doc.file_name)).strip()
	if not text:
		frappe.throw("Tệp đính kèm không có nội dung chữ để đọc.")
	return file_doc.file_name, text[:60000], len(text) > 60000


def _compare_policy(question, conversation_id=None):
	from social_welfare.policy_comparison import answer_comparison

	return answer_comparison(question, model=_model(), conversation_id=conversation_id)


def _compare_program_configuration(question):
	"""Compare a permission-checked support program with one indexed policy document."""
	from social_welfare.erp_questions import QueryError, _resolve, _rows, fields_for, plain

	text = plain(question)
	if not (re.search(r"\b(?:chuong trinh|support program)\b", text)
	        and re.search(r"\b(?:rag|tai lieu|van ban)\b", text)
	        and re.search(r"\b(?:kiem tra|so sanh|doi chieu|phu hop|dung khong|khop)\b", text)
	        and not (re.search(r"\b(?:cong dan|ho gia dinh)\b", text)
	                 and not re.search(r"\b(?:truong|cau hinh)\b", text))):
		return None
	doc_codes = set(re.findall(r"(?<![\w-])(?:CN|HG)\d{1,4}(?![\w-])", question.upper()))
	program_codes = set(re.findall(r"(?<![\w-])CT-[A-Z0-9]+(?:-[A-Z0-9]+)*(?![\w-])", question.upper()))
	if len(doc_codes) != 1:
		return {"answer": "Bạn cho mình một mã tài liệu cần đối chiếu, ví dụ CN01 nhé.", "sources": []}
	if len(program_codes) != 1:
		return {"answer": "Bạn cho mình mã chương trình trong ERP cần kiểm tra, ví dụ CT-CN01 nhé.", "sources": []}
	doc_code = next(iter(doc_codes))
	try:
		program = _resolve('Support Program', next(iter(program_codes)))
		permitted = fields_for('Support Program')
		wanted = ('program_name', 'description', 'beneficiary_type', 'target_group_ref',
		          'support_type', 'support_amount')
		rows = _rows('Support Program', filters=[['name', '=', program]],
		             fields=['name'] + [field for field in wanted if field in permitted])
		if len(rows) != 1:
			raise QueryError('Không tìm thấy chương trình trong phạm vi bạn được xem.')
		facts = dict(rows[0])
		facts['unreadable_fields'] = [field for field in wanted if field not in permitted]
		links = [{'doctype': 'Support Program', 'name': program}]
		if facts.get('target_group_ref') and frappe.has_permission('Target Group', 'read'):
			group_fields = fields_for('Target Group')
			groups = _rows('Target Group', filters=[['name', '=', facts['target_group_ref']]],
			               fields=['name'] + [f for f in ('group_name', 'beneficiary_type', 'description') if f in group_fields])
			if groups:
				facts['target_group_details'] = dict(groups[0])
	except QueryError as exc:
		return {"answer": str(exc), "sources": []}
	quoted = re.search(r'[“"]([^”"]+\.(?:pdf|docx|txt|md))[”"]', question, re.IGNORECASE)
	params = [rf"^{re.escape(doc_code)}([^[:alnum:]]|$)"]
	filename_filter = " AND file_name=%s" if quoted else ""
	if quoted:
		params.append(quoted[1])
	documents = frappe.db.sql(
		"SELECT name, file_name FROM sw_rag_document WHERE status='ready' AND UPPER(file_name) REGEXP %s"
		+ filename_filter + " ORDER BY file_name, name LIMIT 11", tuple(params), as_dict=True)
	if not documents:
		return {"answer": f"Chưa tìm thấy tài liệu {doc_code} sẵn sàng trong RAG để so sánh.", "sources": []}
	if len(documents) > 1:
		names = ', '.join(doc.file_name for doc in documents[:10])
		return {"answer": f"Có nhiều tài liệu {doc_code}. Bạn chọn tên tệp trong dấu ngoặc kép: {names}.", "sources": []}
	chunks = frappe.db.sql(
		"""SELECT d.name AS document, d.file_name, c.page, c.content
		FROM sw_rag_document d JOIN sw_rag_chunk c ON c.document=d.name
		WHERE d.name=%s ORDER BY CAST(SUBSTRING_INDEX(c.name, ':', -1) AS UNSIGNED), c.name LIMIT 41""",
		documents[0].name, as_dict=True)
	if not chunks:
		return {"answer": "Tài liệu đã chọn chưa có nội dung để đối chiếu.", "sources": []}
	if len(chunks) > 40 or sum(len(row.content) for row in chunks) > 48000:
		return {"answer": "Tài liệu quá dài để đối chiếu đầy đủ trong một lượt.", "sources": []}
	model = _model()
	if not model.configured:
		return {"answer": "Chưa cấu hình mô hình để so sánh chương trình với tài liệu.", "sources": []}
	try:
		answer = model.chat_program_configuration(question, facts, _source_context(chunks))
	except RAGError:
		return {"answer": "Chưa tạo được kết quả đối chiếu chương trình. Bạn thử lại nhé.", "sources": []}
	sources = _cited_sources(answer, chunks)
	if not sources:
		return {"answer": "Chưa tạo được kết quả đối chiếu có căn cứ từ tài liệu. Bạn thử lại nhé.", "sources": []}
	return {"answer": answer, "sources": sources, "erp_sources": links}


def _compare_policy_configuration(question):
	"""Compare one permission-checked ERP policy version with one indexed document."""
	from social_welfare.erp_questions import QueryError, _policy_rule_details, _policy_structure, _resolve, _rows, plain

	text = plain(question)
	rules_only = bool(re.search(r"\b(?:doctype\s+)?quy tac\b", text)
	                  and not re.search(r"\b(?:phien ban|chinh sach va|va chinh sach)\b", text))
	if not (re.search(r"\b(?:erp|he thong|doctype)\b", text)
	        and re.search(r"\b(?:rag|tai lieu|van ban)\b", text)
	        and re.search(r"\b(?:kiem tra|phu hop|so sanh|doi chieu|khop|khac nhau|giong nhau)\b", text)
	        and re.search(r"\b(?:chinh sach|quy tac|phien ban|doctype)\b", text)):
		return None
	codes = set(re.findall(r"(?<![\w-])(?:CN|HG)\d{1,4}(?![\w-])", question.upper()))
	if len(codes) == 1:
		erp_code = document_code = next(iter(codes))
	elif len(codes) == 2:
		code_pattern = r"((?:cn|hg)\d{1,4})(?![\w-])"
		document_matches = set(re.findall(r"\b(?:tai lieu|van ban)\s+" + code_pattern, text))
		document_matches.update(re.findall(r"\b" + code_pattern + r"\s+(?:trong|tu|cua)\s+(?:rag|kho tai lieu)\b", text))
		erp_matches = set(re.findall(r"\b(?:quy tac|chinh sach|doctype quy tac)\s+" + code_pattern, text))
		erp_matches.update(re.findall(r"\b" + code_pattern + r"\s+(?:trong|tu|cua)\s+(?:erp|he thong)\b", text))
		if len(document_matches) != 1 or len(erp_matches) != 1 or document_matches == erp_matches:
			return {"answer": "Bạn cho biết mã chính sách hoặc quy tắc trong ERP và mã tài liệu trong RAG cần đối chiếu nhé.", "sources": []}
		document_code, erp_code = next(iter(document_matches)).upper(), next(iter(erp_matches)).upper()
	else:
		return {"answer": "Bạn cho biết mã chính sách hoặc quy tắc trong ERP và mã tài liệu trong RAG cần đối chiếu nhé.", "sources": []}
	try:
		policy = _resolve("Policy", erp_code)
		versions = _rows("Policy Version", filters=[["policy", "=", policy]],
		                 fields=["name", "version_number", "status"])
		version_codes = set(re.findall(r"\bPV-[A-Z0-9-]+\b", question.upper()))
		number = re.search(r"\bphien ban\s+(\d+)\b", text)
		if len(version_codes) > 1:
			raise QueryError("Bạn chọn một phiên bản chính sách cần so sánh nhé.")
		selected = [v for v in versions if (not version_codes or v["name"] in version_codes)
		            and (not number or str(v.get("version_number")) == number[1])]
		if len(selected) != 1:
			if not selected:
				raise QueryError(f"Không tìm thấy phiên bản phù hợp của chính sách {erp_code} trong phạm vi bạn được xem.")
			choices = ", ".join(f"{v['name']} (phiên bản {v.get('version_number')})" for v in selected[:10])
			raise QueryError(f"Chính sách {erp_code} có nhiều phiên bản. Bạn chọn một phiên bản: {choices}.")
		version = selected[0]["name"]
		if rules_only:
			erp = _policy_rule_details(f"Quy tắc {version}", {})
			lines = erp["answer"].splitlines()
			if not any(line.startswith("- Quy tắc ") for line in lines):
				return {"answer": erp["answer"], "sources": []}
			allowed = ("- Quy tắc ", "- Tên điều kiện:", "- Áp dụng cho:",
			           "- Nhóm đối tượng:", "- Độ tuổi:", "- Phân loại hộ:")
			lines = [line for line in lines if line.startswith(allowed)
			         and not re.search(r"không áp dụng|không có quyền xem", line, re.IGNORECASE)]
			erp["answer"] = "\n".join(lines)
		else:
			erp = _policy_structure(f"Chính sách {erp_code} phiên bản và quy tắc trong ERP", version_name=version)
	except QueryError as exc:
		return {"answer": str(exc), "sources": []}

	model = _model()
	quoted = re.search(r'[“"]([^”"]+\.(?:pdf|docx|txt|md))[”"]', question, re.IGNORECASE)
	params = [rf"^{re.escape(document_code)}([^[:alnum:]]|$)"]
	filename_filter = " AND file_name=%s" if quoted else ""
	if quoted:
		params.append(quoted[1])
	documents = frappe.db.sql(
		"SELECT name, file_name FROM sw_rag_document WHERE status='ready' AND UPPER(file_name) REGEXP %s"
		+ filename_filter + " ORDER BY file_name, name LIMIT 11", tuple(params), as_dict=True)
	if not documents:
		return {"answer": f"Chưa tìm thấy tài liệu {document_code} sẵn sàng trong RAG để so sánh.", "sources": []}
	if len(documents) > 1:
		names = ", ".join(doc.file_name for doc in documents[:10])
		return {"answer": f"Có nhiều tài liệu {document_code}. Bạn chọn tên tệp trong dấu ngoặc kép: {names}.", "sources": []}
	rows = frappe.db.sql(
		"""SELECT d.name AS document, d.file_name, c.page, c.content
		FROM sw_rag_document d JOIN sw_rag_chunk c ON c.document=d.name
		WHERE d.name=%s ORDER BY CAST(SUBSTRING_INDEX(c.name, ':', -1) AS UNSIGNED), c.name LIMIT 41""",
		documents[0].name, as_dict=True)
	if not rows:
		return {"answer": "Tài liệu đã chọn chưa có nội dung để đối chiếu.", "sources": []}
	if len(rows) > 40 or sum(len(row.content) for row in rows) > 48000:
		return {"answer": "Tài liệu quá dài để so sánh đầy đủ trong một lượt. Bạn chọn tài liệu ngắn hơn nhé.", "sources": []}
	if not model.configured:
		return {"answer": "Chưa cấu hình mô hình để so sánh dữ liệu ERP với tài liệu RAG.", "sources": []}
	try:
		answer = model.chat_policy_configuration(question, erp["answer"], _source_context(rows), rules_only=rules_only)
	except RAGError:
		return {"answer": "Chưa tạo được kết quả so sánh ERP với tài liệu. Bạn thử lại nhé.", "sources": []}
	sources = _cited_sources(answer, rows)
	if not sources:
		return {"answer": "Chưa tạo được kết quả so sánh có căn cứ từ tài liệu. Bạn thử lại nhé.", "sources": []}
	if rules_only:
		rule_names = re.findall(r"(?m)^- Quy tắc (PR-[A-Z0-9-]+)\b", erp["answer"], re.IGNORECASE)
		erp_sources = [{"doctype": "Policy Rule", "name": name} for name in rule_names]
	else:
		erp_sources = [{"doctype": "Policy", "name": policy}, {"doctype": "Policy Version", "name": version}]
	return {"answer": answer, "sources": sources, "erp_sources": erp_sources}


def _propose_policy_fields(question):
	"""Suggest ERP form values from a uniquely identified ready document."""
	from social_welfare.erp_questions import QueryError, _display, _resolve, _rows, fields_for, plain

	text = plain(question)
	program_proposal = bool(re.search(r"\b(?:chuong trinh|doctype support program)\b", text))
	rule_proposal = bool(re.search(r"\b(?:quy tac|dieu kien xet duyet)\b", text))
	if not (re.search(r"\b(?:nhap|dien|tao|them|de xuat|goi y)\b", text)
	        and (program_proposal or rule_proposal or re.search(r"\b(?:chinh sach|doctype policy|doctype chinh sach)\b", text))
	        and re.search(r"\b(?:truong|doctype|bieu mau|nhap|dien|tao|them)\b", text)
	        and not re.search(r"\b(?:so sanh|doi chieu|phu hop|khac nhau)\b", text)):
		return None
	codes = set(re.findall(r"(?<![\w-])(?:CN|HG)\d{1,4}(?![\w-])", question.upper()))
	version_info = None
	version_codes = set(re.findall(r"\bPV-[A-Z0-9-]+\b", question.upper()))
	if program_proposal and version_codes:
		if len(version_codes) != 1:
			return {"answer": "Bạn chọn một phiên bản chính sách để đề xuất chương trình nhé.", "sources": []}
		try:
			version = _resolve('Policy Version', next(iter(version_codes)))
			permitted = fields_for('Policy Version')
			if 'policy' not in permitted:
				raise QueryError('Bạn không có quyền xem chính sách liên kết của phiên bản này.')
			fields = ['name', 'policy'] + [name for name in
				('version_number', 'status', 'effective_from', 'effective_to', 'approved_by', 'approved_on')
				if name in permitted]
			rows = _rows('Policy Version', filters=[['name', '=', version]], fields=fields)
			if len(rows) != 1 or not rows[0].get('policy'):
				raise QueryError('Không tìm thấy chính sách liên kết với phiên bản trong phạm vi bạn được xem.')
			policy = _resolve('Policy', rows[0]['policy'])
			if not re.fullmatch(r'(?:CN|HG)\d{1,4}', policy.upper()):
				raise QueryError('Mã chính sách liên kết chưa hỗ trợ tìm tài liệu RAG theo tên. Bạn chọn tài liệu cụ thể nhé.')
			if codes and codes != {policy.upper()}:
				raise QueryError(f'Phiên bản {version} liên kết với chính sách {policy}, không trùng mã tài liệu được yêu cầu.')
			codes = {policy.upper()}
			version_info = dict(rows[0])
		except QueryError as exc:
			return {"answer": str(exc), "sources": []}
	if len(codes) != 1:
		return {"answer": "Bạn cho mình một mã tài liệu chính sách, ví dụ CN01, để đề xuất các trường cần nhập nhé.", "sources": []}
	code = codes.pop()
	model = _model()
	if not model.configured:
		return {"answer": "Trợ lý chưa được cấu hình mô hình để đề xuất các trường.", "sources": []}
	quoted = re.search(r'[“"]([^”"]+\.(?:pdf|docx|txt|md))[”"]', question, re.IGNORECASE)
	params = [rf"^{re.escape(code)}([^[:alnum:]]|$)"]
	filename_filter = " AND file_name=%s" if quoted else ""
	if quoted:
		params.append(quoted[1])
	documents = frappe.db.sql(
		"SELECT name, file_name FROM sw_rag_document WHERE status='ready' AND UPPER(file_name) REGEXP %s"
		+ filename_filter + " ORDER BY file_name, name LIMIT 11", tuple(params), as_dict=True)
	if not documents:
		return {"answer": f"Chưa tìm thấy tài liệu {code} sẵn sàng trong RAG. Bạn kiểm tra tài liệu đã nạp nhé.", "sources": []}
	if len(documents) > 1:
		names = ", ".join(doc.file_name for doc in documents[:10])
		return {"answer": f"Có nhiều tài liệu {code}. Bạn chọn tên tệp trong dấu ngoặc kép: {names}.", "sources": []}
	version_candidates = None
	version_note = ''
	if program_proposal and version_info is None:
		try:
			policy = _resolve('Policy', code)
			permitted = fields_for('Policy Version')
			if 'policy' not in permitted:
				raise QueryError('Không có quyền xem chính sách liên kết của phiên bản.')
			fields = ['name', 'policy'] + [name for name in
				('version_number', 'status', 'effective_from', 'effective_to', 'approved_by', 'approved_on')
				if name in permitted]
			version_candidates = _rows('Policy Version', filters=[['policy', '=', policy]], fields=fields,
			                           order_by='name asc')
		except QueryError:
			version_note = 'Chưa thể xác định phiên bản liên kết trong phạm vi bạn được xem; cần kiểm tra trong ERP.'
			version_candidates = []
	rows = frappe.db.sql(
		"""SELECT d.name AS document, d.file_name, c.page, c.content
		FROM sw_rag_document d JOIN sw_rag_chunk c ON c.document=d.name
		WHERE d.name=%s ORDER BY CAST(SUBSTRING_INDEX(c.name, ':', -1) AS UNSIGNED), c.name LIMIT 41""",
		documents[0].name, as_dict=True)
	if not rows:
		return {"answer": "Tài liệu đã chọn chưa có nội dung để đề xuất các trường.", "sources": []}
	if len(rows) > 40 or sum(len(row.content) for row in rows) > 48000:
		return {"answer": "Tài liệu quá dài để đọc đầy đủ trong một lượt. Bạn chọn tài liệu ngắn hơn nhé.", "sources": []}
	try:
		if program_proposal:
			if version_info is None:
				answer = model.propose_program_fields(question, code, _source_context(rows), omit_version=True)
			else:
				answer = model.propose_program_fields(question, code, _source_context(rows), verified_version=version_info)
		elif rule_proposal:
			answer = model.propose_rule_fields(question, code, _source_context(rows))
		else:
			answer = model.propose_policy_fields(question, code, _source_context(rows))
	except RAGError:
		return {"answer": "Chưa tạo được đề xuất từ tài liệu. Bạn thử lại nhé.", "sources": []}
	sources = _cited_sources(answer, rows)
	if not sources:
		return {"answer": "Chưa tạo được đề xuất có căn cứ từ tài liệu. Bạn thử lại nhé.", "sources": []}
	if version_candidates is not None:
		answer = '\n'.join(line for line in answer.splitlines()
		                   if not re.match(r'^\s*[-*•]?\s*(?:\*\*)?Phiên bản chính sách\b', line, re.IGNORECASE)).rstrip()
		if version_candidates:
			labels = []
			for item in version_candidates[:10]:
				parts = [item['name']]
				if item.get('status'):
					parts.append(_display(item['status']))
				if item.get('effective_from'):
					parts.append(f"từ {_display(item['effective_from'])}")
				if item.get('effective_to'):
					parts.append(f"đến {_display(item['effective_to'])}")
				labels.append(' · '.join(parts))
			version_note = '; '.join(labels)
			if len(version_candidates) > 10:
				version_note += f'; hiển thị 10 trong {len(version_candidates)} phiên bản'
			version_note += '. Cán bộ kiểm tra phê duyệt và hiệu lực tại ngày chốt trước khi chọn.'
		elif not version_note:
			version_note = f'Chưa tìm thấy phiên bản của {code} trong phạm vi bạn được xem.'
		answer += '\n- Phiên bản chính sách: ' + version_note
	result = {"answer": answer, "sources": sources}
	if version_info:
		result['erp_sources'] = [{'doctype': 'Policy Version', 'name': version_info['name']},
		                         {'doctype': 'Policy', 'name': version_info['policy']}]
	elif version_candidates:
		result['erp_sources'] = [{'doctype': 'Policy Version', 'name': item['name']} for item in version_candidates[:10]]
	return result


def _explain_policy_document(question):
	"""Answer an explicit policy explanation from its matching indexed document."""
	if not re.search(r"\b(?:giải\s+thích|giai\s+thich)\b", question, re.IGNORECASE):
		return None
	if not re.search(r"\b(?:chính\s+sách|chinh\s+sach)\b", question, re.IGNORECASE):
		return None
	codes = {code.upper() for code in re.findall(r"\b((?:HG|CN)\d{1,4})\b", question, re.IGNORECASE)}
	if len(codes) != 1:
		return None
	model = _model()
	if not model.configured:
		return None
	code = codes.pop()
	quoted = re.search(r'[“\"]([^”\"]+\.(?:pdf|docx|txt|md))[”\"]', question, re.IGNORECASE)
	filename = quoted.group(1) if quoted else None
	where_filename = " AND file_name=%s" if filename else ""
	params = [model.embedding_model, rf"^{code}([^[:alnum:]]|$)"]
	if filename:
		params.append(filename)
	documents = frappe.db.sql(
		"""SELECT name, file_name FROM sw_rag_document
		WHERE status='ready' AND model=%s AND UPPER(file_name) REGEXP %s"""
		+ where_filename + " ORDER BY file_name, name LIMIT 2",
		tuple(params), as_dict=True,
	)
	if not documents:
		return None
	if len(documents) > 1:
		return {"answer": f"Có nhiều tài liệu cho chính sách {code}. Bạn hỏi lại kèm tên tệp cụ thể trong dấu ngoặc kép để tránh trộn các phiên bản.", "sources": []}
	rows = frappe.db.sql(
		"""SELECT d.name AS document, d.file_name, c.page, c.content
		FROM sw_rag_document d JOIN sw_rag_chunk c ON c.document=d.name
		WHERE d.name=%s ORDER BY CAST(SUBSTRING_INDEX(c.name, ':', -1) AS UNSIGNED), c.name LIMIT 40""",
		documents[0].name, as_dict=True,
	)
	if not rows:
		return None
	selected, size = [], 0
	for row in rows:
		if size + len(row.content) > 48000:
			break
		selected.append(row)
		size += len(row.content)
	if not selected:
		return {"answer": "Tài liệu chính sách quá dài để giải thích. Bạn nạp lại tài liệu thành các đoạn ngắn hơn nhé.", "sources": []}
	answer = model.chat(question, _source_context(selected), [])
	sources = _cited_sources(answer, selected)
	if not sources:
		return {"answer": "Mình tìm thấy tài liệu chính sách nhưng chưa tạo được lời giải thích có trích dẫn. Bạn thử hỏi lại giúp mình.", "sources": []}
	if len(selected) < len(rows) or len(rows) == 40:
		answer += "\nLưu ý: câu trả lời chỉ dựa trên phần đầu tài liệu đã đọc; có thể còn nội dung chưa được xét."
	return {"answer": answer, "sources": sources}


def _list_rag_documents(question, conversation_id=None):
	"""Answer inventory questions from metadata, not retrieved text chunks."""
	from social_welfare.erp_questions import _context_key, plain

	text = plain(question)
	policy_only = bool(re.search(r"\bchinh sach\b", text))
	count_only = bool(re.search(r"\b(?:bao nhieu|so luong|dem)\b", text)) and not re.search(
		r"\b(?:liet ke|danh sach|co nhung)\b", text
	)
	if not (re.search(r"\b(?:rag|kho tai lieu)\b", text)
			and re.search(r"\b(?:tai lieu|van ban|tep|file|chinh sach)\b", text)
			and re.search(r"\b(?:liet ke|danh sach|co nhung|tai lieu nao|bao nhieu|so luong|dem)\b", text)
			and not re.search(r"\b(?:cn|hg)\d+\b", text)):
		return None
	if conversation_id:
		frappe.cache().delete_value(_context_key(conversation_id), user=True)
	rows = manage_documents()
	policy_code = lambda row: re.match(r"^((?:CN|HG)\d+)(?:[^A-Za-z0-9]|$)", row.file_name or "", re.IGNORECASE)
	if policy_only:
		rows = [row for row in rows if row.category in {"individual", "household"} or policy_code(row)]
	if not rows:
		kind = "tài liệu chính sách" if policy_only else "tài liệu"
		return {"answer": f"Kho RAG hiện chưa có {kind} nào.", "sources": []}
	ready = [row for row in rows if row.status == "ready"]
	sources = [
		{"document": row.name, "filename": row.file_name, "page": ""}
		for row in ready
	]
	if count_only:
		if not policy_only:
			return {"answer": f"Kho RAG hiện có {len(rows)} tài liệu, trong đó {len(ready)} tài liệu sẵn sàng tra cứu.", "sources": sources}
		codes = list(dict.fromkeys(match.group(1).upper() for row in ready if (match := policy_code(row))))
		uncoded = len(ready) - sum(bool(policy_code(row)) for row in ready)
		if codes:
			minimum = "ít nhất " if uncoded else ""
			answer = f"Kho RAG hiện có {minimum}{len(codes)} chính sách sẵn sàng tra cứu trong {len(ready)} tài liệu: " + ", ".join(codes) + "."
		else:
			answer = f"Kho RAG có {len(ready)} tài liệu chính sách sẵn sàng, nhưng tên tệp không có mã CN/HG để xác định số chính sách duy nhất."
		if uncoded and codes:
			answer += f" Có {uncoded} tài liệu không có mã CN/HG trong tên, nên chưa thể xác định tổng số chính sách duy nhất."
		if len(rows) > len(ready):
			answer += f" Ngoài ra, {len(rows) - len(ready)} tài liệu chính sách chưa sẵn sàng tra cứu."
		return {"answer": answer, "sources": sources}
	status_labels = {"ready": "Sẵn sàng", "pending": "Đang xử lý", "failed": "Lỗi"}
	kind = "tài liệu chính sách" if policy_only else "tài liệu"
	lines = [f"Kho RAG hiện có {len(rows)} {kind}:"]
	for index, row in enumerate(rows, 1):
		filename = str(row.file_name).replace("\r", " ").replace("\n", " ")
		lines.append(f"{index}. {filename} — {status_labels.get(row.status, 'Chưa rõ trạng thái')}")
	return {"answer": "\n".join(lines), "sources": sources}


@frappe.whitelist(methods=["POST"])
def ask(question, attachment=None, conversation_id=None):
	_require_user()
	question = (question or "").strip()
	if not question or len(question) > 2000:
		frappe.throw("Câu hỏi cần có nội dung và không vượt quá 2.000 ký tự.")
	if conversation_id is not None and (not isinstance(conversation_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", conversation_id)):
		frappe.throw("Mã cuộc trò chuyện không hợp lệ.")
	from social_welfare.erp_questions import _context_key, _remember_context

	cache = frappe.cache()
	key = _context_key(conversation_id) + ":turns" if conversation_id else None
	turns = (cache.get_value(key, user=True) or [])[-MAX_CHAT_TURNS:] if key else []
	result = _answer_turn(question, attachment, conversation_id, turns)
	if key:
		turn = {"question": question}
		if result.get("erp_query"):
			active = cache.get_value(_context_key(conversation_id), user=True) or {}
			if active.get("query"):
				turn["query"] = active["query"]
				if active.get("record"):
					turn["record"] = active["record"]
		_remember_context(cache, key, [*turns, turn][-MAX_CHAT_TURNS:])
	return result


def _answer_turn(question, attachment, conversation_id, turns):
	if attachment:
		filename, content, truncated = _attachment_context(attachment)
		model = _model()
		if not model.configured:
			return {"answer": "Trợ lý chưa được cấu hình API key trên máy chủ.", "sources": []}
		if truncated:
			content += "\n\n[Chỉ có 60.000 ký tự đầu của tệp; nội dung phía sau chưa được cung cấp.]"
		return {"answer": model.chat_attachment(question, filename, content), "sources": [], "attachment_truncated": truncated}
	intent = small_talk_intent(question)
	if intent is not None:
		model = _model()
		cache = frappe.cache()
		key = f"social_welfare:small_talk:last:{intent}"
		stored = cache.get_value(key, user=True) or ""
		try:
			recent = json.loads(stored) if isinstance(stored, str) else stored
		except (TypeError, ValueError):
			recent = [stored]
		recent = [reply for reply in recent if isinstance(reply, str)][-3:] if isinstance(recent, list) else []
		if model.configured:
			try:
				answer = model.chat_small_talk(question, intent, recent)
			except RAGError:
				answer = fallback_small_talk(intent, recent)
		else:
			answer = fallback_small_talk(intent, recent)
		cache.set_value(key, json.dumps([*recent, answer][-3:]), user=True, expires_in_sec=24 * 60 * 60)
		return {"answer": answer, "sources": []}
	documents = _list_rag_documents(question, conversation_id=conversation_id)
	if documents is not None:
		return documents
	program_comparison = _compare_program_configuration(question)
	if program_comparison is not None:
		return program_comparison
	configuration_comparison = _compare_policy_configuration(question)
	if configuration_comparison is not None:
		return configuration_comparison
	policy_proposal = _propose_policy_fields(question)
	if policy_proposal is not None:
		return policy_proposal
	from social_welfare.erp_questions import answer_question, is_program_beneficiary_question, is_policy_structure_question, is_policy_rules_question, _context_key, _operational_followup, plain
	context = frappe.cache().get_value(_context_key(conversation_id), user=True) if conversation_id else None
	if is_policy_structure_question(question) or is_policy_rules_question(question, context) or is_program_beneficiary_question(question, context):
		return _naturalize_data_answer(question, answer_question(
			question, model=_model(), conversation_id=conversation_id, turns=turns))
	if (_operational_followup(question, context or {}) or
	        (re.search(r'\b(?:ER|RES|VC|AB|DIS)-[A-Z0-9-]+\b', question, re.IGNORECASE)
	         and not re.search(r'\b(?:chinh sach|tai lieu|chuong trinh)\b', plain(question)))):
		return _naturalize_data_answer(question, answer_question(
			question, model=_model(), conversation_id=conversation_id, turns=turns))
	comparison = _compare_policy(question, conversation_id=conversation_id)
	if comparison is not None:
		if comparison.get("comparison", {}).get("mode") == "erp":
			return _naturalize_data_answer(question, comparison)
		return comparison
	policy_explanation = _explain_policy_document(question)
	if policy_explanation is not None:
		return policy_explanation
	erp_answer = answer_question(question, model=_model(), conversation_id=conversation_id, turns=turns)
	if erp_answer is not None:
		return _naturalize_data_answer(question, erp_answer)
	model = _model()
	if not model.configured:
		return {"answer": "Trợ lý chưa được cấu hình API key trên máy chủ.", "sources": []}
	ready = frappe.db.sql("SELECT 1 FROM sw_rag_document WHERE status='ready' AND model=%s LIMIT 1", model.embedding_model)
	if not ready:
		return {"answer": model.chat_without_sources(question, "chưa có tài liệu sẵn sàng"), "sources": []}
	vector = json.dumps(model.embed([question], "RETRIEVAL_QUERY")[0])
	rows = frappe.db.sql("""SELECT d.name AS document, d.file_name, c.page, c.content,
		VEC_DISTANCE_COSINE(c.embedding, VEC_FromText(%s)) AS distance
		FROM sw_rag_chunk c JOIN sw_rag_document d ON d.name=c.document
		WHERE d.status='ready' AND d.model=%s
		ORDER BY distance LIMIT 5""", (vector, model.embedding_model), as_dict=True)
	if not rows:
		return {"answer": model.chat_without_sources(question, "không tìm thấy đoạn tài liệu"), "sources": []}
	answer = model.chat(question, _source_context(rows), [{"role": "user", "content": t["question"]} for t in turns])
	sources = _cited_sources(answer, rows)
	if not sources:
		return {"answer": model.chat_without_sources(question, "không có tài liệu nguồn hợp lệ"), "sources": []}
	return {"answer": answer, "sources": sources}
