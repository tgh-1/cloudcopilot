import json
import sys

from rag_service import RagServiceError, analyze_request


user_message = " ".join(sys.argv[1:]).strip()
if not user_message:
    raise SystemExit(
        '请在命令后提供需求，例如：python agent_rag_v1.py "个人博客需求"'
    )

try:
    output = analyze_request(user_message)
except RagServiceError as exc:
    raise SystemExit(str(exc)) from exc

print(json.dumps(output, ensure_ascii=False, indent=2))

