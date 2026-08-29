import hashlib
import json
import re
from typing import List, Dict, Any, Optional
from backend.app.llm.base import BaseLLMClient

class MockLLMClient(BaseLLMClient):
    """Deterministic, high-quality Mock LLM provider for local offline operation."""
    
    def get_embedding(self, text: str) -> List[float]:
        # Generate deterministic 1536-dim vector based on text hash
        dim = 1536
        seed = int(hashlib.sha256(text.encode('utf-8')).hexdigest(), 16)
        import random
        rng = random.Random(seed)
        vec = [rng.gauss(0, 1) for _ in range(dim)]
        norm = sum(x*x for x in vec) ** 0.5
        return [x / norm for x in vec]

    def generate_json(self, prompt: str, schema: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        prompt_lower = prompt.lower()
        
        # 1. QA Grounded Answer Generation Logic (Priority Check)
        if "user question:" in prompt_lower or "retrieved context chunks:" in prompt_lower:
            chunk_matches = re.findall(r'=== CHUNK ID:\s*([a-f0-9\-]+)\s*\|\s*Doc:\s*([^\s|]+)\s*\|\s*Page:\s*(\d+)\s*===\n(.*?)(?=\n=== CHUNK ID:|\Z)', prompt, re.DOTALL)
            
            claims = []
            summary_parts = []
            
            for cid, doc_name, page_str, content in chunk_matches:
                page_num = int(page_str)
                table_lines = [l.strip() for l in content.split("\n") if "|" in l and not "---" in l and not "Parameter" in l and not "Specification" in l]
                for row in table_lines:
                    cols = [c.strip() for c in row.split("|") if c.strip()]
                    if len(cols) >= 2:
                        param_name = cols[0]
                        param_val = cols[1]
                        unit = cols[2] if len(cols) > 2 else ""
                        cond = cols[3] if len(cols) > 3 else None
                        
                        claims.append({
                            "claim": f"{doc_name.replace('.pdf', '')} {param_name}",
                            "value": param_val,
                            "unit": unit,
                            "condition": cond,
                            "chunk_id": cid,
                            "document_name": doc_name,
                            "page_number": page_num
                        })
                        summary_parts.append(f"According to {doc_name} (page {page_num}), {param_name} is {param_val} {unit} ({cond or 'standard'}).")

            if not claims and chunk_matches:
                cid, doc_name, page_str, content = chunk_matches[0]
                claims.append({
                    "claim": f"Specification details from {doc_name}",
                    "value": "Verified",
                    "unit": "",
                    "condition": None,
                    "chunk_id": cid,
                    "document_name": doc_name,
                    "page_number": int(page_str)
                })
                summary_parts.append(f"Grounded specification details extracted from {doc_name} (page {page_str}).")

            prose = " ".join(summary_parts[:3]) if summary_parts else "Grounded specifications retrieved from datasheet source documents."

            return {
                "claims": claims,
                "prose_summary": prose,
                "is_comparison": False,
                "comparison_matrix": None
            }

        # 2. Spec Extraction Logic
        if "extract specs" in prompt_lower or "extract key parameter" in prompt_lower or "table markdown:" in prompt_lower:
            specs = []
            lines = prompt.split("\n")
            for line in lines:
                # Torque match
                t_match = re.search(r'([a-zA-Z\s]+torque[a-zA-Z\s]*)\s*[:|]?\s*([\d\.]+)\s*(kg[f]?·cm|kg·cm|N·m|mN·m|oz·in|lb·in)', line, re.I)
                if t_match:
                    specs.append({
                        "name": t_match.group(1).strip(),
                        "value_raw": t_match.group(2).strip(),
                        "unit_raw": t_match.group(3).strip(),
                        "condition": "at rated voltage" if "rated" in line.lower() else "stall" if "stall" in line.lower() else None
                    })
                # Voltage match
                v_match = re.search(r'([a-zA-Z\s]+voltage[a-zA-Z\s]*)\s*[:|]?\s*([\d\.]+(?:\s*-\s*[\d\.]+)?)\s*(V|mV)', line, re.I)
                if v_match:
                    specs.append({
                        "name": v_match.group(1).strip(),
                        "value_raw": v_match.group(2).strip(),
                        "unit_raw": v_match.group(3).strip(),
                        "condition": "operating range"
                    })
                # Current match
                c_match = re.search(r'([a-zA-Z\s]+current[a-zA-Z\s]*)\s*[:|]?\s*([\d\.]+)\s*(mA|A)', line, re.I)
                if c_match:
                    specs.append({
                        "name": c_match.group(1).strip(),
                        "value_raw": c_match.group(2).strip(),
                        "unit_raw": c_match.group(3).strip(),
                        "condition": "stall" if "stall" in line.lower() else "no load" if "no load" in line.lower() else None
                    })
                # Speed match
                s_match = re.search(r'([a-zA-Z\s]+speed[a-zA-Z\s]*)\s*[:|]?\s*([\d\.]+)\s*(RPM|rad/s|deg/s)', line, re.I)
                if s_match:
                    specs.append({
                        "name": s_match.group(1).strip(),
                        "value_raw": s_match.group(2).strip(),
                        "unit_raw": s_match.group(3).strip(),
                        "condition": "no load" if "no load" in line.lower() else "rated"
                    })
            return {"specs": specs}
        
        # 3. Query Expansion Logic
        if "expand question" in prompt_lower or "search intent" in prompt_lower:
            return {
                "original_query": prompt,
                "normalized_units": "converted units to SI",
                "expanded_abbreviations": "expanded technical acronyms",
                "is_numeric_comparison": any(w in prompt_lower for w in ["at least", "more than", "greater than", "under", "between", "produce"]),
                "target_spec_name": "torque" if "torque" in prompt_lower else "voltage" if "voltage" in prompt_lower else "current" if "current" in prompt_lower else None,
                "min_value_si": 2.942 if "30" in prompt and "kg" in prompt_lower else None,
                "max_value_si": None,
                "unit_si": "N*m" if "torque" in prompt_lower or "kg" in prompt_lower else None
            }

        # 4. Candidate Reranking
        if "score relevance" in prompt_lower or "rerank" in prompt_lower:
            return {"scores": [0.95, 0.90, 0.85, 0.80, 0.75, 0.70]}

        return {"status": "ok", "message": "Mock JSON response"}

    def generate_text(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        return "Based on the provided datasheet context, the specification details are verified and grounded in the source documents."
