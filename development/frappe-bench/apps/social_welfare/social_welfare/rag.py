"""Shared policy-document RAG for authenticated Social Welfare users."""

import json
import os
import re
import sqlite3
import uuid
from pathlib import Path

import frappe

from social_welfare import has_app_permission
from social_welfare.rag_helpers import GeminiClient, RAGError, extract_pages, split_text


def _model():
	key = frappe.conf.get("gemini_api_key") or os.environ.get("GEMINI_API_KEY", "")
	return GeminiClient(
		key,
		frappe.conf.get("rag_chat_model") or "gemini-3.5-flash-lite",
		frappe.conf.get("rag_embed_model") or "gemini-embedding-001",
	)


def _require_user():
	if frappe.session.user == "Guest" or not has_app_permission():
		frappe.throw("Bạn không có quyền sử dụng trợ lý tài liệu.", frappe.PermissionError)


def _require_admin():
	_require_user()
	if frappe.session.user != "Administrator":
		frappe.throw("Chỉ quản trị viên được nạp tài liệu chung.", frappe.PermissionError)


def create_tables():
	"""Run during site migration; vectors stay in the site's MariaDB database."""
	frappe.db.sql_ddl("""CREATE TABLE IF NOT EXISTS `sw_rag_document` (
		`name` varchar(36) PRIMARY KEY, `file_name` varchar(255) NOT NULL,
		`file_url` varchar(500) NOT NULL, `model` varchar(100) NOT NULL,
		`status` varchar(20) NOT NULL, `error` varchar(500) NOT NULL DEFAULT '',
		`created_at` datetime NOT NULL
	) ENGINE=InnoDB""")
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
			"INSERT INTO sw_rag_document (name,file_name,file_url,model,status,created_at) VALUES (%s,%s,%s,%s,'ready',NOW())",
			(document["id"], document["filename"], "legacy:RAG", document["embedding_model"]),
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
	return {"configured": bool(_model().configured), "documents": rows, "can_index": frappe.session.user == "Administrator"}


@frappe.whitelist(methods=["POST"])
def index_file(file_url):
	_require_admin()
	model = _model()
	if not model.configured:
		frappe.throw("Chưa cấu hình gemini_api_key trong site_config.json.")
	file_name = frappe.db.get_value("File", {"file_url": file_url}, "name")
	if not file_name:
		frappe.throw("Không tìm thấy tệp đã tải lên.")
	file_doc = frappe.get_doc("File", file_name)
	if not file_doc.is_private:
		frappe.throw("Chỉ nạp tệp riêng tư để kiểm soát nội dung nguồn.")
	path = Path(file_doc.get_full_path())
	if path.suffix.lower() not in {".pdf", ".docx", ".txt", ".md"} or path.stat().st_size > 12 * 1024 * 1024:
		frappe.throw("Chỉ hỗ trợ PDF, DOCX, TXT, Markdown tối đa 12 MB.")
	doc_id = str(uuid.uuid4())
	frappe.db.sql(
		"INSERT INTO sw_rag_document (name, file_name, file_url, model, status, created_at) VALUES (%s,%s,%s,%s,'pending',NOW())",
		(doc_id, file_doc.file_name, file_url, model.embedding_model),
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
		"SELECT name, file_name, file_url FROM sw_rag_document WHERE name=%s AND status='ready'",
		document,
		as_dict=True,
	)
	if not row:
		frappe.throw("Không tìm thấy tài liệu nguồn.")
	row = row[0]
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


@frappe.whitelist()
def source_file(document):
	"""Serve an indexed source to any authenticated app role."""
	row, path = _source_path(document)
	frappe.local.response.filename = row.file_name
	frappe.local.response.filecontent = path.read_bytes()
	frappe.local.response.display_content_as = "inline" if Path(row.file_name).suffix.lower() in {".pdf", ".txt", ".md"} else "attachment"
	frappe.local.response.type = "download"


@frappe.whitelist(methods=["POST"])
def ask(question):
	_require_user()
	question = (question or "").strip()
	if not question or len(question) > 2000:
		frappe.throw("Câu hỏi cần có nội dung và không vượt quá 2.000 ký tự.")
	from social_welfare.erp_chat import answer_erp_question

	erp_answer = answer_erp_question(question)
	if erp_answer is not None:
		return erp_answer
	model = _model()
	if not model.configured:
		return {"answer": "Trợ lý chưa được cấu hình API key trên máy chủ.", "sources": []}
	ready = frappe.db.sql("SELECT 1 FROM sw_rag_document WHERE status='ready' AND model=%s LIMIT 1", model.embedding_model)
	if not ready:
		return {"answer": "Chưa có tài liệu chính sách sẵn sàng để tra cứu.", "sources": []}
	vector = json.dumps(model.embed([question], "RETRIEVAL_QUERY")[0])
	rows = frappe.db.sql("""SELECT d.name AS document, d.file_name, c.page, c.content,
		VEC_DISTANCE_COSINE(c.embedding, VEC_FromText(%s)) AS distance
		FROM sw_rag_chunk c JOIN sw_rag_document d ON d.name=c.document
		WHERE d.status='ready' AND d.model=%s
		ORDER BY distance LIMIT 5""", (vector, model.embedding_model), as_dict=True)
	if not rows:
		return {"answer": "Chưa tìm thấy đoạn tài liệu phù hợp.", "sources": []}
	context = "\n\n".join(
		f"NGUỒN [{i}] — {row.file_name}" + (f", trang {row.page}" if row.page else "") + f"\n{row.content}"
		for i, row in enumerate(rows, 1)
	)
	answer = model.chat(question, context, [])
	cited = {int(number) for number in re.findall(r"\[(\d+)\]", answer)}
	if not cited:
		return {"answer": "Tôi chưa tìm thấy thông tin này trong tài liệu đã nạp.", "sources": []}
	sources = []
	seen_documents = set()
	for i, row in enumerate(rows, 1):
		if i in cited and row.document not in seen_documents:
			seen_documents.add(row.document)
			sources.append({"document": row.document, "filename": row.file_name, "page": row.page})
	if not sources:
		return {"answer": "Tôi chưa tìm thấy thông tin này trong tài liệu đã nạp.", "sources": []}
	return {"answer": answer, "sources": sources}
