import base64
import json
import logging
import httpx
from app.config import UPSTAGE_API_KEY, UPSTAGE_BASE_URL, UPSTAGE_IE_BASE_URL

logger = logging.getLogger(__name__)

# Schema for Solar LLM fallback (supports nested objects)
SYLLABUS_SCHEMA = {
    "type": "object",
    "properties": {
        "course_title": {"type": "string", "description": "강의명 / Course title"},
        "course_code": {"type": "string", "description": "학수번호 / Course code"},
        "semester": {"type": "string", "description": "학기 / Semester (e.g. 2025-2)"},
        "instructor": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "email": {"type": "string"},
                "office_hours": {"type": "string"},
            },
        },
        "grading": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "item": {"type": "string", "description": "평가 항목명 (e.g. 출석, 중간고사, 과제)"},
                    "weight_percent": {"type": "number", "description": "배점 비율(%)"},
                    "note": {"type": "string"},
                },
            },
        },
        "weekly_plan": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "week": {"type": "integer"},
                    "topic": {"type": "string"},
                    "deliverables": {"type": "string"},
                    "due_dates": {"type": "string"},
                },
            },
        },
        "assessments": {
            "type": "object",
            "properties": {
                "assignments": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "type": {"type": "string"},
                            "due_date": {"type": "string"},
                            "weight_percent": {"type": "number"},
                        },
                    },
                },
                "exams": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "type": {"type": "string", "description": "mid/final/quiz"},
                            "date": {"type": "string"},
                            "weight_percent": {"type": "number"},
                        },
                    },
                },
                "presentations": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "date": {"type": "string"},
                            "topic": {"type": "string"},
                        },
                    },
                },
            },
        },
        "policies": {
            "type": "object",
            "properties": {
                "late_policy": {"type": "string"},
                "attendance": {"type": "string"},
                "team_policy": {"type": "string"},
            },
        },
        "textbooks": {
            "type": "array",
            "description": "교재/참고서 목록",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "교재명"},
                    "author": {"type": "string", "description": "저자"},
                    "type": {"type": "string", "description": "주교재/부교재/참고서"},
                },
            },
        },
        "course_description": {"type": "string", "description": "강의 개요/목표"},
        "prerequisites": {"type": "array", "items": {"type": "string"}},
        "schedule": {
            "type": "array",
            "description": "정규 수업 시간표만 포함. 오피스아워(office hour), 상담시간, 면담시간은 절대 포함하지 마세요. 요일별 수업 시간 (e.g. 월 10:00~11:30)",
            "items": {
                "type": "object",
                "properties": {
                    "day": {"type": "string", "description": "요일 (월/화/수/목/금)"},
                    "start_time": {"type": "string", "description": "시작 시간 (HH:MM 24시간제)"},
                    "end_time": {"type": "string", "description": "종료 시간 (HH:MM 24시간제)"},
                    "room": {"type": "string", "description": "강의실"},
                },
            },
        },
    },
}

# Schema for IE API (no top-level object types allowed — flatten to arrays/strings)
IE_SYLLABUS_SCHEMA = {
    "type": "object",
    "properties": {
        "course_title": {"type": "string", "description": "강의명 / Course title"},
        "course_code": {"type": "string", "description": "학수번호 / Course code"},
        "semester": {"type": "string", "description": "학기 / Semester (e.g. 2025-2)"},
        "instructor_name": {"type": "string", "description": "교수 이름"},
        "instructor_email": {"type": "string", "description": "교수 이메일"},
        "instructor_office_hours": {"type": "string", "description": "오피스 아워"},
        "grading": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "item": {"type": "string", "description": "평가 항목명"},
                    "weight_percent": {"type": "number", "description": "배점 비율(%)"},
                    "note": {"type": "string"},
                },
            },
        },
        "weekly_plan": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "week": {"type": "integer"},
                    "topic": {"type": "string"},
                    "deliverables": {"type": "string"},
                    "due_dates": {"type": "string"},
                },
            },
        },
        "assignments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "type": {"type": "string"},
                    "due_date": {"type": "string"},
                    "weight_percent": {"type": "number"},
                },
            },
        },
        "exams": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "type": {"type": "string", "description": "mid/final/quiz"},
                    "date": {"type": "string"},
                    "weight_percent": {"type": "number"},
                },
            },
        },
        "presentations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "date": {"type": "string"},
                    "topic": {"type": "string"},
                },
            },
        },
        "late_policy": {"type": "string", "description": "지각/지연 제출 정책"},
        "attendance": {"type": "string", "description": "출석 정책"},
        "team_policy": {"type": "string", "description": "팀 활동 정책"},
        "textbooks": {
            "type": "array",
            "description": "교재/참고서 목록",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "author": {"type": "string"},
                    "type": {"type": "string"},
                },
            },
        },
        "course_description": {"type": "string", "description": "강의 개요/목표"},
        "prerequisites": {"type": "array", "items": {"type": "string"}},
        "schedule": {
            "type": "array",
            "description": "정규 수업 시간표만 포함. 오피스아워(office hour), 상담시간, 면담시간은 절대 포함하지 마세요.",
            "items": {
                "type": "object",
                "properties": {
                    "day": {"type": "string", "description": "요일 (월/화/수/목/금)"},
                    "start_time": {"type": "string", "description": "시작 시간 (HH:MM)"},
                    "end_time": {"type": "string", "description": "종료 시간 (HH:MM)"},
                    "room": {"type": "string", "description": "강의실"},
                },
            },
        },
    },
}


