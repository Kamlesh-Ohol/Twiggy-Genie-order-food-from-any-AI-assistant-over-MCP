import os
import httpx
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL")

print("API key loaded:", bool(key))
print("Model:", model)

url = (
    "https://generativelanguage.googleapis.com/"
    f"v1beta/models/{model}:generateContent"
)

response = httpx.post(
    url,
    headers={"x-goog-api-key": key},
    json={
        "contents": [
            {
                "parts": [{"text": "Say hello"}]
            }
        ]
    },
    timeout=30
)

print("Status:", response.status_code)
print("Response:", response.text)
print("Retry After:", response.headers.get("Retry-After"))