import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.app.db.database import db
from backend.app.specs.normalizer import UnitNormalizer

def query_torque_motors(min_torque_kgcm: float = 30.0):
    """
    Answers 'which motors in the database produce at least 30 kg·cm'
    purely from the specs table using SQL numeric comparison over value_si,
    with NO LLM in the loop.
    """
    # Convert 30 kg·cm to SI (N·m)
    norm = UnitNormalizer.normalize_spec("torque", str(min_torque_kgcm), "kg·cm")
    min_nm = norm['value_si'] # ~2.942 N·m

    print(f"\n=======================================================")
    print(f"PURE SQL SPEC QUERY (NO LLM IN LOOP)")
    print(f"Target: Motors producing at least {min_torque_kgcm} kg·cm ({min_nm} N·m SI)")
    print(f"=======================================================\n")

    # Execute direct SQL spec filter
    spec_results = db.structured_spec_search("torque", min_val_si=min_nm, unit_si="N*m")

    if not spec_results:
        print("No matching motors found in specs table.")
        return

    print(f"Found {len(spec_results)} matching specification records:\n")
    print(f"{'Part Number':<18} | {'Manufacturer':<18} | {'Spec Name':<22} | {'Raw Value':<12} | {'SI Value (N·m)':<14} | {'Condition':<20}")
    print("-" * 115)

    for s in spec_results:
        part_num = s.get('part_number') or 'UNKNOWN'
        mfr = s.get('manufacturer') or 'Generic'
        name = s.get('name') or ''
        raw_val = f"{s.get('value_raw')} {s.get('unit_raw')}"
        si_val = f"{s.get('value_si')} N*m"
        cond = s.get('condition') or 'None'
        print(f"{part_num:<18} | {mfr:<18} | {name:<22} | {raw_val:<12} | {si_val:<14} | {cond:<20}")

    print("\n=======================================================\n")

if __name__ == "__main__":
    min_torque = float(sys.argv[1]) if len(sys.argv) > 1 else 30.0
    query_torque_motors(min_torque)
