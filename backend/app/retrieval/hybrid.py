import concurrent.futures
from typing import List, Dict, Any
from backend.app.db.database import db
from backend.app.llm.client_factory import llm_client
from backend.app.retrieval.preprocessor import QueryPreprocessor

class HybridRetriever:
    def __init__(self, k_rrf: int = 60):
        self.k_rrf = k_rrf

    def retrieve(self, query: str, top_k_final: int = 8) -> Dict[str, Any]:
        """
        Execute 3 parallel retrieval paths:
        1. Vector search
        2. Keyword FTS search
        3. Structured SQL spec search
        Merge with RRF, then rerank with LLM.
        """
        # Step 1: Preprocess query
        prep_info = QueryPreprocessor.preprocess_query(query)
        expanded_text = prep_info["expanded_query"]

        # Step 2: Run 3 retrieval paths in parallel
        query_vec = llm_client.get_embedding(expanded_text)

        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            fut_vec = executor.submit(db.vector_search, query_vec, 20)
            fut_kw = executor.submit(db.keyword_search, expanded_text, 20)
            
            # Structured SQL query if numeric spec comparison detected
            if prep_info.get("target_spec_name") and prep_info.get("min_val_si") is not None:
                fut_spec = executor.submit(
                    db.structured_spec_search,
                    prep_info["target_spec_name"],
                    min_val_si=prep_info["min_val_si"],
                    unit_si=prep_info.get("unit_si")
                )
            else:
                fut_spec = None

            vec_results = fut_vec.result()
            kw_results = fut_kw.result()
            spec_results = fut_spec.result() if fut_spec else []

        # Step 3: Reciprocal Rank Fusion (RRF)
        rrf_scores: Dict[str, float] = {}
        chunk_map: Dict[str, Dict[str, Any]] = {}

        def add_ranks(results: List[Dict[str, Any]], source_weight: float = 1.0):
            for rank, item in enumerate(results):
                chunk_id = item.get("id") or item.get("chunk_id")
                if not chunk_id:
                    continue
                if chunk_id not in chunk_map:
                    chunk_map[chunk_id] = item
                
                score = source_weight / (self.k_rrf + (rank + 1))
                rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0.0) + score

        add_ranks(vec_results, source_weight=1.0)
        add_ranks(kw_results, source_weight=1.2) # Higher weight for part-number matching
        
        # Spec SQL search boost
        for spec_item in spec_results:
            chk_id = spec_item.get("chunk_id")
            if chk_id:
                rrf_scores[chk_id] = rrf_scores.get(chk_id, 0.0) + 0.05
                if chk_id not in chunk_map:
                    chunk_map[chk_id] = {
                        "id": chk_id,
                        "content": spec_item.get("chunk_content", f"Spec: {spec_item['name']} = {spec_item['value_raw']} {spec_item['unit_raw']}"),
                        "document_id": spec_item['document_id'],
                        "page_number": spec_item['page_number'],
                        "filename": spec_item.get('filename'),
                        "part_number": spec_item.get('part_number')
                    }

        # Sort RRF candidates
        sorted_chunk_ids = sorted(rrf_scores.keys(), key=lambda cid: rrf_scores[cid], reverse=True)[:15]
        candidates = [chunk_map[cid] for cid in sorted_chunk_ids]

        # Step 4: LLM Reranking
        reranked = self._rerank_candidates(query, candidates, top_k=top_k_final)

        return {
            "query": query,
            "preprocessing": prep_info,
            "paths_count": {
                "vector": len(vec_results),
                "keyword": len(kw_results),
                "structured_spec": len(spec_results)
            },
            "retrieved_chunks": reranked
        }

    def _rerank_candidates(self, query: str, candidates: List[Dict[str, Any]], top_k: int = 8) -> List[Dict[str, Any]]:
        """LLM scoring of candidate chunks for final top_k retrieval."""
        if not candidates:
            return []

        prompt = f"User Question: {query}\n\nCandidate Chunks:\n"
        for idx, cand in enumerate(candidates):
            prompt += f"[{idx+1}] Page {cand['page_number']} ({cand.get('part_number', 'Doc')}): {cand['content'][:300]}\n\n"

        prompt += "\nRate relevance from 0 to 10 for each candidate. Return JSON format: {'scores': [score1, score2, ...]}"

        try:
            res = llm_client.generate_json(prompt)
            scores = res.get("scores", [])
            for idx, cand in enumerate(candidates):
                cand['llm_score'] = scores[idx] if idx < len(scores) else 0.5
        except Exception:
            for cand in candidates:
                cand['llm_score'] = 1.0

        reranked = sorted(candidates, key=lambda c: c.get('llm_score', 0), reverse=True)[:top_k]
        return reranked

retriever = HybridRetriever()
