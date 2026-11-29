import os
import httpx
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("LLM_API_KEY")
model = os.getenv("LLM_MODEL")
base_url = os.getenv("LLM_BASE_URL").rstrip("/")

response = httpx.post(
    f"{base_url}/chat/completions",
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    },
    json={
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "You are an AI interview coach."
            },
            {
                "role": "user",
                "content": (
                    "Generate three interview questions "
                    "for a Data Analyst position that "
                    "requires Python and SQL."
                )
            }
        ],
        "temperature": 0.3
    },
    timeout=60
)

response.raise_for_status()

result = response.json()

print(result["choices"][0]["message"]["content"])