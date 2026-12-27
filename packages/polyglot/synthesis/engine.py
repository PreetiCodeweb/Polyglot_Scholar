"""Planner, cited English brief, verification, and user-language writer."""

from __future__ import annotations

import re
from collections import defaultdict

from packages.polyglot.config import OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL
from packages.polyglot.http import request_json
from packages.polyglot.synthesis.verify import verify_claims
from packages.polyglot.translation.detect import detect_language
from packages.polyglot.translation.service import translate_preserving_citations


def classify_intent(query: str) -> str:
    q = query.lower()
    if any(word in q for word in ("compare", "versus", "vs", "difference", "comparison", "comparar", "तुलना", "তুলনা")):
        return "compare"
    if any(word in q for word in ("gap", "missing", "open problem", "future work", "gap-find")):
        return "gap"
    if any(word in q for word in ("summar", "overview", "review", "literature", "scan")):
        return "summarize"
    if any(word in q for word in ("diagnos", "review this paper", "check the paper")):
        return "diagnose"
    return "summarize" if len(q.split()) > 8 else "answer"


def plan_query(english_query: str) -> dict:
    intent = classify_intent(english_query)
    steps = ["search", "translate", "retrieve", "read", "synthesize", "verify", "write"]
    if intent == "compare":
        steps.insert(4, "compare")
    if intent == "gap":
        steps.insert(4, "gap-find")
    return {"intent": intent, "steps": steps}


def _cite(index: int) -> str:
    return f"[{index}]"


def _finding_for(paper_id: str, findings: list[dict]) -> dict:
    for item in findings:
        if item.get("paper_id") == paper_id:
            return item
    return {}


def _extractive_answer(
    query: str,
    hits: list[dict],
    intent: str,
    findings: list[dict],
) -> tuple[str, list[dict]]:
    citations = []
    lines = []
    if intent == "compare":
        lines.append("Comparison brief grounded in the retrieved papers:")
    elif intent == "gap":
        lines.append("Gap brief grounded in the retrieved papers:")
    else:
        lines.append("Literature brief grounded in the retrieved papers:")

    grouped: dict[str, list[dict]] = defaultdict(list)
    for hit in hits:
        grouped[hit["paper_id"]].append(hit)
    if not grouped:
        lines.append("No matching passages were found in the ready library papers.")
        lines.append(f"Query: {query}")
        return "\n\n".join(lines), citations

    seen_papers: set[str] = set()
    cite_index = 0
    for paper_id, paper_hits in grouped.items():
        finding = _finding_for(paper_id, findings)
        hit = paper_hits[0]
        cite_index += 1
        snippet = re.sub(r"\s+", " ", hit["text_en"]).strip()[:280]
        citations.append(
            {
                "id": cite_index,
                "paper_id": hit["paper_id"],
                "paper_title": hit["paper_title"],
                "original_title": hit.get("original_title") or hit["paper_title"],
                "section": hit["section"],
                "quote": hit.get("text_original") or hit["text_en"][:400],
                "quote_en": hit["text_en"][:400],
                "language": hit.get("language"),
                "score": hit["score"],
            }
        )
        language = hit.get("language") or "en"
        title = finding.get("english_title") or hit["paper_title"]
        method = re.sub(r"\s+", " ", finding.get("method") or snippet).strip()
        dataset = re.sub(r"\s+", " ", finding.get("dataset") or "not stated").strip()
        metric = re.sub(r"\s+", " ", finding.get("metric") or "not stated").strip()
        limitation = re.sub(r"\s+", " ", finding.get("limitation") or "not stated").strip()
        lines.append(
            f"{_cite(cite_index)} {title} uses language code {language}. "
            f"Method: {method} Dataset: {dataset} Metric: {metric} Limitation: {limitation}"
        )
        seen_papers.add(paper_id)

    if intent == "compare" and len(grouped) >= 2:
        titles = ", ".join(sorted({h["paper_title"] for h in hits}))
        lines.append(f"The compared papers are {titles}. Differences appear in method, data, and reported limits.")
    if intent == "gap" and len(grouped) >= 2:
        lines.append(
            "Unshared methods, datasets, or evaluations across these sources are candidate gaps."
        )
    if any(item.get("partial") for item in findings):
        lines.append("Partial translation: at least one paper could not be fully translated into English.")
    lines.append(f"Query: {query}")
    return "\n\n".join(lines), citations


