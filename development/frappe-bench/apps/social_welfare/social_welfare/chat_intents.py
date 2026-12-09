"""Recognize short conversational messages that do not need ERP or RAG lookup."""

import re
import unicodedata


def _plain(text):
	text = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
	text = "".join(char for char in text if unicodedata.category(char) != "Mn")
	return re.sub(r"[^a-z0-9]+", " ", text).strip()


def small_talk_intent(question):
	"""Classify a message only when the whole text is conversational."""
	plain = _plain(question)
	address = r"(?:ban|chat ?bot|chat ?box|tro ly|bot|em)"
	if re.fullmatch(rf"(?:xin chao|chao|hello|hi|hey|alo)(?: (?:{address}|buoi sang|buoi chieu|buoi toi))*", plain):
		return "greeting"
	if re.fullmatch(rf"(?:cam on|thanks|thank you)(?: (?:{address}|nhe|nhieu|rat nhieu))*", plain):
		return "thanks"
	if re.fullmatch(rf"(?:tam biet|hen gap lai|bye|goodbye)(?: {address})*", plain):
		return "farewell"
	if plain in {
		"ban la ai", "ban ten gi", "tro ly la ai", "chatbot la ai", "chat box la ai",
		"chatbot nay la gi", "chat box nay la gi",
	}:
		return "identity"
	if plain in {
		"ban lam duoc gi", "ban co the lam gi", "ban co the giup gi", "ban giup duoc gi",
		"ban co the giup toi gi", "toi co the hoi gi", "huong dan su dung", "giup toi voi",
	}:
		return "capabilities"
	if plain in {"ban khoe khong", "tro ly khoe khong", "chatbot khoe khong"}:
		return "wellbeing"
	return None
