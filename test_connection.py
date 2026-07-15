import os

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

api_key = os.getenv("APINEBULA_API_KEY")
base_url = os.getenv("APINEBULA_BASE_URL", "https://apinebula.com/v1")
model = os.getenv("APINEBULA_MODEL", "gpt-5.6-sol")

if not api_key or api_key == "在这里填写你的API_Key":
    raise SystemExit("未找到 API Key：请将 .env.example 复制为 .env，并填写 APINEBULA_API_KEY。")

client = OpenAI(api_key=api_key, base_url=base_url)

try:
    response = client.responses.create(
        model=model,
        input="请只回复：CloudCopilot API 连接成功",
    )
    print("调用成功")
    print("模型：", model)
    print("回复：", response.output_text)
except Exception as exc:
    print("调用失败")
    print(f"错误类型：{type(exc).__name__}")
    print(f"错误信息：{exc}")
    raise SystemExit(1) from exc
