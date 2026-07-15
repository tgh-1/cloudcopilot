import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup


PROJECT_DIR = Path(__file__).resolve().parent
KNOWLEDGE_DIR = PROJECT_DIR / "knowledge"
SOURCE_FILE = KNOWLEDGE_DIR / "sources_v1.json"
OUTPUT_FILE = KNOWLEDGE_DIR / "chunks_v1.json"

MIN_CHUNK_CHARS = 180
MAX_CHUNK_CHARS = 900


def normalize_text(text):
    text = text.replace("\xa0", " ").replace("\ufeff", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_sections(html):
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one("#doc-slate-root .tea-editable")
    if content is None:
        raise ValueError("未找到腾讯云文档正文容器 #doc-slate-root .tea-editable")

    for node in content.select("script, style, noscript, svg, button"):
        node.decompose()

    sections = []
    current_heading = "正文"
    current_parts = []

    def flush():
        nonlocal current_parts
        text = normalize_text("\n".join(current_parts))
        if text:
            sections.append((current_heading, text))
        current_parts = []

    for node in content.find_all(recursive=False):
        heading_node = node.find(["h1", "h2", "h3", "h4"])
        text = normalize_text(node.get_text(" ", strip=True))
        if not text:
            continue
        if heading_node is not None:
            flush()
            current_heading = normalize_text(heading_node.get_text(" ", strip=True))
        else:
            current_parts.append(text)
    flush()
    return sections


def split_section(heading, text):
    paragraphs = [part.strip() for part in text.split("\n") if part.strip()]
    chunks = []
    buffer = []
    length = 0

    for paragraph in paragraphs:
        if buffer and length + len(paragraph) + 1 > MAX_CHUNK_CHARS:
            chunks.append((heading, "\n".join(buffer)))
            buffer = []
            length = 0
        buffer.append(paragraph)
        length += len(paragraph) + 1

    if buffer:
        tail = "\n".join(buffer)
        if chunks and len(tail) < MIN_CHUNK_CHARS:
            old_heading, old_text = chunks[-1]
            chunks[-1] = (old_heading, f"{old_text}\n{tail}")
        else:
            chunks.append((heading, tail))
    return chunks


source_data = json.loads(SOURCE_FILE.read_text(encoding="utf-8"))
allowed_domains = set(source_data["allowed_domains"])
session = requests.Session()
session.headers["User-Agent"] = "CloudCopilot-RAG-Builder/1.0"

all_chunks = []
source_stats = []

for source in source_data["sources"]:
    domain = urlparse(source["url"]).hostname
    if domain not in allowed_domains:
        raise ValueError(f"来源域名不在允许列表中：{source['url']}")

    print(f"抓取：{source['title']}")
    response = session.get(source["url"], timeout=30)
    response.raise_for_status()
    response.encoding = response.apparent_encoding

    page_title = BeautifulSoup(response.text, "html.parser").title
    page_title = page_title.get_text(" ", strip=True) if page_title else ""
    expected_keyword = source.get("title_keyword")
    if not expected_keyword:
        expected_keyword = (
            "轻量应用服务器"
            if source["product"] in {"lighthouse", "comparison"}
            else "云服务器"
        )
    if expected_keyword not in page_title:
        raise ValueError(f"页面标题与产品不匹配：{source['url']} -> {page_title}")

    sections = extract_sections(response.text)
    raw_chunks = []
    for heading, text in sections:
        raw_chunks.extend(split_section(heading, text))

    source_chunks = []
    for chunk_index, (chunk_heading, chunk_text) in enumerate(raw_chunks, start=1):
        chunk_id = f"{source['id']}::{chunk_index:03d}"
        source_chunks.append(
            {
                "chunk_id": chunk_id,
                "source_id": source["id"],
                "product": source["product"],
                "title": source["title"],
                "section": chunk_heading,
                "text": chunk_text,
                "url": source["url"],
                "verified_at": source["verified_at"],
                "content_hash": hashlib.sha256(chunk_text.encode("utf-8")).hexdigest(),
            }
        )

    if not source_chunks:
        raise ValueError(f"正文为空：{source['url']}")
    total_characters = sum(len(chunk["text"]) for chunk in source_chunks)
    if total_characters < 300:
        raise ValueError(f"正文字符过少，疑似提取失败：{source['url']} -> {total_characters}")
    noise_terms = ("微信扫一扫", "新浪微博", "链接复制成功", "本页目录")
    if any(term in chunk["text"] for chunk in source_chunks for term in noise_terms):
        raise ValueError(f"正文包含网页导航或分享噪声：{source['url']}")
    all_chunks.extend(source_chunks)
    source_stats.append(
        {
            "source_id": source["id"],
            "title": source["title"],
            "chunks": len(source_chunks),
            "characters": total_characters,
        }
    )

output = {
    "version": "v1",
    "built_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "source_count": len(source_data["sources"]),
    "chunk_count": len(all_chunks),
    "source_stats": source_stats,
    "chunks": all_chunks,
}
OUTPUT_FILE.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"\n完成：{len(source_data['sources'])} 个来源，{len(all_chunks)} 个片段")
print(f"输出：{OUTPUT_FILE}")