def _llm_answer(query: str, hits: list[dict], intent: str, findings: list[dict]) -> str | None:
    if not OPENAI_API_KEY or not hits:
        return None
    context = []
    for idx, hit in enumerate(hits, start=1):
        context.append(
            f"[{idx}] {hit['paper_title']} | {hit.get('language')} | {hit['section']}\n"
            f"EN: {hit['text_en'][:900]}\nORIG: {(hit.get('text_original') or '')[:500]}"
        )
    finding_text = "\n".join(
        f"- {item.get('paper')}: method={item.get('method')}; dataset={item.get('dataset')}; "
        f"metric={item.get('metric')}; limitation={item.get('limitation')}"
        for item in findings
    )
    try:
        data = request_json(
            "POST",
            OPENAI_BASE_URL.rstrip("/") + "/chat/completions",
            source="openai",
            headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
            json_body={
                "model": OPENAI_MODEL,
                "temperature": 0.1,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Write a literature brief only from the provided passages. "
                            "Cite every important claim with [n]. If evidence is missing, say so. "
                            "Do not invent papers or numbers. If a paper is marked partial, say the brief is partial."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Intent: {intent}\nQuery: {query}\n\nFindings:\n{finding_text}\n\nPassages:\n"
                            + "\n\n".join(context)
                        ),
                    },
                ],
            },
        )
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def comparison_table(findings: list[dict]) -> list[dict]:
    rows = []
    for item in findings:
        rows.append(
            {
                "paper": item.get("paper"),
                "original_title": item.get("original_title"),
                "english_title": item.get("english_title"),
                "original_language": item.get("original_language"),
                "year": item.get("year"),
                "method": item.get("method"),
                "dataset": item.get("dataset"),
                "metric": item.get("metric"),
                "limitation": item.get("limitation"),
            }
        )
    return rows


def source_appendix(findings: list[dict]) -> list[dict]:
    rows = []
    for item in findings:
        link = item.get("pdf_url") or item.get("landing_url") or (
            f"https://doi.org/{item['doi']}" if item.get("doi") else ""
        )
        rows.append(
            {
                "original_title": item.get("original_title"),
                "english_title": item.get("english_title"),
                "language": item.get("original_language"),
                "link": link,
                "oa_status": item.get("oa_status") or "unknown",
                "translation_status": item.get("translation_status"),
            }
        )
    return rows


def answer_query(
    query: str,
    hits: list[dict],
    user_language: str | None = None,
    findings: list[dict] | None = None,
) -> dict:
    detected = detect_language(query)
    language = user_language or str(detected["language"])
    english_query = query
    query_translation = {"engine": "identity", "status": "ok"}
    if language != "en":
        query_translation = translate_preserving_citations(query, language, "en")
        english_query = query_translation["text"]

    plan = plan_query(english_query)
    intent = plan["intent"]
    findings = findings or []
    llm = _llm_answer(english_query, hits, intent, findings)
    if llm:
        answer_en = llm
        citations = [
            {
                "id": idx,
                "paper_id": hit["paper_id"],
                "paper_title": hit["paper_title"],
                "original_title": hit.get("original_title") or hit["paper_title"],
                "section": hit["section"],
                "quote": hit.get("text_original") or hit["text_en"][:400],
                "quote_en": hit["text_en"][:400],
                "language": hit.get("language"),
                "score": hit["score"],
            }
            for idx, hit in enumerate(hits, start=1)
        ]
        engine = "llm"
    else:
        answer_en, citations = _extractive_answer(english_query, hits, intent, findings)
        engine = "extractive"

    verification = verify_claims(answer_en, hits)
    supported = [item for item in verification if item["status"] == "pass"]
    if verification and len(supported) < max(1, len(verification) // 3) and engine == "llm":
        answer_en, citations = _extractive_answer(english_query, hits, intent, findings)
        verification = verify_claims(answer_en, hits)
        engine = "extractive-fallback"

    answer_user = answer_en
    translation_engine = "identity"
    translation_status = "ok"
    if language != "en":
        translated = translate_preserving_citations(answer_en, "en", language)
        answer_user = translated["text"]
        translation_engine = translated["engine"]
        translation_status = translated.get("status") or "ok"

    partial = any(item.get("partial") for item in findings) or translation_status in {"partial", "failed"}
    table = comparison_table(findings)
    appendix = source_appendix(findings)
    return {
        "query": query,
        "query_language": language,
        "english_query": english_query,
        "intent": intent,
        "plan": plan,
        "answer": answer_user,
        "answer_en": answer_en,
        "citations": citations,
        "verification": verification,
        "comparison_table": table,
        "source_appendix": appendix,
        "findings": findings,
        "engine": engine,
        "translation_engine": translation_engine,
        "partial": partial,
        "unsupported": [item for item in verification if item["status"] == "unsupported"],
    }
