import sys
import yaml
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.app.config import settings
from backend.app.retrieval.hybrid import retriever

def run_eval():
    yaml_path = settings.BASE_DIR / "app/evaluation/test_questions.yaml"
    with open(yaml_path, "r") as f:
        tests = yaml.safe_load(f)

    print(f"\n=======================================================")
    print(f"RETRIEVAL EVALUATION HARNESS")
    print(f"Loaded {len(tests)} evaluation benchmark questions")
    print(f"=======================================================\n")

    hits = 0
    total = len(tests)

    for t in tests:
        q_id = t["id"]
        q_text = t["question"]
        expected_part = t["expected_part_number"]

        result = retriever.retrieve(q_text, top_k_final=8)
        retrieved_chunks = result["retrieved_chunks"]

        # Check if any retrieved chunk contains the expected part number or spec text
        found_hit = False
        for chk in retrieved_chunks:
            part = chk.get("part_number") or ""
            content = chk.get("content", "")
            if expected_part.lower() in part.lower() or expected_part.lower() in content.lower():
                found_hit = True
                break

        if found_hit:
            hits += 1
            status = "[PASS]"
        else:
            status = "[FAIL]"

        print(f"Q{q_id:02d}: {status} '{q_text}'")

    hit_rate = (hits / total) * 100
    print(f"\n=======================================================")
    print(f"EVALUATION RESULT: Hit Rate @ Top-8: {hit_rate:.1f}% ({hits}/{total})")
    print(f"=======================================================\n")

if __name__ == "__main__":
    run_eval()
