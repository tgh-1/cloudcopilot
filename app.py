from flask import Flask, jsonify, render_template, request
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    RateLimitError,
)

from rag_service import RagServiceError, analyze_conversation


app = Flask(__name__)


ERROR_MESSAGES = {
    "authentication": "AI 服务认证失败，管理员需要更新 API Key。",
    "rate_limit": "AI 服务当前请求较多或额度受限，请稍后再试。",
    "connection": "暂时无法连接 AI 服务，请稍后再试。",
    "upstream": "AI 服务暂时异常，请稍后再试。",
    "unexpected": "服务暂时不可用，请稍后重试。",
}


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/api/analyze")
def analyze():
    payload = request.get_json(silent=True) or {}
    messages = payload.get("messages")
    if messages is None:
        requirement = payload.get("requirement", "")
        messages = [{"role": "user", "content": requirement}]
    try:
        result = analyze_conversation(messages)
        return jsonify(result)
    except RagServiceError as exc:
        return jsonify({"error": str(exc)}), 400
    except AuthenticationError:
        app.logger.exception("Upstream API authentication failed")
        return jsonify({"error": ERROR_MESSAGES["authentication"]}), 503
    except RateLimitError:
        app.logger.warning("Upstream API rate limit or quota reached", exc_info=True)
        return jsonify({"error": ERROR_MESSAGES["rate_limit"]}), 429
    except (APITimeoutError, APIConnectionError):
        app.logger.warning("Upstream API connection failed", exc_info=True)
        return jsonify({"error": ERROR_MESSAGES["connection"]}), 503
    except APIStatusError:
        app.logger.exception("Upstream API returned an unexpected status")
        return jsonify({"error": ERROR_MESSAGES["upstream"]}), 502
    except Exception:
        app.logger.exception("Unexpected analyze error")
        return jsonify({"error": ERROR_MESSAGES["unexpected"]}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=False)
