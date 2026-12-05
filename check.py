import os
import json
import anthropic

api_key = os.getenv("ANTHROPIC_API_KEY")
if not api_key:
    with open(os.path.expanduser("~/.claude/settings.json"), "r", encoding="utf-8") as f:
        api_key = json.load(f).get("env", {}).get("ANTHROPIC_API_KEY")

client = anthropic.Anthropic(api_key=api_key)

try:
    resp = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=1024,
        system="Bạn là trợ lý lập trình.",
        messages=[{
            "role": "user",
            "content": "Viết một đoạn văn khoảng 150 từ giải thích cơ chế hoạt động của HTTPS và TLS handshake."
        }],
    )
    print(f"[OK] Input: {resp.usage.input_tokens} | Output: {resp.usage.output_tokens}\n")
    for block in resp.content:
        if block.type == "text":
            print(block.text)
except anthropic.APIStatusError as e:
    print(f"[LỖI {e.status_code}] {e.message}")