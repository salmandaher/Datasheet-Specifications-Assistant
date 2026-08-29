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
        
        # Unit & Spec Extraction Mock Logic
        if "extract specs" in prompt_lower or "specifications" in prompt_lower or "parse" in prompt_lower:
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
        
        # Query Expansion Mock Logic
        if "expand question" in prompt_lower or "query" in prompt_lower:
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

        # Candidate Reranking
        if "score relevance" in prompt_lower or "rerank" in prompt_lower:
            return {"scores": [0.95, 0.90, 0.85, 0.80, 0.75, 0.70]}

        return {"status": "ok", "message": "Mock JSON response"}

    def generate_text(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        return "Based on the provided datasheet context, the specification details are verified and grounded in the source documents."
