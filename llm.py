import time
import json
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

PROMPT = """You are a document classifier. Analyze the text below and return ONLY valid JSON — no markdown, no explanation.

Return exactly this shape:
{{
  "document_type": "invoice | contract | receipt | report | other",
  "confidence": 0.0 to 1.0,
  "document_date": "YYYY-MM-DD or null",
  "total_amount": number or null,
  "counterparty": "string or null"
}}

Document text:
{text}"""

def classify_document(text: str) -> dict:
    start = time.time()

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": PROMPT.format(text=text[:4000])}],
        temperature=0.1
    )

    elapsed_ms = int((time.time() - start) * 1000)
    raw = response.choices[0].message.content.strip()

    parsed = json.loads(raw)
    parsed["processing_time_ms"] = elapsed_ms
    return parsed