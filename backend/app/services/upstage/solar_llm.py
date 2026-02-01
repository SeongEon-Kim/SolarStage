import httpx
from app.config import UPSTAGE_API_KEY, UPSTAGE_BASE_URL


async def chat(system_prompt: str, user_message: str, model: str = "solar-pro2") -> str:
    """Call Solar LLM for summarization/analysis."""
    url = f"{UPSTAGE_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {UPSTAGE_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "temperature": 0.3,
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        body = resp.json()

    return body["choices"][0]["message"]["content"]
