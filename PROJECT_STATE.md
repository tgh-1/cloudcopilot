# CloudCopilot Project State

Last updated: 2026-07-15

## Goal

Build a deployable AI cloud-product selection assistant for internship applications. The MVP first determines whether a user needs a self-hosted server, then recommends Tencent Cloud Lighthouse or CVM, asks targeted follow-up questions, detects infeasible constraints, and cites retrieved official documentation.

Target roles:

- Tencent Cloud technical product intern
- AI product manager intern
- AI application development intern

Constraints:

- Python-based; user is unfamiliar with frontend development.
- One-week MVP schedule, roughly 10 hours available.
- Model is accessed through an OpenAI-compatible Responses API.
- API base URL and credentials stay in `.env`; never commit or display the key.

## Current Architecture

```text
User request
  -> keyword/phrase retrieval over official Tencent Cloud chunks
  -> Top 3 evidence with source metadata
  -> structured RAG agent
  -> JSON validation
  -> citation whitelist and support-text consistency checks
```

## Model Configuration

- Base URL: `https://apinebula.com/v1`
- Model ID: `gpt-5.6-sol`
- API style: OpenAI-compatible Responses API
- Secret location: `.env` only

## Implemented Components

- `agent_v1.py`: interactive natural-language terminal agent.
- `agent_json_v1.py`: structured non-RAG JSON agent.
- `agent_rag_v1.py`: structured RAG agent with citation validation.
- `retrieval.py`: reusable explainable retrieval module.
- `retrieve_v1.py`: terminal retrieval inspector.
- `build_knowledge.py`: official-document downloader, cleaner, chunker, and QA gate.
- `run_eval.py`: decision-behavior regression evaluation.
- `run_retrieval_eval.py`: retrieval Hit@1 and Hit@3 evaluation.
- `run_rag_eval.py`: repeatable RAG decision and citation regression evaluation.
- `rag_service.py`: shared RAG analysis and citation-validation service used by CLI and web.
- `app.py`: local Flask web application and JSON API.
- `templates/index.html`, `static/`: local browser interface.

## Decision Protocol

Allowed decisions:

- `lighthouse`
- `cvm`
- `undetermined`
- `not_needed`

Allowed feasibility states:

- `feasible`
- `conditional`
- `infeasible`

Important rules:

- Missing information is unknown, not equivalent to no requirement.
- Ask at most one or two questions that materially affect selection or implementation.
- Product fit and implementation feasibility are separate judgments.
- Do not force a server recommendation when hosted SaaS already solves the need.
- Do not promise zero failures or convert visits/orders directly into server specifications.
- Do not quote current prices without a real-time official price source.
- Negated requirements such as “不需要负载均衡” must not positively boost CVM retrieval.

## Knowledge Base

- Source list: `knowledge/sources_v1.json`
- Generated chunks: `knowledge/chunks_v1.json`
- Current size: 8 official sources, 48 chunks, 7752 characters.
- Allowed source domain: `cloud.tencent.com`
- Coverage: Lighthouse overview, advantages, scenarios, comparison; CVM overview and billing overview; VPC logical isolation and CVM private-network architecture.
- Static RAG supports product capabilities, scenarios, differences, and billing concepts, not live prices.

## Current Evaluation Results

Decision regression set:

- 8 scenarios currently defined, including incomplete requirements, personal blog, production ecommerce, infeasible constraints, hosted SaaS, one-day traffic spike, and live-price requests.
- Latest full run on 2026-07-13: 8/8 passed all configured decision, confidence, feasibility, and follow-up-count checks.
- This is a small regression baseline, not a general accuracy claim.

Retrieval evaluation:

- 13 self-built cases.
- Hit@1: 14/14.
- Hit@3: 14/14.
- This is a small regression baseline, not a general accuracy claim.

RAG blog test:

- Decision: Lighthouse.
- Retrieval Top 2: Lighthouse lightweight-operation/package evidence and website/blog scenario evidence.
- Final citations use only those two directly relevant official sources.
- Citation source ID, title, section, and URL are whitelist-validated.
- Citation support statements are checked against source text.

RAG production ecommerce test:

- Added `RAG-002` for the multi-server, load-balancing, independent-VPC, auto-scaling scenario.
- Result: CVM + high confidence + conditional feasibility.
- The final citations include the CVM overview evidence for elastic scaling and load balancing; a CVM network-billing source may also be used for implementation unknowns.
- After the VPC expansion, `RAG-002` must also cite official VPC logical-isolation evidence.
- No Lighthouse source is cited; missing budget and traffic remain implementation unknowns and do not block the CVM direction.
- RAG evaluation now contains 4 cases. The latest full run produced 3/4 before a synonym-check fix; the same four saved outputs rescore to 4/4 under the current rules. RAG-003 and RAG-004 were each rerun end-to-end and passed with the current code.

