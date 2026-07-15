import json
import math
import re
from collections import Counter
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
CHUNK_FILE = PROJECT_DIR / "knowledge" / "chunks_v1.json"

STOPWORDS = {
    "我", "的", "了", "是", "想", "要", "在", "和", "与", "用", "使用",
    "一个", "什么", "怎么", "如何", "适合", "应该", "选择", "还是", "独立",
    "需要", "正式", "当前",
}

DOMAIN_TERMS = [
    "轻量应用服务器", "Lighthouse", "云服务器", "CVM", "个人博客", "博客",
    "个人网站", "网站", "Web 应用", "小程序", "电商", "开发测试", "学习环境",
    "运维", "镜像", "套餐", "计费", "预算", "多实例", "负载均衡", "VPC",
    "私有网络", "逻辑隔离", "子网", "路由表", "内网互访", "弹性伸缩",
    "高可用", "带宽", "流量", "存储", "自定义配置",
    "应用镜像", "一键部署", "网站搭建", "计费清晰简单", "套餐式售卖",
    "费用组成", "秒杀", "高并发", "qps",
]

SYNONYMS = {
    "个人博客": ["博客", "个人网站", "网站搭建"],
    "博客": ["个人博客", "个人网站", "网站搭建"],
    "不会运维": ["运维", "简单易用", "可视化管理", "轻运维"],
    "运维": ["简单易用", "可视化管理", "轻运维"],
    "便宜": ["预算", "计费", "套餐", "性价比", "成本"],
    "预算": ["计费", "套餐", "性价比", "成本"],
    "复杂网络": ["VPC", "网络", "安全组"],
    "独立vpc": ["VPC", "私有网络", "逻辑隔离", "子网", "路由表"],
    "独立 vpc": ["VPC", "私有网络", "逻辑隔离", "子网", "路由表"],
    "复杂vpc": ["VPC", "私有网络", "逻辑隔离", "子网", "路由表"],
    "复杂 vpc": ["VPC", "私有网络", "逻辑隔离", "子网", "路由表"],
    "多台服务器": ["CVM", "多实例", "云服务器实例", "内网互访", "负载均衡"],
    "内网互访": ["私有网络", "云服务器实例", "负载均衡"],
    "自动扩容": ["弹性伸缩", "扩容"],
    "流量峰值": ["弹性伸缩", "按量计费", "增加或减少服务器集群数量"],
    "活动只持续一天": ["弹性伸缩", "按量计费", "增加或减少服务器集群数量"],
    "只持续一天": ["弹性伸缩", "按量计费", "增加或减少服务器集群数量"],
    "临时扩容": ["弹性伸缩", "按量计费", "增加或减少服务器集群数量"],
    "复杂生产": ["CVM", "可扩展", "自定义配置", "负载均衡", "弹性伸缩"],
    "生产环境": ["CVM", "可扩展", "自定义配置"],
    "生产业务": ["CVM", "可扩展", "自定义配置"],
    "企业生产": ["CVM", "可扩展", "自定义配置"],
    "多实例架构": ["CVM", "多个云服务器实例", "负载均衡", "弹性伸缩"],
    "秒杀": ["CVM", "负载均衡", "弹性伸缩", "多个云服务器实例", "可扩展"],
    "高并发": ["CVM", "负载均衡", "弹性伸缩", "多个云服务器实例", "可扩展"],
    "5万": ["CVM", "负载均衡", "弹性伸缩", "多个云服务器实例", "可扩展"],
    "qps": ["CVM", "负载均衡", "弹性伸缩", "多个云服务器实例", "可扩展"],
    "费用": ["计费", "计费概述", "费用组成"],
    "费用组成": ["计费概述", "计费模式", "实例", "云硬盘", "网络带宽", "镜像"],
    "套餐计费": ["套餐式售卖", "计费清晰简单", "轻投入", "性价比"],
    "简单清晰": ["计费清晰简单", "套餐式售卖", "轻投入"],
    "应用镜像": ["应用镜像", "应用模板", "一键部署", "秒级启动应用"],
    "一键部署": ["应用镜像", "应用模板", "秒级启动应用"],
    "wordpress": ["网站搭建", "应用模板", "一键部署", "博客"],
    "快速搭建": ["网站搭建", "一键部署", "秒级启动应用"],
}


