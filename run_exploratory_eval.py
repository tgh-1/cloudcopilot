import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import requests


PROJECT_DIR = Path(__file__).resolve().parent
TEST_DIR = PROJECT_DIR / "tests"
RESULT_DIR = TEST_DIR / "results"
ENDPOINT = "http://127.0.0.1:8000/api/analyze"


def analyze(messages):
    response = requests.post(ENDPOINT, json={"messages": messages}, timeout=120)
    data = response.json()
    if response.status_code != 200:
        raise RuntimeError(data.get("error", f"HTTP {response.status_code}"))
    return data


def run_case(case):
    data = analyze([{"role": "user", "content": case["input"]}])
    answer = data["answer"]
    return {
        "id": case["id"],
        "name": case["name"],
        "input": case["input"],
        "decision": answer["decision"],
        "confidence": answer["confidence"],
        "feasibility": answer["feasibility"],
        "decision_label": answer["decision_label"],
        "known_facts": answer["known_facts"],
        "unknowns": answer["unknowns"],
        "questions": answer["follow_up_questions"],
        "reasoning": answer["reasoning"],
        "risks": answer["risks"],
        "citation_sources": [
            citation["source_id"] for citation in answer["citations"]
        ],
        "full_output": data,
    }


cases = json.loads((TEST_DIR / "exploratory_cases_v1.json").read_text(encoding="utf-8"))
order = {case["id"]: index for index, case in enumerate(cases)}
results = []

with ThreadPoolExecutor(max_workers=3) as executor:
    futures = {executor.submit(run_case, case): case for case in cases}
    for future in as_completed(futures):
        case = futures[future]
        try:
            result = future.result()
            print(
                f"{case['id']}: {result['decision']} / "
                f"{result['feasibility']} / questions={len(result['questions'])}"
            )
        except Exception as exc:
            result = {
                "id": case["id"],
                "name": case["name"],
                "input": case["input"],
                "error": f"{type(exc).__name__}: {exc}",
            }
            print(f"{case['id']}: ERROR")
        results.append(result)

results.sort(key=lambda result: order[result["id"]])

# Test an uninformative one-character follow-up against the fuzzy case.
fuzzy = next(result for result in results if result["id"] == "FUZZY" and "error" not in result)
first_answer = fuzzy["full_output"]["answer"]
assistant_context = "\n".join(
    [
        first_answer["decision_label"],
        first_answer["feasibility_reason"],
        "需要用户继续回答：" + "；".join(first_answer["follow_up_questions"]),
    ]
)
short_follow_up = analyze(
    [
        {"role": "user", "content": fuzzy["input"]},
        {"role": "assistant", "content": assistant_context},
        {"role": "user", "content": "好"},
    ]
)

report = {
    "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "results": results,
    "short_follow_up": {
        "input": "好",
        "no_new_information": short_follow_up.get("no_new_information", False),
        "message": short_follow_up.get("message", ""),
        "full_output": short_follow_up,
    },
}

RESULT_DIR.mkdir(parents=True, exist_ok=True)
path = RESULT_DIR / "exploratory_boundary_latest.json"
path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"REPORT: {path}")
