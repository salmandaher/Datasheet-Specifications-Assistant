from typing import List, Dict, Any
import tiktoken
from backend.app.ingest.table_extractor import TableExtractor

class Chunker:
    def __init__(self):
        try:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        except Exception:
            self.tokenizer = None

    def count_tokens(self, text: str) -> int:
        if self.tokenizer:
            return len(self.tokenizer.encode(text))
        return len(text.split()) * 4 // 3

    def chunk_table(self, table_record: Dict[str, Any], max_tokens: int = 800) -> List[Dict[str, Any]]:
        """
        Chunking rule:
        - A table is never split across chunks if it fits within max_tokens.
        - Rendered as markdown with title prepended.
        - If too large, split row-wise repeating header row in every piece.
        """
        markdown_str = table_record['markdown']
        token_count = self.count_tokens(markdown_str)

        if token_count <= max_tokens:
            return [{
                "document_id": table_record['document_id'],
                "page_number": table_record['page_number'],
                "source_type": "table",
                "table_id": table_record['id'],
                "content": markdown_str
            }]

        # Oversized table: Split by rows with repeated header
        rows = table_record['rows_json']
        if len(rows) <= 2:
            return [{
                "document_id": table_record['document_id'],
                "page_number": table_record['page_number'],
                "source_type": "table",
                "table_id": table_record['id'],
                "content": markdown_str
            }]

        header = rows[0]
        data_rows = rows[1:]
        chunks = []

        current_batch = []
        for r in data_rows:
            current_batch.append(r)
            piece_md = TableExtractor.rows_to_markdown([header] + current_batch, table_record.get('title'))
            if self.count_tokens(piece_md) >= max_tokens:
                chunks.append({
                    "document_id": table_record['document_id'],
                    "page_number": table_record['page_number'],
                    "source_type": "table",
                    "table_id": table_record['id'],
                    "content": piece_md
                })
                current_batch = []

        if current_batch:
            piece_md = TableExtractor.rows_to_markdown([header] + current_batch, table_record.get('title'))
            chunks.append({
                "document_id": table_record['document_id'],
                "page_number": table_record['page_number'],
                "source_type": "table",
                "table_id": table_record['id'],
                "content": piece_md
            })

        return chunks

    def chunk_prose(self, prose_text: str, document_id: str, page_number: int,
                    chunk_size: int = 600, overlap: int = 100) -> List[Dict[str, Any]]:
        """
        Chunking rule:
        - Prose chunks roughly 600 tokens with 100 token overlap.
        - Split on paragraph/section boundaries.
        - Every chunk stores page_number.
        """
        if not prose_text or not prose_text.strip():
            return []

        paragraphs = [p.strip() for p in prose_text.split("\n\n") if p.strip()]
        chunks = []
        
        current_chunk_words = []
        current_tokens = 0

        for para in paragraphs:
            para_tokens = self.count_tokens(para)

            if current_tokens + para_tokens > chunk_size and current_chunk_words:
                content = " ".join(current_chunk_words)
                chunks.append({
                    "document_id": document_id,
                    "page_number": page_number,
                    "source_type": "prose",
                    "table_id": None,
                    "content": content
                })
                
                # Overlap handling
                overlap_words = content.split()[-overlap:]
                current_chunk_words = overlap_words + [para]
                current_tokens = self.count_tokens(" ".join(current_chunk_words))
            else:
                current_chunk_words.append(para)
                current_tokens += para_tokens

        if current_chunk_words:
            content = " ".join(current_chunk_words)
            if len(content.strip()) > 10:
                chunks.append({
                    "document_id": document_id,
                    "page_number": page_number,
                    "source_type": "prose",
                    "table_id": None,
                    "content": content
                })

        return chunks
