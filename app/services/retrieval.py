import re
from collections import Counter

from app.services.vector_store import ChromaRetrievalStore


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _score_text(query: str, text: str) -> int:
    query_tokens = Counter(_tokenize(query))
    doc_tokens = Counter(_tokenize(text))
    return sum((query_tokens & doc_tokens).values())


def search_faqs(query: str, faqs: list[dict], top_k: int = 2) -> list[dict]:
    scored = []
    for faq in faqs:
        score = _score_text(query, f"{faq['question']} {faq['answer']}")
        if score > 0:
            scored.append((score, faq))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [faq for _, faq in scored[:top_k]]


def build_knowledge_documents(faqs: list[dict], company_knowledge: str, properties_df) -> list[dict]:
    documents = []

    for index, faq in enumerate(faqs, start=1):
        documents.append(
            {
                "id": f"faq-{index}",
                "text": f"FAQ: {faq['question']} Answer: {faq['answer']}",
                "metadata": {
                    "source_type": "faq",
                    "question": faq["question"],
                    "answer": faq["answer"],
                },
            }
        )

    knowledge_lines = [
        line.strip("- ").strip()
        for line in company_knowledge.splitlines()
        if line.strip().startswith("-")
    ]
    for index, line in enumerate(knowledge_lines, start=1):
        documents.append(
            {
                "id": f"policy-{index}",
                "text": f"Policy: {line}",
                "metadata": {
                    "source_type": "policy",
                    "content": line,
                },
            }
        )

    for _, row in properties_df.iterrows():
        documents.append(
            {
                "id": f"listing-{row['id']}",
                "text": (
                    f"Listing: {row['title']} in {row['location']}. "
                    f"Price Rs. {int(row['price']):,}. "
                    f"{int(row['bedrooms'])} BHK {row['property_type']}. "
                    f"Amenities: {row['amenities'].replace('|', ', ')}. "
                    f"Description: {row['description']}"
                ),
                "metadata": {
                    "source_type": "listing",
                    "property_id": row["id"],
                    "title": row["title"],
                    "location": row["location"],
                },
            }
        )

    return documents


def semantic_search(query: str, store: ChromaRetrievalStore, top_k: int = 6) -> list[dict]:
    if not store.available:
        return []
    return store.query(query, top_k=top_k)


def build_retrieval_context(
    query: str,
    lead,
    faqs: list[dict],
    company_knowledge: str,
    recommendations,
    semantic_hits: list[dict] | None = None,
) -> str:
    sections = []

    if semantic_hits:
        semantic_lines = []
        for hit in semantic_hits[:5]:
            source_type = hit["metadata"].get("source_type", "knowledge")
            semantic_lines.append(hit["text"] if source_type == "listing" else f"{source_type.title()}: {hit['text']}")
        if semantic_lines:
            sections.append("\n".join(semantic_lines))

    faq_hits = search_faqs(query, faqs, top_k=3)
    if faq_hits:
        faq_lines = [
            f"FAQ: {item['question']} -> {item['answer']}"
            for item in faq_hits
        ]
        sections.append("\n".join(faq_lines))

    if company_knowledge:
        knowledge_lines = [
            line.strip("- ").strip()
            for line in company_knowledge.splitlines()
            if line.strip().startswith("-")
        ]
        scored_knowledge = []
        for line in knowledge_lines:
            score = _score_text(query, line)
            if lead.intent and lead.intent in line.lower():
                score += 1
            if score > 0:
                scored_knowledge.append((score, line))
        scored_knowledge.sort(key=lambda item: item[0], reverse=True)
        if scored_knowledge:
            sections.append(
                "\n".join(
                    f"Policy: {line}"
                    for _, line in scored_knowledge[:4]
                )
            )

    if recommendations is not None and not recommendations.empty:
        property_lines = []
        for _, row in recommendations.head(3).iterrows():
            property_lines.append(
                "Listing: "
                f"{row['title']} | location={row['location']} | price=Rs. {int(row['price']):,} | "
                f"type={row['property_type']} | bedrooms={int(row['bedrooms'])} | "
                f"amenities={row['amenities'].replace('|', ', ')} | description={row['description']}"
            )
        sections.append("\n".join(property_lines))

    return "\n\n".join(section for section in sections if section.strip())
