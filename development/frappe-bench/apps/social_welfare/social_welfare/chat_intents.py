"""Short conversational replies that do not need ERP data or policy documents."""

import re
import unicodedata


def _plain(text):
	text = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
	text = "".join(char for char in text if unicodedata.category(char) != "Mn")
	return re.sub(r"[^a-z0-9]+", " ", text).strip()


def answer_small_talk(question):
	"""Return a reply only when the whole message is a conversational phrase."""
	plain = _plain(question)
	address = r"(?:ban|chat ?bot|chat ?box|tro ly|bot|em)"
	if re.fullmatch(rf"(?:xin chao|chao|hello|hi|hey|alo)(?: (?:{address}|buoi sang|buoi chieu|buoi toi))*", plain):
		return "Chào bạn! Mình là trợ lý an sinh. Bạn muốn hỏi về chính sách hỗ trợ hay dữ liệu hộ gia đình?"
	if re.fullmatch(rf"(?:cam on|thanks|thank you)(?: (?:{address}|nhe|nhieu|rat nhieu))*", plain):
		return "Rất vui được giúp bạn. Nếu cần tra cứu thêm, bạn cứ hỏi nhé!"
	if re.fullmatch(rf"(?:tam biet|hen gap lai|bye|goodbye)(?: {address})*", plain):
		return "Tạm biệt bạn! Khi cần tra cứu chính sách hoặc số liệu, mình luôn sẵn sàng."
	if plain in {
		"ban la ai", "ban ten gi", "tro ly la ai", "chatbot la ai", "chat box la ai",
		"chatbot nay la gi", "chat box nay la gi",
	}:
		return "Mình là trợ lý An sinh xã hội. Mình giúp tra cứu tài liệu chính sách và trả lời một số câu hỏi về dữ liệu ERP theo quyền của bạn."
	if plain in {
		"ban lam duoc gi", "ban co the lam gi", "ban co the giup gi", "ban giup duoc gi",
		"ban co the giup toi gi", "toi co the hoi gi", "huong dan su dung", "giup toi voi",
	}:
		return "Bạn có thể hỏi về điều kiện hỗ trợ trong tài liệu đã nạp, số hộ theo phân loại, thu nhập hoặc tìm hộ theo mã và tên chủ hộ. Dữ liệu ERP chỉ được trả về trong phạm vi bạn có quyền xem."
	if plain in {"ban khoe khong", "tro ly khoe khong", "chatbot khoe khong"}:
		return "Mình vẫn sẵn sàng giúp bạn. Hôm nay bạn muốn tra cứu thông tin gì?"
	return None
