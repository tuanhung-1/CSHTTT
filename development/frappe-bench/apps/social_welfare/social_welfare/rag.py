"""Shared policy-document RAG for authenticated users."""

import json
import os
import re
import sqlite3
import uuid
from pathlib import Path

import frappe

from social_welfare import has_chat_permission
from social_welfare.chat_intents import small_talk_intent
from social_welfare.rag_helpers import GeminiClient, RAGError, extract_pages, render_docx_preview, split_text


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


def _naturalize_data_answer(question, result):
	"""Generate every ERP answer from checked facts, falling back only if generation fails."""
	required = result.pop("_llm_literals", None)
	count = result.pop("_llm_count", None)
	model = _model()
	if not model.configured:
		return result
	correction = ""
	for _ in range(2):
		try:
			answer = model.chat_database(question, result["answer"], correction)
		except RAGError:
			return result
		plain_answer = answer.replace("\\`", "`").replace("\\|", "|")
		numbers = r"\d+(?:[.,]\d+)*"
		source = result["answer"].casefold()
		generated = plain_answer.casefold()
		valid = (
			(not required or all(literal in plain_answer for literal in required))
			and (count is None or bool(re.search(rf"(?<!\d){count}(?!\d)", plain_answer)))
			and set(re.findall(numbers, plain_answer)).issubset(set(re.findall(numbers, result["answer"])))
			and ("không có quyền" not in source or any(word in generated for word in ("không có quyền", "không được phép", "chưa được phép", "không thể xem")))
			and (not (source.startswith("không tìm thấy") or source.startswith("không có ")) or any(word in generated for word in ("không", "chưa")))
		)
		if valid:
			return {**result, "answer": answer}
		correction = "Câu trước đã bỏ sót hoặc thêm dữ kiện. Chỉ dùng đúng kết quả ERP; giữ nguyên mã, số lượng và các giá trị sau: " + ", ".join(required or [])[:1200]
	return result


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


def _source_context(rows):
	return "\n\n".join(
		f"NGUỒN [{i}] — {row.file_name}" + (f", trang {row.page}" if row.page else "") + f"\n{row.content}"
		for i, row in enumerate(rows, 1)
	)


def _cited_sources(answer, rows):
	cited = {int(number) for number in re.findall(r"\[([0-9]{1,4})\]", answer)}
	sources = []
	seen_documents = set()
	for i, row in enumerate(rows, 1):
		if i in cited and row.document not in seen_documents:
			seen_documents.add(row.document)
			sources.append({"document": row.document, "filename": row.file_name, "page": row.page})
	return sources


def _compare_policy(question):
	"""Route questions with an ERP subject code and a RAG policy code together."""
	upper = question.upper()
	subjects = set(re.findall(r"\b(?:CT-[0-9]+|HH-[0-9]{4}-[0-9]+)\b", upper))
	policies = set(re.findall(r"\b(?:CN|HG)[0-9]+\b", upper))
	if not subjects or not policies:
		return None
	if len(subjects) != 1 or len(policies) != 1:
		return {"answer": "Bạn chọn một mã công dân hoặc hộ gia đình và một mã chính sách để đối chiếu nhé.", "sources": []}

	from social_welfare.db_chat import policy_subject_facts

	subject, policy = next(iter(subjects)), next(iter(policies))
	facts = policy_subject_facts(subject)
	if facts is None:
		return {"answer": f"Không tìm thấy hồ sơ {subject} trong phạm vi bạn được xem để đối chiếu với {policy}.", "sources": []}

	# An exact filename code can fetch indexed text even after a change of embedding model.
	limit = 40
	rows = frappe.db.sql("""SELECT d.name AS document, d.file_name, c.page, c.content
		FROM sw_rag_document d JOIN sw_rag_chunk c ON c.document=d.name
		WHERE d.status='ready' AND UPPER(d.file_name) REGEXP %s
		ORDER BY d.file_name, d.name, CAST(SUBSTRING_INDEX(c.name, ':', -1) AS UNSIGNED), c.name
		LIMIT %s""", (rf"^{policy}([^[:alnum:]]|$)", limit + 1), as_dict=True)
	if not rows:
		return {"answer": f"Chưa có tài liệu {policy} sẵn sàng trong kho RAG để đối chiếu với {subject}.", "sources": []}
	model = _model()
	if not model.configured:
		return {"answer": "Trợ lý chưa được cấu hình API key trên máy chủ.", "sources": []}
	context = _source_context(rows[:limit])
	comparison = {"Mã chính sách": policy, "Dữ kiện ERP đọc được": facts, "Tài liệu bị giới hạn": len(rows) > limit}
	answer = model.chat(question, context, [], comparison=comparison)
	sources = _cited_sources(answer, rows[:limit])
	if not sources:
		return {"answer": f"Chưa có câu trả lời kèm trích dẫn kiểm chứng được từ {policy} để đối chiếu với {subject}.", "sources": []}
	return {"answer": answer, "sources": sources}


@frappe.whitelist(methods=["POST"])
def ask(question, attachment=None):
	_require_user()
	question = (question or "").strip()
	if not question or len(question) > 2000:
		frappe.throw("Câu hỏi cần có nội dung và không vượt quá 2.000 ký tự.")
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
		if not model.configured:
			return {"answer": "Trợ lý chưa được cấu hình API key trên máy chủ.", "sources": []}
		cache = frappe.cache()
		key = f"social_welfare:small_talk:last:{intent}"
		previous = cache.get_value(key, user=True) or ""
		try:
			answer = model.chat_small_talk(question, intent, previous)
		except RAGError:
			return {"answer": "Mình chưa thể trả lời lúc này. Bạn thử lại sau nhé.", "sources": []}
		cache.set_value(key, answer, user=True, expires_in_sec=24 * 60 * 60)
		return {"answer": answer, "sources": []}
	comparison = _compare_policy(question)
	if comparison is not None:
		return comparison
	from social_welfare.erp_chat import answer_erp_question

	erp_answer = answer_erp_question(question)
	if erp_answer is not None:
		return _naturalize_data_answer(question, erp_answer)
	from social_welfare.db_chat import answer_database_question

	database_answer = answer_database_question(question)
	if database_answer is not None:
		return _naturalize_data_answer(question, database_answer)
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
	answer = model.chat(question, _source_context(rows), [])
	sources = _cited_sources(answer, rows)
	if not sources:
		return {"answer": model.chat_without_sources(question, "không có tài liệu nguồn hợp lệ"), "sources": []}
	return {"answer": answer, "sources": sources}
