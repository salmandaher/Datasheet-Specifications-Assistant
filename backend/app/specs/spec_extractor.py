from typing import List, Dict, Any
from backend.app.db.database import db
from backend.app.llm.client_factory import llm_client
from backend.app.specs.normalizer import UnitNormalizer

class SpecExtractor:
    @staticmethod
    def extract_specs_from_table(table_record: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Parse structured table into normalized specs using LLM + rule fallback with strict validation."""
        markdown = table_record['markdown']
        title = table_record.get('title', 'Specification Table')
        doc_id = table_record['document_id']
        table_id = table_record['id']
        page_num = table_record['page_number']

        prompt = f"""
Extract specs and specifications from this hardware datasheet table.
Table Title: {title}
Table Markdown:
{markdown}

Return a strict JSON object matching this schema:
{{
  "specs": [
    {{
      "name": "Parameter Name",
      "value_raw": "Raw value string",
      "unit_raw": "Raw unit",
      "condition": "Condition if specified"
    }}
  ]
}}
"""

        raw_specs = []
        try:
            res = llm_client.generate_json(prompt)
            raw_specs = res.get("specs", [])
        except Exception as e:
            print(f"[Spec Extraction Warning] LLM spec parse failed on table {table_id}: {e}")

        # Direct table row fallback parser if LLM returned 0 rows
        if not raw_specs and table_record.get("rows_json"):
            rows = table_record["rows_json"]
            if len(rows) > 1:
                # Assuming standard matrix [Name, Value, Unit, Condition]
                for r in rows[1:]:
                    if len(r) >= 2:
                        name = r[0]
                        val = r[1]
                        unit = r[2] if len(r) > 2 else ""
                        cond = r[3] if len(r) > 3 else None
                        raw_specs.append({
                            "name": name,
                            "value_raw": val,
                            "unit_raw": unit,
                            "condition": cond
                        })

        validated_specs = []
        for raw in raw_specs:
            name = raw.get("name")
            value_raw = raw.get("value_raw")
            if not name or not value_raw:
                continue

            unit_raw = raw.get("unit_raw", "")
            condition = raw.get("condition")

            # Perform SI normalisation
            normalized = UnitNormalizer.normalize_spec(name, str(value_raw), str(unit_raw), condition)

            spec_record = {
                "document_id": doc_id,
                "table_id": table_id,
                "page_number": page_num,
                "name": normalized['name'],
                "value_raw": normalized['value_raw'],
                "unit_raw": normalized['unit_raw'],
                "value_si": normalized['value_si'],
                "unit_si": normalized['unit_si'],
                "min_value_si": normalized['min_value_si'],
                "max_value_si": normalized['max_value_si'],
                "condition": normalized['condition']
            }

            spec_id = db.insert_spec(spec_record)
            spec_record["id"] = spec_id
            validated_specs.append(spec_record)

        return validated_specs
