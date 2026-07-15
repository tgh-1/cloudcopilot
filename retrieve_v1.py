import sys

from retrieval import retrieve


query = " ".join(sys.argv[1:]).strip()
if not query:
    query = input("请输入要检索的问题：\n> ").strip()
if not query:
    raise SystemExit("问题不能为空。")

retrieval = retrieve(query, top_k=5)
results = retrieval["results"]

print(f"\n查询：{query}")
print(f"识别关键词：{', '.join(retrieval['terms']) if retrieval['terms'] else '无'}")
if retrieval["negated_terms"]:
    print(f"否定需求：{', '.join(retrieval['negated_terms'])}")
print(
    f"候选片段：{retrieval['candidate_count']} 个（显示 Top {len(results)}）\n"
)

for index, item in enumerate(results, start=1):
    chunk = item["chunk"]
    reason_text = ", ".join(
        f"{reason['term']}({reason['score']})" for reason in item["reasons"][:5]
    )
    print(f"[{index}] {chunk['title']} / {chunk['section']}")
    print(f"得分：{item['score']:.3f}；命中原因：{reason_text}")
    print(f"正文：{chunk['text'][:260]}")
    print(f"来源：{chunk['url']}\n")
