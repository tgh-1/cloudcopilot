import json
import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


PROJECT_DIR = Path(__file__).resolve().parent
TEST_DIR = PROJECT_DIR / "tests"
RESULT_DIR = TEST_DIR / "results"

load_dotenv(PROJECT_DIR / ".env")

api_key = os.getenv("APINEBULA_API_KEY")
base_url = os.getenv("APINEBULA_BASE_URL", "https://apinebula.com/v1")
model = os.getenv("APINEBULA_MODEL", "gpt-5.6-sol")

if not api_key:
    raise SystemExit("未找到 API Key，请检查 .env 文件。")

prompt = (PROJECT_DIR / "prompts" / "selector_json_v1.txt").read_text(encoding="utf-8")
cases = json.loads((TEST_DIR / "eval_cases_v1.json").read_text(encoding="utf-8"))
client = OpenAI(api_key=api_key, base_url=base_url)


def check_case(result, expected):
    checks = {
        "decision": result.get("decision") == expected["decision"],
        "confidence": result.get("confidence") in expected["confidence"],
        "feasibility": result.get("feasibility") in expected["feasibility"],
    }
    questions = result.get("follow_up_questions", [])
    count_rule = expected["follow_up_count"]
    checks["follow_up_count"] = (
        isinstance(questions, list)
        and count_rule["min"] <= len(questions) <= count_rule["max"]
    )
    return checks


results = []
for index, case in enumerate(cases, start=1):
    print(f"[{index}/{len(cases)}] 正在测试 {case['id']}：{case['name']}...")
    record = {"id": case["id"], "name": case["name"]}
    try:
        response = client.responses.create(
            model=model,
            instructions=prompt,
            input=case["input"],
        )
        output = json.loads(response.output_text.strip())
        checks = check_case(output, case["expected"])
        record.update(
            {
                "passed": all(checks.values()),
                "checks": checks,
                "actual": {
                    "decision": output.get("decision"),
                    "confidence": output.get("confidence"),
                    "feasibility": output.get("feasibility"),
                    "follow_up_count": len(output.get("follow_up_questions", [])),
                },
                "output": output,
            }
        )
    except Exception as exc:
        record.update(
            {
                "passed": False,
                "checks": {},
                "error": f"{type(exc).__name__}: {exc}",
            }
        )
    results.append(record)
    print("通过" if record["passed"] else "未通过")

passed = sum(record["passed"] for record in results)
total = len(results)
report = {
    "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "model": model,
    "prompt_version": "selector_json_v1",
    "case_set": "eval_cases_v1",
    "passed": passed,
    "total": total,
    "pass_rate": round(passed / total, 4) if total else 0,
    "results": results,
}

RESULT_DIR.mkdir(parents=True, exist_ok=True)
report_path = RESULT_DIR / "eval_v1_latest.json"
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"\n评测完成：{passed}/{total} 通过，通过率 {passed / total:.0%}")
print(f"完整报告：{report_path}")
if passed != total:
    raise SystemExit(1)
