"""Evidence reference UUID generation and linking."""
import uuid


def generate_evidence_ref() -> str:
    return f"ev-{uuid.uuid4().hex[:12]}"


def build_evidence_entries(
    extract_data: dict, document_id: str, elements: list[dict], parsed_markdown: str = ""
) -> tuple[dict, list[dict]]:
    """Walk extract_data, assign evidence_ref to items, return (updated_data, evidence_list)."""
    evidence_list = []

    def attach_ref(item: dict, fallback_quote: str = "", context_label: str = "") -> str:
        ref = generate_evidence_ref()
        item["evidence_ref"] = ref
        keyword = fallback_quote or item.get("item", "") or item.get("topic", "") or item.get("title", "") or ""

        # Find surrounding context from parsed markdown
        quote = _find_context_in_markdown(keyword, parsed_markdown)
        if not quote:
            quote = _find_context_in_elements(keyword, elements)
        if not quote:
            quote = keyword

        page = _find_page_for_quote(keyword, elements)
        evidence_list.append({
            "evidence_ref": ref,
            "document_id": document_id,
            "page": page,
            "quote": quote[:800],
            "field": context_label,
        })
        return ref

    for g in extract_data.get("grading", []):
        weight = g.get("weight_percent", "")
        label = f"배점: {g.get('item', '')} {weight}%" if weight else g.get("item", "")
        attach_ref(g, g.get("item", ""), label)

    for w in extract_data.get("weekly_plan", []):
        week = w.get("week", "")
        attach_ref(w, w.get("topic", ""), f"{week}주차 계획")

    assessments = extract_data.get("assessments", {})
    for a in assessments.get("assignments", []):
        attach_ref(a, a.get("title", ""), "과제")
    for e in assessments.get("exams", []):
        attach_ref(e, e.get("type", ""), "시험")
    for p in assessments.get("presentations", []):
        attach_ref(p, p.get("topic", ""), "발표")

    return extract_data, evidence_list


def _find_context_in_markdown(keyword: str, markdown: str) -> str | None:
    """Find keyword in markdown and return surrounding context (±200 chars)."""
    if not keyword or not markdown:
        return None
    kw_lower = keyword.lower()
    md_lower = markdown.lower()
    idx = md_lower.find(kw_lower[:15])
    if idx == -1:
        # Try shorter match
        for length in [10, 6]:
            idx = md_lower.find(kw_lower[:length])
            if idx != -1:
                break
    if idx == -1:
        return None
    start = max(0, idx - 150)
    end = min(len(markdown), idx + len(keyword) + 200)
    snippet = markdown[start:end].strip()
    # Clean up: find line boundaries
    lines = snippet.split("\n")
    return "\n".join(line for line in lines if line.strip())


def _find_context_in_elements(keyword: str, elements: list[dict]) -> str | None:
    """Find keyword in parsed elements and return the element text + neighbors."""
    if not keyword or not elements:
        return None
    kw_lower = keyword.lower()[:15]
    for i, el in enumerate(elements):
        text = (el.get("text", "") or el.get("content", {}).get("text", "") or "")
        if kw_lower in text.lower():
            # Collect this element + neighbors for context
            parts = []
            for j in range(max(0, i - 1), min(len(elements), i + 3)):
                t = elements[j].get("text", "") or elements[j].get("content", {}).get("text", "") or ""
                if t.strip():
                    parts.append(t.strip())
            return "\n".join(parts)
    return None


def _find_page_for_quote(quote: str, elements: list[dict]) -> int | None:
    if not quote or not elements:
        return None
    quote_lower = quote.lower()
    for el in elements:
        text = (el.get("text", "") or el.get("content", {}).get("text", "") or "").lower()
        if quote_lower[:15] in text:
            return el.get("page", None)
    return None
