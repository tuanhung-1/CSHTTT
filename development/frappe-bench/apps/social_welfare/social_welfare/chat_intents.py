"""Recognize short conversational messages that do not need ERP or RAG lookup."""

import re
import unicodedata
from difflib import SequenceMatcher


def _plain(text):
	text = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
	text = "".join(char for char in text if unicodedata.category(char) != "Mn")
	return re.sub(r"[^a-z0-9]+", " ", text).strip()


def small_talk_intent(question):
	"""Classify a message only when the whole text is conversational."""
	plain = _plain(question)
	address = r"(?:ban|chat ?bot|chat ?box|tro ly|bot|em|minh)"
	greeting = rf"(?:xin chao|chao|hello|hi|hey|alo)(?: (?:{address}|buoi sang|buoi chieu|buoi toi))*"
	if re.fullmatch(r"chao nhe|chao nha", plain):
		return "farewell"
	if re.fullmatch(rf"{greeting}(?: nhe| nha| a)?", plain):
		return "greeting"
	core = re.sub(r"^(?:xin chao|chao|hello|hi|hey|alo) ", "", plain)
	core = re.sub(r"(?: nhe| nha| a| vay| voi)$", "", core)
	if re.fullmatch(rf"(?:cam on|cam on rat nhieu|thanks|thank you)(?: (?:{address}|nhe|nha|nhieu|rat nhieu))*", core):
		return "thanks"
	if re.fullmatch(rf"(?:(?:cam on|chao) (?:ban )?)?(?:tam biet|hen gap lai|bye(?: bye)?|goodbye)(?: {address})*", core):
		return "farewell"
	if re.fullmatch(r"(?:ban|tro ly|chat ?bot|chat ?box)(?: nay)? (?:la ai|ten gi|ten la gi|la gi)", core):
		return "identity"
	if re.fullmatch(
		r"(?:ban|chat ?bot|chat ?box|tro ly)(?: nay)? (?:co the )?(?:lam|giup|ho tro)(?: duoc)? (?:toi |minh )?(?:nhung )?gi"
		r"|(?:toi|minh) co the hoi (?:(?:ban|chat ?bot|tro ly) )?(?:nhung )?gi"
		r"|(?:huong dan (?:toi |minh )?)?(?:cach su dung|su dung chat ?bot|su dung tro ly)"
		r"|(?:huong dan su dung|giup toi voi|giup minh voi)", core,
	):
		return "capabilities"
	if re.fullmatch(r"(?:ban|tro ly|chat ?bot) khoe khong", core):
		return "wellbeing"
	if re.fullmatch(
		r"(?:ok|okay|oke|oki|dong y|duoc roi|ro roi|da ro|hieu roi|da hieu|biet roi)"
		r"|(?:toi|minh) (?:da )?hieu roi", core,
	):
		return "acknowledgement"
	if re.fullmatch(r"(?:toi |minh )?(?:xin loi|sorry)(?: ban)?", core):
		return "apology"
	if re.fullmatch(
		r"(?:(?:ban|chat ?bot|tro ly) )?(?:gioi qua|hay qua|tuyet voi|rat huu ich|de thuong qua)"
		r"|(?:ban|chat ?bot|tro ly) (?:rat gioi|tra loi hay qua|giup ich rat nhieu)", core,
	):
		return "compliment"
	if re.fullmatch(
		r"(?:ban|chat ?bot|tro ly) (?:oi|dau roi|(?:co |con )?(?:o )?do khong|co online khong)"
		r"|co ai (?:o )?do khong", core,
	):
		return "availability"
	if re.fullmatch(
		r"(?:toi |minh )?(?:chua hieu|khong hieu|van chua hieu)(?: lam)?"
		r"|(?:y ban la gi|ban noi gi vay)", core,
	):
		return "confusion"
	return None


