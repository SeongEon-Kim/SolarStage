import httpx
from app.config import UPSTAGE_API_KEY, UPSTAGE_BASE_URL


async def check_groundedness(context: str, answer: str) -> dict:
    """Call Upstage Groundedness Check. Returns {"grounded": bool, "score": float}."""
    url = f"{UPSTAGE_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {UPSTAGE_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "solar-1-mini-groundedness-check",
        "messages": [
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nAnswer:\n{answer}",
            }
        ],
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        body = resp.json()

    content = body["choices"][0]["message"]["content"]
    grounded = content.strip().lower() == "grounded"
    return {"grounded": grounded, "raw": content}
