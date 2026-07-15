# CloudCopilot

CloudCopilot 是一个面向云计算初学者的腾讯云产品选型 Agent。它通过多轮对话收集业务规模、预算、运维能力和架构约束，在 Lighthouse、CVM、暂不确定和无需自建服务器之间给出结构化建议，并引用腾讯云官方资料说明依据。

## 在线演示

- 地址：`https://134.175.123.100:8443`
- 当前为作品集演示环境，使用 Basic Auth 控制访问。
- 浏览器可能提示 IP 证书相关风险；证书由服务器现有面板流程维护。

## 产品截图

### 聊天式选型

下面的秒杀案例展示了 Agent 如何从 5 万峰值 QPS、低延迟、不丢单和强一致目标中识别高并发生产场景，给出 CVM 多实例集群方向，并继续追问影响容量规划的关键数据。

![CloudCopilot 聊天式选型界面](docs/images/cloudcopilot-chat.png)

### 完整分析报告

展示模式会展开产品结论、核心依据、风险边界、待确认信息、阻塞条件、最低调整建议与腾讯云官方引用，便于评审和作品集截图。

[查看完整分析报告大图](docs/images/cloudcopilot-report.png)

![CloudCopilot 完整分析报告](docs/images/cloudcopilot-report.png)

## 核心能力

- 区分“产品是否适合”和“方案当前是否可执行”。
- 每轮只追问 1 至 2 个最关键问题，支持连续补充信息。
- 支持一键进入展示模式，展开完整对话和结构化报告。
- 识别托管 SaaS、短期流量峰值、冲突约束和实时价格等边界。
- 使用腾讯云官方资料 RAG，并校验引用来源与支持陈述。
- 对认证失败、限流、连接超时和上游异常返回不同的安全提示。

## 工作流程

```text
用户多轮需求
  -> 可解释关键词/短语检索
  -> 腾讯云官方资料 Top-K
  -> OpenAI 兼容 Responses API
  -> 结构化 JSON 校验
  -> 引用白名单与支持陈述一致性校验
  -> 聊天回答 + 结构化选型报告
```

## 技术栈

- Python、Flask、Gunicorn
- HTML、CSS、JavaScript
- OpenAI 兼容 Responses API
- Nginx、systemd、腾讯云 Lighthouse
- 腾讯云官方文档静态知识库

## 已验证结果

- 知识库：8 个腾讯云官方来源，48 个知识片段。
- 检索回归：15 个自建案例，Hit@1 15/15，Hit@3 15/15。
- 决策评测：当前定义 9 个案例；保存的完整基线为 8/8，新增秒杀案例另行验证通过。
- RAG 评测：当前定义 5 个案例，覆盖个人博客、复杂生产架构、冲突约束、一天活动峰值和大型秒杀，并保留批量或单项复测记录。
- 异常处理：4 组接口测试覆盖认证、限流、连接/超时和上游状态错误。

以上均为小规模自建回归集结果，用于防止版本退化，不代表通用准确率。

## 项目结构

```text
app.py                     Flask 网页与 JSON API
rag_service.py             多轮分析、模型调用与引用校验
retrieval.py               可解释检索模块
build_knowledge.py         官方资料抓取、清洗与切片
prompts/                   结构化选型提示词
knowledge/                 来源清单和知识片段
tests/                     案例、问题复盘和评测结果
deploy/                    systemd、Nginx 与运维说明
```

## 本地运行

复制 `.env.example` 为 `.env`，填写自己的 OpenAI 兼容 API Key。真实密钥不得提交到 GitHub。

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python app.py
```

访问 `http://127.0.0.1:8000`。

## 当前边界

- 暂未接入腾讯云实时价格，因此不会凭记忆给出精确报价。
- 知识库暂未完整覆盖数据库、缓存、GPU、全球加速和专用 DDoS 防护。
- 引用一致性采用规则校验，不等同于完整的自然语言蕴含判断。
- 当前线上环境是低流量作品集 Demo，不代表高负载生产架构。

## 安全说明

- API Key 仅保存在 `.env`，不会发送到浏览器。
- `.env` 不进入部署包和版本库。
- 网页只返回经过整理的错误提示，详细上游异常保留在服务器日志中。
