import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.app.config import settings
from backend.scripts.ingest_pdf import ingest_pdf

def seed():
    samples_dir = settings.BASE_DIR / "samples"
    pdfs = [
        samples_dir / "TorqueNADO_W44260.pdf",
        samples_dir / "HTS-35H_Servo.pdf",
        samples_dir / "BTS7960_Driver.pdf"
    ]
    for p in pdfs:
        if p.exists():
            ingest_pdf(str(p))

if __name__ == "__main__":
    seed()
