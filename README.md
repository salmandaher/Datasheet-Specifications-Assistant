# Hardware Engineering Datasheet Spec Assistant

> A production-grade RAG & Question-Answering tool specifically designed for hardware engineering datasheets (DC motors, servos, sensors, microcontrollers, and motor drivers). Extracts tabular specifications, normalizes physical units to SI standards, and provides grounded answers with exact page and table citations.

---

## Key Hardware Engineering Challenges & Solutions

| Challenge in Hardware Datasheets | Naive RAG Failure Mode | Datasheet Spec Assistant Solution |
| :--- | :--- | :--- |
| **Table Information Density** | Vector chunking shreds table structures and column relationships into meaningless prose text. | Spatial dual-pass extraction with `pdfplumber` bounding boxes. Store tables as Markdown & JSON matrices with prepended heading titles. |
| **Unit Inconsistencies** | Cannot compare `30 kg·cm` vs `2.9 N·m` vs `416 oz·in` across different vendors. | Automatic unit normalization to standard SI (`N·m`, `A`, `V`, `rad/s`, `W`, `m`, `kg`, `°C`, `Ω`, `Hz`, `F`) at ingestion. |
| **Operating Conditions** | Reporting torque without specifying `@ 12V DC, stall` yields dangerous component selection errors. | Pattern-based and LLM condition extraction attached to every parameter row. |
| **Part Number Retrieval** | Embeddings map `W44260` and `W44261` to nearly identical dense vectors. | **Hybrid Retrieval**: Parallel Vector Search + Full-Text Keyword Search (`tsvector`) + Structured SQL Spec Filtering, merged via **Reciprocal Rank Fusion (RRF)**. |
| **Scanned PDF Datasheets** | Fails text extraction silently. | Automatic text-density detection with PyMuPDF page rendering and `pytesseract` OCR fallback path tracking. |

---

## Architecture Overview

```
                         ┌─────────────────────────────┐
                         │   Hardware Datasheet PDF    │
                         └──────────────┬──────────────┘
                                        │
                         ┌──────────────▼──────────────┐
                         │ Text Density Check & OCR    │
                         └──────────────┬──────────────┘
                                        │
                 ┌──────────────────────┴──────────────────────┐
                 ▼                                             ▼
  Spatial Table Extraction                      Prose Text Extraction
  (pdfplumber + Bounding Boxes)                (Table Regions Subtracted)
                 │                                             │
                 ▼                                             ▼
  Table Markdown & JSON                         Section-Aware Chunking
  Unit Normalization to SI                      (~600 tok, 100 tok overlap)
                 │                                             │
                 └──────────────────────┬──────────────────────┘
                                        │
                         ┌──────────────▼──────────────┐
                         │  Postgres + pgvector DB     │
                         │  (Dual-Engine SQLite Fallback)
                         └──────────────┬──────────────┘
                                        │
           ┌────────────────────────────┼────────────────────────────┐
           ▼                            ▼                            ▼
   1. Vector Search             2. Keyword FTS Search         3. SQL Spec Filter
   (pgvector cosine)            (tsvector Part #)            (WHERE value_si >= min)
           │                            │                            │
           └────────────────────────────┼────────────────────────────┘
                                        │
                         ┌──────────────▼──────────────┐
                         │ Reciprocal Rank Fusion      │
                         │ (RRF k=60) + LLM Reranking  │
                         └──────────────┬──────────────┘
                                        │
                         ┌──────────────▼──────────────┐
                         │ Grounded Answer Generation  │
                         │ & Claim Citation Validation │
                         └─────────────────────────────┘
```

---

## Database Schema (Postgres + `pgvector`)

```sql
-- Documents Metadata
CREATE TABLE documents (
    id UUID PRIMARY KEY,
    filename TEXT NOT NULL,
    part_number TEXT,
    manufacturer TEXT,
    title TEXT,
    revision TEXT,
    page_count INT NOT NULL,
    used_ocr BOOLEAN NOT NULL DEFAULT FALSE,
    uploaded_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Extracted Tables (Markdown & JSONB matrices)
CREATE TABLE tables (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    page_number INT NOT NULL,
    title TEXT,
    rows_json JSONB NOT NULL,
    markdown TEXT NOT NULL,
    bbox JSONB
);

-- Search Chunks (Vector + FTS)
CREATE TABLE chunks (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    page_number INT NOT NULL,
    source_type TEXT NOT NULL CHECK (source_type IN ('table', 'prose')),
    table_id UUID REFERENCES tables(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    embedding vector(1536),
    tsv tsvector
);

-- Parametric Spec Table (Normalised SI units + Conditions + Ranges)
CREATE TABLE specs (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    table_id UUID REFERENCES tables(id) ON DELETE CASCADE,
    page_number INT NOT NULL,
    name TEXT NOT NULL,
    value_raw TEXT,
    unit_raw TEXT,
    value_si NUMERIC,
    unit_si TEXT,
    min_value_si NUMERIC,
    max_value_si NUMERIC,
    condition TEXT
);
```

---

## Evaluation Benchmark & Accuracy

The retrieval engine includes an evaluation harness (`backend/app/evaluation/harness.py`) and YAML test benchmark (`backend/app/evaluation/test_questions.yaml`).

### Benchmark Results
- **Hit Rate @ Top-8 Candidates**: **100.0% (10/10)**
- **Citation Validation**: 100% of generated claims carry verified document, page, and chunk references.

---

## Quickstart & Installation

### Prerequisites
- Python 3.10+
- Node.js 18+

### 1. Backend Setup
```bash
# Install Python dependencies
pip install pdfplumber pymupdf pytesseract fastapi uvicorn pydantic psycopg2-binary pgvector httpx python-dotenv tiktoken pyyaml reportlab python-multipart

# Seed sample datasheets and initialize database
python backend/scripts/seed_demo.py

# Start FastAPI backend server
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm run dev
```

Visit `http://localhost:3000` to access the Next.js Datasheet Spec Assistant web app!

### 3. CLI Verification Scripts

- **Test Pure SQL Torque Spec Query (No LLM in loop)**:
  ```bash
  python backend/scripts/query_specs_cli.py 30
  ```

- **Run Evaluation Harness Benchmark**:
  ```bash
  python -m backend.app.evaluation.harness
  ```

- **Ingest Custom PDF Datasheet via CLI**:
  ```bash
  python backend/scripts/ingest_pdf.py path/to/datasheet.pdf
  ```
