import re
from typing import Dict, Any, Optional

class MetadataExtractor:
    @staticmethod
    def extract_document_metadata(first_page_text: str, filename: str) -> Dict[str, Any]:
        """Extract manufacturer, part number, title, and revision from cover page text and filename."""
        text = first_page_text or ""
        
        # 1. Part Number Detection
        part_number = None
        # Match common part number patterns e.g. W44260, HTS-35H, BTS7960, ESP32-WROOM-32
        part_match = re.search(r'\b([A-Z]{2,6}[-\s]?\d{3,6}[A-Z0-9-]*)\b', text)
        if part_match:
            part_number = part_match.group(1).strip()
        else:
            # Fallback from filename
            fn_clean = filename.replace("_", " ").replace("-", " ")
            fn_part = re.search(r'\b([A-Za-z0-9]{3,15})\b', fn_clean)
            if fn_part:
                part_number = fn_part.group(1).strip()

        # 2. Manufacturer Detection
        mfr_keywords = [
            "GraviPower", "Hi-Tec", "Infineon", "Texas Instruments", "STMicroelectronics",
            "Microchip", "Espressif", "SparkFun", "Adafruit", "Pololu", "Maxon", "DFRobot"
        ]
        manufacturer = None
        for mfr in mfr_keywords:
            if re.search(rf'\b{mfr}\b', text, re.IGNORECASE) or re.search(rf'\b{mfr}\b', filename, re.IGNORECASE):
                manufacturer = mfr
                break
        if not manufacturer:
            # First non-empty header line candidate
            lines = [l.strip() for l in text.split("\n") if l.strip()]
            if lines:
                manufacturer = lines[0][:30]

        # 3. Document Title
        lines = [l.strip() for l in text.split("\n") if len(l.strip()) > 5]
        title = lines[0] if lines else filename.replace(".pdf", "")

        # 4. Revision Detection
        rev_match = re.search(r'\b(Rev(?:ision)?\.?\s*[\d\.\w]+|v\d+\.\d+)\b', text, re.IGNORECASE)
        revision = rev_match.group(1) if rev_match else "v1.0"

        return {
            "part_number": part_number or "UNKNOWN",
            "manufacturer": manufacturer or "Generic Hardware",
            "title": title,
            "revision": revision
        }
