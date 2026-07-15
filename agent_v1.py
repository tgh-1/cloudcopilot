import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")

api_key = os.getenv("APINEBULA_API_KEY")
base_url = os.getenv("APINEBULA_BASE_URL", "https://apinebula.com/v1")
model = os.getenv("APINEBULA_MODEL", "gpt-5.6-sol")

if not api_key:
    raise SystemExit("未找到 API Key，请检查 .env 文件。")

prompt = (PROJECT_DIR / "prompts" / "selector_v1.txt").read_text(encoding="utf-8")
user_message = " ".join(sys.argv[1:]).strip()
interactive_mode = not user_message
if not user_message:
    print("请描述你的项目需求（可以输入多行，完成后单独输入 END）：")
    lines = []
    while True:
        line = input("> ")
        if line.strip().upper() == "END":
            break
        lines.append(line)
    user_message = "\n".join(lines).strip()
if not user_message:
    raise SystemExit("需求不能为空。")

client = OpenAI(api_key=api_key, base_url=base_url)
response = client.responses.create(
    model=model,
    instructions=prompt,
    input=user_message,
)

print("\n--- CloudCopilot 建议 ---\n")
print(response.output_text)

if interactive_mode:
    input("\n按回车键退出...")