def _ie_to_standard(data: dict) -> dict:
    """Convert IE flat schema result back to standard nested format."""
    result = dict(data)
    # Reconstruct instructor object
    result["instructor"] = {
        "name": result.pop("instructor_name", ""),
        "email": result.pop("instructor_email", ""),
        "office_hours": result.pop("instructor_office_hours", ""),
    }
    # Reconstruct assessments object
    result["assessments"] = {
        "assignments": result.pop("assignments", []),
        "exams": result.pop("exams", []),
        "presentations": result.pop("presentations", []),
    }
    # Reconstruct policies object
    result["policies"] = {
        "late_policy": result.pop("late_policy", ""),
        "attendance": result.pop("attendance", ""),
        "team_policy": result.pop("team_policy", ""),
    }
    return result


async def extract_syllabus_from_file(file_path: str) -> dict:
    """Extract syllabus from PDF using Upstage Information Extraction API."""
    url = f"{UPSTAGE_IE_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {UPSTAGE_API_KEY}",
        "Content-Type": "application/json",
    }

    # Read file synchronously before async operations
    with open(file_path, "rb") as f:
        file_bytes = f.read()
    b64 = base64.b64encode(file_bytes).decode("utf-8")

    payload = {
        "model": "information-extract",
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:application/pdf;base64,{b64}"
                        },
                    },
                ],
            },
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "syllabus_extract",
                "schema": IE_SYLLABUS_SCHEMA,
            },
        },
    }

    async with httpx.AsyncClient(timeout=180.0) as client:
        resp = await client.post(url, headers=headers, json=payload)
        logger.info("IE API status=%s", resp.status_code)
        if resp.status_code != 200:
            logger.error("IE API error: %s", resp.text[:500])
        resp.raise_for_status()
        body = resp.json()

    content = body.get("choices", [{}])[0].get("message", {}).get("content", "{}")
    logger.info("IE extract preview: %s", content[:300])
    return _ie_to_standard(json.loads(content))


# Keep text-based fallback using Solar LLM
async def extract_syllabus(document_text: str) -> dict:
    """Fallback: Use Solar LLM to extract structured syllabus data from text."""
    url = f"{UPSTAGE_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {UPSTAGE_API_KEY}",
        "Content-Type": "application/json",
    }

    user_msg = f"""다음 강의계획서 텍스트에서 정보를 추출하여 JSON으로 반환하세요.

스키마:
{json.dumps(SYLLABUS_SCHEMA, ensure_ascii=False, indent=2)}

강의계획서 텍스트:
{document_text[:8000]}"""

    payload = {
        "model": "solar-pro2",
        "messages": [
            {"role": "system", "content": "You are a syllabus information extraction expert. Return ONLY valid JSON."},
            {"role": "user", "content": user_msg},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.1,
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(url, headers=headers, json=payload)
        logger.info("Solar extract status=%s", resp.status_code)
        resp.raise_for_status()
        body = resp.json()

    content = body.get("choices", [{}])[0].get("message", {}).get("content", "{}")
    return json.loads(content)
