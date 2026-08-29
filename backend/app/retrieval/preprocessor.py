import re
from typing import Dict, Any
from backend.app.llm.client_factory import llm_client
from backend.app.specs.normalizer import UnitNormalizer

class QueryPreprocessor:
    """Preprocesses and expands search query, normalizing units and identifying query intent."""

    @staticmethod
    def preprocess_query(query: str) -> Dict[str, Any]:
        query_lower = query.lower()

        # Acronym expansions
        acronyms = {
            "rpm": "rotations per minute speed",
            "pwm": "pulse width modulation control",
            "adc": "analog to digital converter",
            "gpio": "general purpose input output",
            "i2c": "inter-integrated circuit bus",
            "spi": "serial peripheral interface"
        }

        expanded_terms = []
        for acr, exp in acronyms.items():
            if re.search(rf'\b{acr}\b', query_lower):
                expanded_terms.append(exp)

        # Detect numeric filtering intent
        is_comparison = any(w in query_lower for w in [
            "at least", "more than", "greater than", "exceed", "under", "less than", "between", "compare", "produce"
        ])

        target_spec_name = None
        min_val_si = None
        max_val_si = None
        unit_si = None

        # Detect torque queries e.g. "at least 30 kg·cm" or "more than 2 N·m"
        t_match = re.search(r'(?:at least|more than|>=|>|produce[s]?|over)\s*([\d\.]+)\s*(kg[f]?·cm|kg·cm|N·m|mN·m|oz·in|lb·in)', query, re.I)
        if t_match:
            target_spec_name = "torque"
            val = float(t_match.group(1))
            unit = t_match.group(2)
            norm = UnitNormalizer.normalize_spec("torque", str(val), unit)
            min_val_si = norm['value_si']
            unit_si = norm['unit_si']

        # LLM expansion log
        expansion_info = {
            "original_query": query,
            "expanded_query": f"{query} {' '.join(expanded_terms)}".strip(),
            "is_comparison": is_comparison,
            "target_spec_name": target_spec_name,
            "min_val_si": min_val_si,
            "max_val_si": max_val_si,
            "unit_si": unit_si
        }

        print(f"[Query Preprocessor Log] Expanded query: {expansion_info}")
        return expansion_info
