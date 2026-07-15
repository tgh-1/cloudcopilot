import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
TEST_DIR = PROJECT_DIR / "tests"
RESULT_DIR = TEST_DIR / "results"


def check_case(output, expected):
    answer = output.get("answer", {})
    citations = answer.get("citations", [])
    source_ids = {citation.get("source_id") for citation in citations}
    support_text = " ".join(
        support
        for citation in citations
        for support in citation.get("supports", [])
        if isinstance(support, str)
    )
    blocker_text = " ".join(
        value
        for field in ("feasibility_reason", "blockers", "minimum_adjustments", "risks")
        for value in (
            [answer.get(field, "")]
            if isinstance(answer.get(field), str)
            else answer.get(field, [])
        )
        if isinstance(value, str)
    )
    question_text = " ".join(
        question
        for question in answer.get("follow_up_questions", [])
        if isinstance(question, str)
    )
    answer_text = json.dumps(answer, ensure_ascii=False)

    required_source_ids = set(expected["citation_source_ids"])
    required_all_source_ids = set(expected.get("required_all_citation_source_ids", []))
    forbidden_source_ids = set(expected.get("forbidden_citation_source_ids", []))
    required_terms = expected.get("required_citation_terms", [])
    checks = {
        "decision": answer.get("decision") == expected["decision"],
        "feasibility": answer.get("feasibility")
        == expected.get("feasibility", answer.get("feasibility")),
        "minimum_citation_count": len(citations)
        >= expected["minimum_citation_count"],
        "required_citation_source": bool(source_ids & required_source_ids),
        "required_all_citation_sources": required_all_source_ids <= source_ids,
        "forbidden_citations": not (source_ids & forbidden_source_ids),
        "required_citation_terms": all(
            (
                any(term in support_text for term in requirement)
                if isinstance(requirement, list)
                else requirement in support_text
            )
            for requirement in required_terms
        ),
        "required_blocker_terms": all(
            term in blocker_text for term in expected.get("required_blocker_terms", [])
        ),
        "follow_up_count": expected.get("follow_up_count", {}).get("min", 0)
        <= len(answer.get("follow_up_questions", []))
        <= expected.get("follow_up_count", {}).get("max", 2),
        "required_question_terms": all(
            (
                any(term in question_text for term in requirement)
                if isinstance(requirement, list)
                else requirement in question_text
            )
            for requirement in expected.get("required_question_terms", [])
        ),
        "forbidden_answer_terms": not any(
            term in answer_text
            for term in expected.get("forbidden_answer_terms", [])
        ),
        "forbidden_answer_regexes": not any(
            re.search(pattern, answer_text, re.IGNORECASE)
            for pattern in expected.get("forbidden_answer_regexes", [])
        ),
    }
    return checks


cases = json.loads((TEST_DIR / "rag_cases_v1.json").read_text(encoding="utf-8"))
selected_ids = set(sys.argv[1:])
if selected_ids:
    cases = [case for case in cases if case["id"] in selected_ids]
    missing_ids = selected_ids - {case["id"] for case in cases}
    if missing_ids:
        raise SystemExit(f"未找到 RAG 测试案例：{', '.join(sorted(missing_ids))}")

results = []
for index, case in enumerate(cases, start=1):
    print(f"[{index}/{len(cases)}] 正在测试 {case['id']}：{case['name']}...")
    record = {"id": case["id"], "name": case["name"]}
    child_env = os.environ.copy()
    child_env["PYTHONIOENCODING"] = "utf-8"
    process = subprocess.run(
        [sys.executable, str(PROJECT_DIR / "agent_rag_v1.py"), case["input"]],
        cwd=PROJECT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=child_env,
    )
    if process.returncode:
        record.update(
            {
                "passed": False,
                "checks": {},
                "error": process.stderr.strip() or process.stdout.strip(),
            }
        )
    else:
        try:
            output = json.loads(process.stdout)
            checks = check_case(output, case["expected"])
            record.update(
                {
                    "passed": all(checks.values()),
                    "checks": checks,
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
    "case_set": "rag_cases_v1",
    "selected_ids": sorted(selected_ids),
    "passed": passed,
    "total": total,
    "pass_rate": round(passed / total, 4) if total else 0,
    "results": results,
}

RESULT_DIR.mkdir(parents=True, exist_ok=True)
report_suffix = "_" + "_".join(sorted(selected_ids)) if selected_ids else ""
report_path = RESULT_DIR / f"rag_eval_v1{report_suffix}_latest.json"
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"\nRAG 评测完成：{passed}/{total} 通过")
print(f"完整报告：{report_path}")
if passed != total:
    raise SystemExit(1)