SMALL_TALK_REPLIES = {
	"greeting": (
		"Chào bạn! Mình sẵn sàng hỗ trợ khi bạn cần.",
		"Xin chào! Bạn cứ gửi câu hỏi, mình sẽ giúp tra cứu.",
		"Chào bạn, rất vui được hỗ trợ bạn hôm nay.",
		"Mình đây, chào bạn nhé!",
		"Xin chào bạn! Mình đang sẵn sàng.",
	),
	"thanks": (
		"Không có gì, mình rất vui vì đã giúp được bạn.",
		"Rất vui được hỗ trợ bạn!",
		"Bạn cứ hỏi thêm khi cần nhé.",
		"Mình rất vui được giúp bạn.",
	),
	"farewell": (
		"Tạm biệt bạn, hẹn gặp lại nhé!",
		"Chào bạn, chúc bạn một ngày tốt lành!",
		"Hẹn gặp lại bạn sau nhé!",
		"Tạm biệt, chúc bạn mọi việc thuận lợi!",
	),
	"identity": (
		"Mình là trợ lý an sinh xã hội, có thể giúp bạn tra cứu thông tin trong hệ thống.",
		"Mình là trợ lý của hệ thống an sinh xã hội. Bạn có thể hỏi mình về hồ sơ hoặc tài liệu đã nạp.",
		"Mình là trợ lý hỗ trợ tra cứu thông tin an sinh xã hội cho người dùng hệ thống.",
		"Bạn có thể gọi mình là trợ lý an sinh xã hội. Mình hỗ trợ tra cứu theo quyền truy cập của bạn.",
	),
	"capabilities": (
		"Mình có thể giúp tra cứu hồ sơ trong hệ thống và tìm thông tin trong tài liệu chính sách đã nạp, theo quyền truy cập của bạn.",
		"Bạn có thể hỏi mình về dữ liệu an sinh được phép xem hoặc nội dung chính sách trong tài liệu đã nạp.",
		"Mình hỗ trợ tìm hồ sơ, số liệu trong hệ thống và trả lời câu hỏi dựa trên tài liệu chính sách đã nạp.",
		"Bạn cứ hỏi về hồ sơ hoặc chính sách cần tra cứu; mình sẽ dùng dữ liệu có sẵn để trả lời trong phạm vi bạn được xem.",
	),
	"wellbeing": (
		"Mình ổn, cảm ơn bạn đã hỏi! Mình sẵn sàng hỗ trợ bạn.",
		"Cảm ơn bạn, mình luôn sẵn sàng giúp tra cứu thông tin.",
		"Mình vẫn ở đây để hỗ trợ bạn. Cảm ơn bạn đã hỏi nhé!",
		"Mình ổn nhé, cảm ơn bạn!",
	),
	"acknowledgement": (
		"Được rồi nhé!",
		"Bạn cứ nhắn khi cần hỗ trợ thêm.",
		"Rất vui vì bạn đã nắm được thông tin.",
		"Mình vẫn sẵn sàng nếu bạn có câu hỏi tiếp theo.",
	),
	"apology": (
		"Không sao đâu bạn nhé.",
		"Bạn đừng ngại, mình sẵn sàng hỗ trợ.",
		"Không có gì phải lo đâu, bạn cứ tiếp tục nhé.",
		"Mình hiểu mà, bạn cứ trao đổi thoải mái.",
	),
	"compliment": (
		"Cảm ơn bạn, mình rất vui vì đã giúp được bạn!",
		"Lời động viên của bạn thật dễ thương, cảm ơn bạn nhé!",
		"Rất vui khi thông tin mình cung cấp hữu ích cho bạn.",
		"Cảm ơn bạn đã động viên mình!",
	),
	"availability": (
		"Mình đây, bạn cứ gửi câu hỏi nhé.",
		"Có mình ở đây! Bạn đang cần hỗ trợ gì?",
		"Mình vẫn đang sẵn sàng hỗ trợ bạn.",
		"Bạn nhắn tiếp đi nhé, mình đang nhận được tin nhắn của bạn.",
	),
	"confusion": (
		"Bạn chưa rõ đoạn nào? Bạn gửi lại phần đó để mình giải thích dễ hiểu hơn nhé.",
		"Bạn có thể chỉ giúp mình ý đang khó hiểu không? Mình sẽ giải thích từng bước.",
		"Mình sẵn sàng giải thích thêm. Bạn muốn làm rõ nội dung nào?",
		"Bạn gửi lại câu hoặc thuật ngữ cần giải thích nhé.",
	),
}


def repetitive_reply(answer, recent_replies):
	"""Reject near-duplicates of recent replies, including punctuation-only changes."""
	plain = _plain(answer)
	return any(SequenceMatcher(None, plain, _plain(previous)).ratio() >= 0.78 for previous in recent_replies if previous)


def fallback_small_talk(intent, recent_replies=()):
	"""Keep conversational messages available if Gemini is unavailable or repeats itself."""
	replies = SMALL_TALK_REPLIES[intent]
	return next((reply for reply in replies if not repetitive_reply(reply, recent_replies)), replies[0])
