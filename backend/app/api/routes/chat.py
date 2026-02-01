"""Chat endpoint with SSE streaming."""

import json
from fastapi import APIRouter
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse
from langchain_core.messages import AIMessage, ToolMessage

from app.workflows.agent_graph import agent_graph, build_system_prompt
from app.workflows.agent_tools import fetch_documents_for_session

router = APIRouter()


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    session_id: str
    history: list[ChatMessage] = []


@router.post("/api/chat")
async def chat(req: ChatRequest):
    # Fetch documents for this session and build system prompt
    documents = await fetch_documents_for_session(req.session_id)
    system_prompt = build_system_prompt(documents)

    # Build messages list: system + history + current message
    messages = [{"role": "system", "content": system_prompt}]
    for msg in req.history:
        messages.append({"role": msg.role, "content": msg.content})
    messages.append({"role": "user", "content": req.message})

    async def event_generator():
        async for chunk in agent_graph.astream(
            {"messages": messages},
            stream_mode="updates",
        ):
            for node_name, update in chunk.items():
                if node_name == "tools":
                    for msg in update.get("messages", []):
                        if isinstance(msg, ToolMessage):
                            yield {
                                "event": "tool_end",
                                "data": json.dumps({"tool": msg.name or ""}, ensure_ascii=False),
                            }

                elif node_name == "agent":
                    for msg in update.get("messages", []):
                        if isinstance(msg, AIMessage):
                            if msg.tool_calls:
                                for tc in msg.tool_calls:
                                    yield {
                                        "event": "tool_start",
                                        "data": json.dumps({"tool": tc["name"]}, ensure_ascii=False),
                                    }
                            if msg.content:
                                yield {
                                    "event": "token",
                                    "data": json.dumps({"content": msg.content}, ensure_ascii=False),
                                }

        yield {"event": "done", "data": "{}"}

    return EventSourceResponse(event_generator())
