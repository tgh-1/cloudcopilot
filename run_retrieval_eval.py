import json
from datetime import datetime
from pathlib import Path

from retrieval import load_chunks, retrieve


PROJECT_DIR = Path(__file__).resolve().parent
TEST_DIR = PROJECT_DIR / "tests"
RESULT_DIR = TEST_DIR / "results"

cases = json.loads((TEST_DIR / "retrieval_cases_v1.json").read_text(encoding="utf-8"))
chunks = load_chunks()
records = []

for case in cases:
    output = retrieve(case["query"], top_k=3, chunks=chunks)
    actual = [item["chunk"]["source_id"] for item in output["results"]]
    expected = set(case["expected_source_ids"])
    hit_at_1 = bool(actual and actual[0] in expected)
    hit_at_3 = any(source_id in expected for source_id in actual[:3])
    records.append({
        "id": case["id"],
        "query": case["query"],
        "expected_source_ids": case["expected_source_ids"],
        "actual_top3_source_ids": actual,
        "hit_at_1": hit_at_1,
        "hit_at_3": hit_at_3,
        "top3": [
            {
                "source_id": item["chunk"]["source_id"],
                "section": item["chunk"]["section"],
                "score": item["score"],
            }
            for item in output["results"]
        ],
    })
    print(f"{case['id']}: Hit@1={'通过' if hit_at_1 else '失败'}, Hit@3={'通过' if hit_at_3 else '失败'}")

total = len(records)
hit1_count = sum(record["hit_at_1"] for record in records)
hit3_count = sum(record["hit_at_3"] for record in records)
report = {
    "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "case_count": total,
    "hit_at_1": round(hit1_count / total, 4),
    "hit_at_3": round(hit3_count / total, 4),
    "records": records,
}

RESULT_DIR.mkdir(parents=True, exist_ok=True)
path = RESULT_DIR / "retrieval_eval_v1_latest.json"
path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"\n检索评测：Hit@1 {hit1_count}/{total} ({hit1_count / total:.0%})")
print(f"检索评测：Hit@3 {hit3_count}/{total} ({hit3_count / total:.0%})")
print(f"完整报告：{path}")
