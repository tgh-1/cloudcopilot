import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from retrieval import retrieve


PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")

REQUIRED_FIELDS = {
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

ACKNOWLEDGEMENTS = {
    "好",
    "好的",
    "嗯",
    "恩",
    "可以",
    "行",
    "知道了",
    "ok",
    "okay",
}


class RagServiceError(RuntimeError):
    pass


def _text_bigrams(text):
    compact = re.sub(r"[^a-z0-9\u4e00-\u9fff]", "", text.lower())
    return {compact[index:index + 2] for index in range(len(compact) - 1)}


def _validate_citations(result, allowed_citations):
    citations = result.get("citations")
    if not isinstance(citations, list):
        raise RagServiceError("模型返回的 citations 不是数组。")

    for citation in citations:
        key = (
            citation.get("source_id"),
            citation.get("section"),
            citation.get("url"),
        )
        if key not in allowed_citations:
            raise RagServiceError("模型返回了本次未检索到或被篡改的引用。")

        expected = allowed_citations[key]
        if citation.get("title") != expected["title"]:
            raise RagServiceError("引用标题与腾讯云原始资料不一致。")

        supports = citation.get("supports")
        if not isinstance(supports, list) or not supports:
            raise RagServiceError("引用缺少具体支持结论。")

        source_text = (
            f"{expected['title']} {expected['section']} {expected['text']}".lower()
        )
        source_bigrams = _text_bigrams(source_text)

        for claim in supports:
            if not isinstance(claim, str) or not claim.strip():
                raise RagServiceError("引用支持结论包含无效内容。")

            claim_bigrams = _text_bigrams(claim)
            overlap = claim_bigrams & source_bigrams
            overlap_ratio = len(overlap) / len(claim_bigrams) if claim_bigrams else 1
            claim_entities = set(
                re.findall(r"lighthouse|cvm|[\u4e00-\u9fff]{2,6}", claim.lower())
            )
            entity_matches = {
                entity for entity in claim_entities if entity in source_text
            }
            entity_ratio = (
                len(entity_matches) / len(claim_entities) if claim_entities else 1
            )
            if overlap_ratio < 0.35 and entity_ratio < 0.6:
                raise RagServiceError("引用支持结论与腾讯云原文一致性过低。")


def analyze_conversation(messages):
    if not isinstance(messages, list) or not messages:
        raise RagServiceError("请先描述你的项目需求。")

    clean_messages = []
    for message in messages[-12:]:
        if not isinstance(message, dict):
            continue
        role = message.get("role")
        content = str(message.get("content", "")).strip()
        if role not in {"user", "assistant"} or not content:
            continue
        clean_messages.append({"role": role, "content": content[:4000]})

    if not clean_messages or clean_messages[-1]["role"] != "user":
        raise RagServiceError("请补充一条新的需求信息。")

    last_user_message = clean_messages[-1]["content"].strip().lower().rstrip("。！!？?")
    if len(clean_messages) > 1 and last_user_message in ACKNOWLEDGEMENTS:
        return {
            "no_new_information": True,
            "message": "这条回复还没有提供新的选型信息。请直接回答上一轮任意一个问题，我会继续更新分析报告。",
        }

    total_length = sum(len(message["content"]) for message in clean_messages)
    if total_length > 12000:
        raise RagServiceError("当前对话过长，请开始一个新会话并简要概括已有需求。")

    user_query = "\n".join(
        message["content"] for message in clean_messages if message["role"] == "user"
    )

    api_key = os.getenv("APINEBULA_API_KEY")
    if not api_key:
        raise RagServiceError("服务端未配置 API Key，请检查 .env 文件。")

    base_url = os.getenv("APINEBULA_BASE_URL", "https://apinebula.com/v1")
    model = os.getenv("APINEBULA_MODEL", "gpt-5.6-sol")
    retrieval = retrieve(
        user_query,
        top_k=3,
        diversify=True,
        min_relative_score=0.6,
    )

    retrieved_sources = []
    allowed_citations = {}
    for item in retrieval["results"]:
        chunk = item["chunk"]
        source = {
            "source_id": chunk["source_id"],
            "title": chunk["title"],
            "section": chunk["section"],
            "url": chunk["url"],
            "text": chunk["text"],
        }
        retrieved_sources.append(source)
        allowed_citations[
            (source["source_id"], source["section"], source["url"])
        ] = source

    prompt = (PROJECT_DIR / "prompts" / "selector_rag_v1.txt").read_text(
        encoding="utf-8"
    )
    model_input = json.dumps(
        {"CONVERSATION": clean_messages, "RETRIEVED_SOURCES": retrieved_sources},
        ensure_ascii=False,
        indent=2,
    )

    client = OpenAI(api_key=api_key, base_url=base_url)
    response = client.responses.create(
        model=model,
        instructions=prompt,
        input=model_input,
    )

    try:
        result = json.loads(response.output_text.strip())
    except json.JSONDecodeError as exc:
        raise RagServiceError("模型没有返回合法的结构化结果，请稍后重试。") from exc

    missing = sorted(REQUIRED_FIELDS - result.keys())
    if missing:
        raise RagServiceError(f"模型结果缺少字段：{', '.join(missing)}")

    _validate_citations(result, allowed_citations)
    return {
        "retrieval": {
            "terms": retrieval["terms"],
            "sources": retrieved_sources,
        },
        "answer": result,
    }


def analyze_request(user_message):
    return analyze_conversation([{"role": "user", "content": user_message}])