def normalize(text):
    return re.sub(r"\s+", " ", text).strip().lower()


def extract_terms(query):
    query_lower = normalize(query)
    terms = []
    for term in DOMAIN_TERMS:
        if term.lower() in query_lower:
            terms.append(term.lower())
    for token in re.findall(r"[a-zA-Z][a-zA-Z0-9.-]*|[\u4e00-\u9fff]{2,}", query):
        token = token.lower()
        if token not in STOPWORDS and 2 <= len(token) <= 6:
            terms.append(token)
    expanded = list(terms)
    for key, values in SYNONYMS.items():
        if key.lower() in query_lower:
            expanded.extend(value.lower() for value in values)
    return list(dict.fromkeys(expanded))


def negated_terms(query, terms):
    query_lower = normalize(query)
    negated = set()
    negative_segments = re.findall(
        r"(?:不需要|无需|不要|没有|不涉及|不使用)([^。！？；;]*)",
        query_lower,
    )
    for term in terms:
        term_lower = normalize(term)
        if any(term_lower in segment for segment in negative_segments):
            negated.add(term)
            continue
        start = 0
        while True:
            index = query_lower.find(term_lower, start)
            if index < 0:
                break
            prefix = query_lower[max(0, index - 5):index]
            if re.search(r"(?:不需要|无需|不要|没有|不涉及|不使用)$", prefix):
                negated.add(term)
            start = index + len(term_lower)
    return negated


def count_term(text, term):
    return normalize(text).count(normalize(term))


def term_weight(term):
    chinese_chars = len(re.findall(r"[\u4e00-\u9fff]", term))
    return 1.6 if chinese_chars >= 4 else 1.0


def load_chunks():
    return json.loads(CHUNK_FILE.read_text(encoding="utf-8"))["chunks"]


def retrieve(query, top_k=5, chunks=None, diversify=False, min_relative_score=0.0):
    chunks = chunks or load_chunks()
    terms = extract_terms(query)
    negative_terms = negated_terms(query, terms)
    document_frequency = Counter()
    for term in terms:
        document_frequency[term] = sum(
            count_term(f"{chunk['title']} {chunk['section']} {chunk['text']}", term) > 0
            for chunk in chunks
        )
    terms = [term for term in terms if document_frequency[term] > 0]

    ranked = []
    for chunk in chunks:
        title_section = f"{chunk['title']} {chunk['section']}"
        score = 0.0
        reasons = []
        for term in terms:
            body_hits = count_term(chunk["text"], term)
            heading_hits = count_term(title_section, term)
            if not body_hits and not heading_hits:
                continue
            idf = math.log((len(chunks) + 1) / (document_frequency[term] + 1)) + 1
            # Repeated generic words should not overpower one exact, descriptive phrase.
            saturated_body_hits = 1 + math.log(body_hits) if body_hits else 0
            saturated_heading_hits = 1 + math.log(heading_hits) if heading_hits else 0
            contribution = (
                idf
                * (saturated_body_hits + saturated_heading_hits * 2.5)
                * term_weight(term)
            )
            if term in negative_terms:
                contribution *= 0.15
            score += contribution
            reasons.append({
                "term": term,
                "heading_hits": heading_hits,
                "body_hits": body_hits,
                "score": round(contribution, 3),
            })
        if score > 0:
            ranked.append({
                "score": round(score, 3),
                "chunk": chunk,
                "reasons": sorted(reasons, key=lambda item: item["score"], reverse=True),
            })

    ranked.sort(key=lambda item: item["score"], reverse=True)
    if ranked and min_relative_score > 0:
        minimum_score = ranked[0]["score"] * min_relative_score
        ranked = [item for item in ranked if item["score"] >= minimum_score]

    if diversify:
        selected = []
        seen_source_ids = set()
        for item in ranked:
            source_id = item["chunk"]["source_id"]
            if source_id in seen_source_ids:
                continue
            selected.append(item)
            seen_source_ids.add(source_id)
            if len(selected) == top_k:
                break
        results = selected
    else:
        results = ranked[:top_k]

    return {
        "query": query,
        "terms": terms,
        "negated_terms": sorted(negative_terms),
        "candidate_count": len(ranked),
        "results": results,
    }