RAG conflicting-constraints test:

- Added `RAG-003` for complex VPC, multiple servers, no operations staff, a 50 RMB monthly budget, and an absolute zero-failure target.
- Result: CVM + high confidence + infeasible feasibility.
- Budget, missing operations capability, and the absolute reliability target are all identified as blockers.
- Citations support only VPC/CVM architecture capabilities; user-specific budget and staffing conclusions remain uncited user-fact reasoning.

## Important Issues Already Solved

- Corrected model ID from `gpt5.6Sol` to `gpt-5.6-sol`.
- Fixed `.env` file confusion and UTF-8 BOM loading issue.
- Added multiline terminal input and pause-before-exit behavior.
- Prevented “not mentioned” from becoming “not required.”
- Separated product selection from feasibility.
- Added `not_needed` for hosted SaaS scenarios.
- Prevented live-price hallucination.
- Rejected irrelevant official documents and webpage navigation noise.
- Fixed generic-word repetition overpowering exact retrieval phrases.
- Added Chinese negation-scope handling for retrieval.
- Improved citation relevance and citation consistency checks.
- Added architecture-first RAG citation rules so generic ecommerce, operations, and budget terms do not outweigh explicit multi-instance requirements.

Detailed history is in:

- `tests/issue_log.md`
- `tests/test_cases.md`
- `tests/results/`

## Current Known Limitations

- Retrieval is explainable keyword/phrase scoring, not embedding-based semantic retrieval.
- The knowledge base is intentionally small and still lacks dedicated database, cache, storage, and high-availability architecture documents.
- No real-time price integration exists yet.
- The conversational web interface is deployed to the user's Tencent Cloud Lighthouse server behind Gunicorn, Nginx, HTTPS, and Basic Auth.
- RAG evaluation has only four formal cases, so it is still a small regression baseline.
- Citation consistency is heuristic, not full natural-language entailment verification.
- The exploratory suite still lacks official-source coverage for GPU training, managed MongoDB analytics, global acceleration/compliance, and dedicated DDoS protection.

## Exact Next Step

Use the completed interview sprint pack, then refine it with the user's personal stories.

Acceptance criteria:

- Authentication, rate-limit, connection, and upstream failures have distinct safe browser messages in production; 4/4 local error-handling tests pass.
- Root `README.md` and deployment operations documentation are complete.
- The obsolete Nginx 8080 listener is absent; Gunicorn remains private on `127.0.0.1:8000`.
- Two sanitized portfolio screenshots are stored under `docs/images/` and embedded in the root README.
- GitHub repository is published at `https://github.com/tgh-1/cloudcopilot`; `.env` is ignored and was not committed.
- A technical-product-intern resume project draft and 30-second pitch are stored in `docs/resume_project.md`.
- The final interview handbook is being built incrementally in `docs/interview_prep.md`; its planned sections include self-introduction, project questions, technical/product questions, behavioral questions, interviewer questions, and a last-minute checklist.
- A complete five-file interview sprint pack is available under `interview_sprint_pack/`, including the full handbook, last-minute notes, 80-question mock set, evidence checklist, and usage guide.

## Deployment State

- Server: Tencent Cloud Lighthouse, OpenCloudOS 9.6, Python 3.11.6, about 2 GB RAM.
- Existing WordPress remains on ports 80/443.
- CloudCopilot Gunicorn: `127.0.0.1:8000`, systemd service `cloudcopilot`, enabled at boot.
- CloudCopilot public entry: `https://134.175.123.100:8443`.
- Protection: IP-matching Let's Encrypt certificate and Nginx Basic Auth.
- External verification: 8443 returns `401 Unauthorized` with `WWW-Authenticate: Basic realm="CloudCopilot"`; public 8080 times out.
- Production model calls recovered after replacing an invalid server API Key; a normal website request succeeded on 2026-07-15.
- The improved upstream-error handling was deployed and a normal website request succeeded on 2026-07-15.
- The old Nginx 8080 listener is no longer present.
- Certificate currently expires on 2026-07-18 and requires renewal through the existing panel workflow.
- Only then prepare deployment to the user's Tencent Cloud Lighthouse server.

## Resume Honesty Rules

- Do not claim final accuracy from the current small test sets.
- Report exact sample counts with metrics.
- Replace all resume placeholders only with measured results.
- Describe the provider as an OpenAI-compatible API unless official model provenance is independently verified.

## How To Resume In A New Chat

Ask Codex:

```text
请先完整读取 cloudcopilot/PROJECT_STATE.md，随后读取
cloudcopilot/tests/issue_log.md 和 cloudcopilot/tests/test_cases.md。
从 PROJECT_STATE.md 的 Exact Next Step 继续，不要重复已完成工作。
每完成一个里程碑后更新 PROJECT_STATE.md。
```
