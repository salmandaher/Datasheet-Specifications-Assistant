import json
from typing import List, Dict, Any
from backend.app.llm.client_factory import llm_client
from backend.app.retrieval.hybrid import retriever

class AnswerGenerator:
    """Grounded answer generation engine with claim-level citation validation."""

    SYSTEM_PROMPT = """
You are a hardware engineering datasheet QA specialist.
Answer the user's question STRICTLY using the provided context chunks.
Do NOT use external knowledge. Do NOT guess missing numbers.

If the information is not present in the provided context, state plainly:
"This information is not present in the provided datasheet documents."

You must output a structured JSON response with exact citations matching this schema:
{
  "claims": [
    {
      "claim": "Factual statement describing the specification",
      "value": "Numeric or text value",
      "unit": "SI or raw unit",
      "condition": "Attached operating condition (or null)",
      "chunk_id": "Exact chunk id string from the context chunk header",
      "document_name": "Filename",
      "page_number": 1
    }
  ],
  "prose_summary": "Clean engineering summary paragraph citing claim numbers [1], [2], etc.",
  "is_comparison": false,
  "comparison_matrix": null
}
"""

    def generate_answer(self, question: str) -> Dict[str, Any]:
        # 1. Execute Hybrid Retrieval
        retrieval_result = retriever.retrieve(question, top_k_final=8)
        chunks = retrieval_result["retrieved_chunks"]

        if not chunks:
            return {
                "answer": "This information is not present in the provided datasheet documents.",
                "claims": [],
                "citations": [],
                "retrieval_info": retrieval_result
            }

        # Build context string with explicit chunk IDs
        context_str = ""
        valid_chunk_ids = set()
        for c in chunks:
            cid = c["id"]
            valid_chunk_ids.add(cid)
            context_str += f"=== CHUNK ID: {cid} | Doc: {c.get('filename')} | Page: {c['page_number']} ===\n{c['content']}\n\n"

        prompt = f"User Question: {question}\n\nRetrieved Context Chunks:\n{context_str}"

        # 2. LLM Structured Output Generation
        try:
            res_json = llm_client.generate_json(prompt, schema=None)
            raw_claims = res_json.get("claims", [])
            prose_summary = res_json.get("prose_summary", "")
        except Exception as e:
            print(f"[Generation Error] LLM generation failed ({e}). Returning raw chunks fallback.")
            return self._fallback_raw_chunks(question, chunks, retrieval_result)

        # 3. Post-Generation Citation Validation
        validated_claims = []
        dropped_claims = []
        for claim in raw_claims:
            cid = claim.get("chunk_id")
            if cid in valid_chunk_ids:
                validated_claims.append(claim)
            else:
                dropped_claims.append(claim)
                print(f"[Validation Warning] Dropped claim citing unprovided chunk_id '{cid}'")

        if not validated_claims and not prose_summary:
            return {
                "answer": "This information is not present in the provided datasheet documents.",
                "claims": [],
                "citations": [],
                "retrieval_info": retrieval_result
            }

        # Build final citation chips list
        citations = []
        for c in validated_claims:
            cid = c.get("chunk_id")
            chunk_ref = next((chk for chk in chunks if chk["id"] == cid), None)
            if chunk_ref:
                citations.append({
                    "chunk_id": cid,
                    "document_id": chunk_ref.get("document_id"),
                    "filename": chunk_ref.get("filename"),
                    "part_number": chunk_ref.get("part_number"),
                    "page_number": chunk_ref.get("page_number"),
                    "content_preview": chunk_ref["content"][:200]
                })

        # Assemble grounded response text
        final_answer = prose_summary if prose_summary else self._assemble_prose(validated_claims)

        return {
            "answer": final_answer,
            "claims": validated_claims,
            "citations": citations,
            "comparison_matrix": res_json.get("comparison_matrix"),
            "retrieval_info": retrieval_result
        }

    def _assemble_prose(self, claims: List[Dict[str, Any]]) -> str:
        lines = []
        for idx, cl in enumerate(claims, 1):
            cond_str = f" ({cl['condition']})" if cl.get("condition") else ""
            lines.append(f"• {cl['claim']}: **{cl['value']} {cl.get('unit', '')}**{cond_str} [{idx}]")
        return "\n".join(lines)

    def _fallback_raw_chunks(self, question: str, chunks: List[Dict[str, Any]], retrieval_info: Dict[str, Any]) -> Dict[str, Any]:
        """Graceful degradation fallback returning raw retrieved chunks when LLM fails."""
        lines = ["*Note: LLM generation was unavailable. Below are the raw retrieved datasheet context sections:*\n"]
        citations = []
        for c in chunks:
            lines.append(f"**From {c.get('filename')} (Page {c['page_number']}):**\n{c['content']}\n")
            citations.append({
                "chunk_id": c["id"],
                "document_id": c.get("document_id"),
                "filename": c.get("filename"),
                "part_number": c.get("part_number"),
                "page_number": c["page_number"],
                "content_preview": c["content"][:200]
            })

        return {
            "answer": "\n".join(lines),
            "claims": [],
            "citations": citations,
            "retrieval_info": retrieval_info
        }

generator = AnswerGenerator()
