import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")

api_key = os.getenv("APINEBULA_API_KEY")
base_url = os.getenv("APINEBULA_BASE_URL", "https://apinebula.com/v1")
model = os.getenv("APINEBULA_MODEL", "gpt-5.6-sol")

if not api_key:
    raise SystemExit("未找到 API Key，请检查 .env 文件。")

prompt = (PROJECT_DIR / "prompts" / "selector_json_v1.txt").read_text(encoding="utf-8")
user_message = " ".join(sys.argv[1:]).strip()
if not user_message:
    raise SystemExit('请在命令后提供测试需求，例如：python agent_json_v1.py "个人博客需求"')

client = OpenAI(api_key=api_key, base_url=base_url)
response = client.responses.create(
    model=model,
    instructions=prompt,
    input=user_message,
)

raw_output = response.output_text.strip()
try:
    result = json.loads(raw_output)
except json.JSONDecodeError as exc:
    print("模型没有返回合法 JSON。原始内容如下：")
    print(raw_output)
    raise SystemExit(1) from exc

required_fields = {
    "decision",
    "decision_label",
    "confidence",
    "feasibility",
    "feasibility_reason",
    "known_facts",
    "unknowns",
    "reasoning",
    "risks",
    "follow_up_questions",
    "blockers",
    "minimum_adjustments",
    "citations",
}
missing_fields = sorted(required_fields - result.keys())
if missing_fields:
    raise SystemExit(f"JSON 缺少字段：{', '.join(missing_fields)}")

allowed_values = {
    "decision": {"lighthouse", "cvm", "undetermined", "not_needed"},
    "confidence": {"high", "medium", "low"},
    "feasibility": {"feasible", "conditional", "infeasible"},
}
for field, allowed in allowed_values.items():
    if result[field] not in allowed:
        raise SystemExit(f"字段 {field} 的取值无效：{result[field]}")

print(json.dumps(result, ensure_ascii=False, indent=2))
