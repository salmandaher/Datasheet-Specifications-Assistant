import os
from pathlib import Path
from typing import List, Dict, Any, Tuple
import fitz  # PyMuPDF
import pdfplumber
import pytesseract
from PIL import Image
from backend.app.config import settings

class PDFParser:
    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        self.doc_pymupdf = fitz.open(str(self.pdf_path))
        self.doc_plumber = pdfplumber.open(str(self.pdf_path))
        self.page_count = len(self.doc_pymupdf)

    def check_text_layer(self) -> bool:
        """Check if PDF has usable text layer across its pages."""
        total_chars = 0
        for page in self.doc_plumber.pages[:min(5, self.page_count)]:
            text = page.extract_text() or ""
            total_chars += len(text.strip())
        avg_chars = total_chars / max(1, min(5, self.page_count))
        # If average text length per page is under 40 characters, treat as scanned PDF
        return avg_chars > 40

    def render_page_image(self, page_num: int, output_dir: Path, dpi: int = 200) -> str:
        """Render PyMuPDF page as a PNG image for UI rendering and citation bounding box highlights."""
        output_dir.mkdir(parents=True, exist_ok=True)
        page = self.doc_pymupdf[page_num - 1]
        pix = page.get_pixmap(dpi=dpi)
        img_filename = f"{self.pdf_path.stem}_page_{page_num}.png"
        img_path = output_dir / img_filename
        pix.save(str(img_path))
        return str(img_path)

    def run_ocr_page(self, page_num: int) -> str:
        """Run OCR fallback on page rendering."""
        page = self.doc_pymupdf[page_num - 1]
        pix = page.get_pixmap(dpi=300)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        try:
            text = pytesseract.image_to_string(img)
            return text.strip()
        except Exception as e:
            print(f"[OCR Warning] pytesseract not available or failed ({e}). Returning extracted layout text.")
            return page.get_text().strip()

    def close(self):
        self.doc_plumber.close()
        self.doc_pymupdf.close()
