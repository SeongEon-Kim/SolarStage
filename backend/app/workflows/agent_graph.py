"""ReAct agent graph using LangGraph + Solar Pro3."""

import json
from typing import Annotated, TypedDict
from langchain_core.messages import BaseMessage, SystemMessage, ToolMessage, AIMessage
from langchain_upstage import ChatUpstage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

from app.config import UPSTAGE_API_KEY
from app.workflows.agent_tools import (
    compare_syllabi,
    analyze_deadlines,
    get_evidence,
)

llm = ChatUpstage(
    model="solar-pro2",
    api_key=UPSTAGE_API_KEY,
)

tools = [compare_syllabi, analyze_deadlines, get_evidence]
tools_by_name = {t.name: t for t in tools}
llm_with_tools = llm.bind_tools(tools)


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


async def call_model(state: AgentState):
    messages = state["messages"]
    response = await llm_with_tools.ainvoke(messages)
    return {"messages": [response]}


async def call_tools(state: AgentState):
    last = state["messages"][-1]
    results = []
    for tc in last.tool_calls:
        tool = tools_by_name[tc["name"]]
        result = await tool.ainvoke(tc["args"])
        results.append(
            ToolMessage(content=str(result), name=tc["name"], tool_call_id=tc["id"])
        )
    return {"messages": results}


def should_continue(state: AgentState) -> str:
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and getattr(last, "tool_calls", None):
        return "tools"
    return END


workflow = StateGraph(AgentState)
workflow.add_node("agent", call_model)
workflow.add_node("tools", call_tools)
workflow.add_edge(START, "agent")
workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
workflow.add_edge("tools", "agent")

agent_graph = workflow.compile()


def build_system_prompt(documents: list[dict]) -> str:
    """Build system prompt with document list injected."""
    doc_lines = []
    for doc in documents:
        title = doc.get("course_title") or "추출 실패"
        doc_lines.append(f"- document_id: {doc['document_id']}, 과목: {title}, 파일: {doc['filename']}")
    doc_list = "\n".join(doc_lines) if doc_lines else "(없음)"

    return (
        "당신은 대학 강의계획서 분석 도우미입니다.\n"
        "업로드된 문서를 활용해 비교, 마감 분석, 근거 조회를 수행합니다.\n\n"
        f"현재 세션의 업로드된 문서 목록:\n{doc_list}\n\n"
        "사용자가 문서 비교를 요청하면 위 목록에서 적절한 document_id를 선택하여 "
        "compare_syllabi 도구를 호출하세요.\n"
        "마감 분석을 요청하면 analyze_deadlines 도구를 호출하세요.\n"
        "결과를 한국어로 알기 쉽게 요약해 주세요."
    )
