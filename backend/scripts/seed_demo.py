import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.app.config import settings
from backend.samples.generate_sample_pdfs import (
    generate_torquenado_pdf,
    generate_servo_pdf,
    generate_driver_pdf,
    generate_stm32_pdf,
    generate_mpu6050_pdf
)
from backend.scripts.ingest_pdf import ingest_pdf

def seed():
    print("[Seed Demo] Generating fresh hardware datasheets...")
    generate_torquenado_pdf()
    generate_servo_pdf()
    generate_driver_pdf()
    generate_stm32_pdf()
    generate_mpu6050_pdf()

    samples_dir = settings.BASE_DIR / "samples"
    pdfs = [
        samples_dir / "TorqueNADO_W44260.pdf",
        samples_dir / "HTS-35H_Servo.pdf",
        samples_dir / "BTS7960_Driver.pdf",
        samples_dir / "STM32F401_MCU.pdf",
        samples_dir / "MPU6050_IMU.pdf"
    ]
    for p in pdfs:
        if p.exists():
            ingest_pdf(str(p))

if __name__ == "__main__":
    seed()
