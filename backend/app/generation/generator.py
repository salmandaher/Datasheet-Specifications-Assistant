from typing import List, Dict, Any
from backend.app.llm.client_factory import llm_client
from backend.app.retrieval.hybrid import retriever

class AnswerGenerator:
    """Grounded answer generator with strict claim-level citation validation."""

    def generate_answer(self, question: str) -> Dict[str, Any]:
        # 1. Retrieve Candidate Chunks
        retrieval_result = retriever.retrieve(question, top_k_final=8)
        chunks = retrieval_result["retrieved_chunks"]

        if not chunks:
            return {
                "answer": "This information is not present in the provided datasheet documents.",
                "claims": [],
                "citations": [],
                "retrieval_info": retrieval_result
            }

        # Build Context String with Explicit Chunk Headers
        context_str = ""
        valid_chunk_ids = set()
        for c in chunks:
            cid = c["id"]
            valid_chunk_ids.add(cid)
            context_str += f"=== CHUNK ID: {cid} | Doc: {c.get('filename')} | Page: {c['page_number']} ===\n{c['content']}\n\n"

        prompt = (
            f"User Question: {question}\n\n"
            f"Retrieved Context Chunks:\n{context_str}\n\n"
            "Task: Extract specific specification claims to answer the user question. "
            "Return JSON with keys:\n"
            "- 'claims': List of objects containing {claim, value, unit, condition, chunk_id, document_name, page_number}\n"
            "- 'prose_summary': A clear summary paragraph answering the question with citations."
        )

        # 2. LLM Structured Output Generation
        try:
            res_json = llm_client.generate_json(prompt, schema=None)
            raw_claims = res_json.get("claims") or res_json.get("extracted_values") or res_json.get("specs") or []
            prose_summary = res_json.get("prose_summary") or res_json.get("answer") or res_json.get("summary") or ""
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
        parts = []
        for c in claims:
            doc = c.get("document_name", "Datasheet")
            page = c.get("page_number", 1)
            val = c.get("value", "")
            unit = c.get("unit", "")
            cond = f" ({c['condition']})" if c.get("condition") else ""
            claim_txt = c.get("claim", "Specification")
            parts.append(f"According to {doc} (page {page}), {claim_txt} is {val} {unit}{cond}.")
        return " ".join(parts)

    def _fallback_raw_chunks(self, question: str, chunks: List[Dict[str, Any]], retrieval_result: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback mode when LLM call fails completely."""
        raw_text_parts = [f"*Note: LLM generation was unavailable. Below are the raw retrieved datasheet context sections:*\n"]
        citations = []
        for c in chunks:
            raw_text_parts.append(f"**From {c.get('filename')} (Page {c['page_number']}):**\n{c['content']}\n")
            citations.append({
                "chunk_id": c["id"],
                "document_id": c.get("document_id"),
                "filename": c.get("filename"),
                "part_number": c.get("part_number"),
                "page_number": c.get("page_number"),
                "content_preview": c["content"][:200]
            })
        return {
            "answer": "\n".join(raw_text_parts),
            "claims": [],
            "citations": citations,
            "retrieval_info": retrieval_result
        }

generator = AnswerGenerator()
