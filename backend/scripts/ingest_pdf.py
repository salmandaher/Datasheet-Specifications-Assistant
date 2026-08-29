import sys
import os
import json
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.app.config import settings
from backend.app.db.database import db
from backend.app.ingest.pdf_parser import PDFParser
from backend.app.ingest.table_extractor import TableExtractor
from backend.app.ingest.metadata_extractor import MetadataExtractor
from backend.app.ingest.chunker import Chunker
from backend.app.specs.spec_extractor import SpecExtractor
from backend.app.llm.client_factory import llm_client

def ingest_pdf(pdf_path_str: str):
    pdf_path = Path(pdf_path_str)
    if not pdf_path.exists():
        print(f"[Error] File not found: {pdf_path_str}")
        sys.exit(1)

    print(f"\n=======================================================")
    print(f"Ingesting PDF: {pdf_path.name}")
    print(f"=======================================================\n")

    parser = PDFParser(str(pdf_path))
    has_text_layer = parser.check_text_layer()
    used_ocr = not has_text_layer
    print(f"[Step 1] Text Layer Detection: {'Usable Text Layer Found' if has_text_layer else 'Scanned PDF - Using OCR Fallback'}")

    first_page_text = parser.doc_plumber.pages[0].extract_text() if has_text_layer else parser.run_ocr_page(1)
    meta = MetadataExtractor.extract_document_metadata(first_page_text, pdf_path.name)
    print(f"[Step 2] Extracted Metadata:")
    print(f"  • Part Number:  {meta['part_number']}")
    print(f"  • Manufacturer: {meta['manufacturer']}")
    print(f"  • Title:        {meta['title']}")
    print(f"  • Revision:     {meta['revision']}")
    print(f"  • Page Count:   {parser.page_count}")

    # Insert document record
    doc_id = db.insert_document({
        "filename": pdf_path.name,
        "part_number": meta['part_number'],
        "manufacturer": meta['manufacturer'],
        "title": meta['title'],
        "revision": meta['revision'],
        "page_count": parser.page_count,
        "used_ocr": used_ocr
    })

    chunker = Chunker()
    all_tables = []
    all_chunks = []

    # Process pages
    for page_num in range(1, parser.page_count + 1):
        print(f"\n--- Processing Page {page_num}/{parser.page_count} ---")
        
        # Render & store page image for visual citations
        img_path = parser.render_page_image(page_num, settings.STORAGE_DIR / "pages")
        
        plumber_page = parser.doc_plumber.pages[page_num - 1]
        
        # Extract Tables
        tables = TableExtractor.extract_page_tables(plumber_page, page_num)
        print(f"  • Found {len(tables)} tables")

        table_bboxes = []
        for t in tables:
            t["document_id"] = doc_id
            table_id = db.insert_table(t)
            t["id"] = table_id
            all_tables.append(t)
            table_bboxes.append(t["raw_bbox"])

            # Print table markdown for visual verification
            print(f"\n[EXTRACTED TABLE VERIFICATION - Page {page_num}]:")
            print(t["markdown"])
            print("-" * 50)

            # Chunk table
            tbl_chunks = chunker.chunk_table(t)
            for chk in tbl_chunks:
                chk["embedding"] = llm_client.get_embedding(chk["content"])
                db.insert_chunk(chk)
                all_chunks.append(chk)

            # Extract specs from table (Phase 2 population)
            specs = SpecExtractor.extract_specs_from_table(t)
            print(f"  • Extracted {len(specs)} normalised specification parameters.")

        # Extract Prose text excluding table regions
        if has_text_layer:
            prose_text = TableExtractor.extract_prose_excluding_tables(plumber_page, table_bboxes)
        else:
            prose_text = parser.run_ocr_page(page_num)

        # Insert page record
        db.insert_page({
            "document_id": doc_id,
            "page_number": page_num,
            "raw_text": prose_text,
            "image_path": img_path
        })

        # Chunk prose
        prose_chunks = chunker.chunk_prose(prose_text, doc_id, page_num)
        for chk in prose_chunks:
            chk["embedding"] = llm_client.get_embedding(chk["content"])
            db.insert_chunk(chk)
            all_chunks.append(chk)

    parser.close()
    print(f"\n=======================================================")
    print(f"SUCCESS: Ingested '{pdf_path.name}'")
    print(f"  • Tables Extracted: {len(all_tables)}")
    print(f"  • Total Search Chunks: {len(all_chunks)}")
    print(f"=======================================================\n")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python backend/scripts/ingest_pdf.py <path_to_pdf>")
        sys.exit(1)
    ingest_pdf(sys.argv[1])
