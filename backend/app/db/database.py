import os
import json
import math
import sqlite3
import uuid
from typing import List, Dict, Any, Optional, Tuple
import psycopg2
from psycopg2.extras import RealDictCursor
from backend.app.config import settings

class Database:
    def __init__(self, db_url: Optional[str] = None):
        self.db_url = db_url or settings.DATABASE_URL
        self.use_postgres = False
        self.sqlite_path = settings.STORAGE_DIR / "datasheets.db"
        self._init_db()

    def _init_db(self):
        # Try Postgres first if DATABASE_URL is valid
        if self.db_url and "localhost" in self.db_url or "supabase" in self.db_url or "neon" in self.db_url:
            try:
                conn = psycopg2.connect(self.db_url)
                cursor = conn.cursor()
                with open(settings.BASE_DIR / "app/db/schema.sql", "r") as f:
                    cursor.execute(f.read())
                conn.commit()
                cursor.close()
                conn.close()
                self.use_postgres = True
                print("[DB] Initialized Postgres with pgvector successfully.")
                return
            except Exception as e:
                print(f"[DB] Postgres connection failed ({e}). Falling back to SQLite local storage.")

        # Fallback to SQLite
        self.use_postgres = False
        conn = sqlite3.connect(self.sqlite_path)
        cursor = conn.cursor()
        cursor.executescript("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                part_number TEXT,
                manufacturer TEXT,
                title TEXT,
                revision TEXT,
                page_count INTEGER NOT NULL,
                used_ocr INTEGER NOT NULL DEFAULT 0,
                uploaded_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS pages (
                id TEXT PRIMARY KEY,
                document_id TEXT,
                page_number INTEGER NOT NULL,
                raw_text TEXT,
                image_path TEXT,
                FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS tables (
                id TEXT PRIMARY KEY,
                document_id TEXT,
                page_number INTEGER NOT NULL,
                title TEXT,
                rows_json TEXT NOT NULL,
                markdown TEXT NOT NULL,
                bbox TEXT,
                FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS chunks (
                id TEXT PRIMARY KEY,
                document_id TEXT,
                page_number INTEGER NOT NULL,
                source_type TEXT NOT NULL,
                table_id TEXT,
                content TEXT NOT NULL,
                embedding TEXT,
                FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                content, chunk_id UNINDEXED, part_number UNINDEXED
            );

            CREATE TABLE IF NOT EXISTS specs (
                id TEXT PRIMARY KEY,
                document_id TEXT,
                table_id TEXT,
                page_number INTEGER NOT NULL,
                name TEXT NOT NULL,
                value_raw TEXT,
                unit_raw TEXT,
                value_si REAL,
                unit_si TEXT,
                min_value_si REAL,
                max_value_si REAL,
                condition TEXT,
                FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE
            );
        """)
        conn.commit()
        conn.close()
        print(f"[DB] Initialized SQLite database at {self.sqlite_path}")

    def get_connection(self):
        if self.use_postgres:
            return psycopg2.connect(self.db_url)
        else:
            return sqlite3.connect(self.sqlite_path)

    # --- Document Operations ---
    def insert_document(self, doc_data: Dict[str, Any]) -> str:
        doc_id = doc_data.get("id", str(uuid.uuid4()))
        conn = self.get_connection()
        cursor = conn.cursor()
        if self.use_postgres:
            cursor.execute("""
                INSERT INTO documents (id, filename, part_number, manufacturer, title, revision, page_count, used_ocr)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (doc_id, doc_data['filename'], doc_data.get('part_number'), doc_data.get('manufacturer'),
                  doc_data.get('title'), doc_data.get('revision'), doc_data['page_count'], doc_data.get('used_ocr', False)))
        else:
            cursor.execute("""
                INSERT INTO documents (id, filename, part_number, manufacturer, title, revision, page_count, used_ocr)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (doc_id, doc_data['filename'], doc_data.get('part_number'), doc_data.get('manufacturer'),
                  doc_data.get('title'), doc_data.get('revision'), doc_data['page_count'], 1 if doc_data.get('used_ocr') else 0))
        conn.commit()
        conn.close()
        return doc_id

    def list_documents(self) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        if self.use_postgres:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT d.*, 
                       (SELECT COUNT(*) FROM specs s WHERE s.document_id = d.id) as spec_count,
                       (SELECT COUNT(*) FROM tables t WHERE t.document_id = d.id) as table_count
                FROM documents d ORDER BY uploaded_at DESC
            """)
            rows = [dict(r) for r in cursor.fetchall()]
        else:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT d.*, 
                       (SELECT COUNT(*) FROM specs s WHERE s.document_id = d.id) as spec_count,
                       (SELECT COUNT(*) FROM tables t WHERE t.document_id = d.id) as table_count
                FROM documents d ORDER BY uploaded_at DESC
            """)
            rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        if self.use_postgres:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("SELECT * FROM documents WHERE id = %s", (doc_id,))
            res = cursor.fetchone()
            row = dict(res) if res else None
        else:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM documents WHERE id = ?", (doc_id,))
            res = cursor.fetchone()
            row = dict(res) if res else None
        conn.close()
        return row

    def delete_document(self, doc_id: str):
        conn = self.get_connection()
        cursor = conn.cursor()
        if self.use_postgres:
            cursor.execute("DELETE FROM documents WHERE id = %s", (doc_id,))
        else:
            cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
            cursor.execute("DELETE FROM pages WHERE document_id = ?", (doc_id,))
            cursor.execute("DELETE FROM tables WHERE document_id = ?", (doc_id,))
            cursor.execute("DELETE FROM chunks WHERE document_id = ?", (doc_id,))
            cursor.execute("DELETE FROM specs WHERE document_id = ?", (doc_id,))
        conn.commit()
        conn.close()

    # --- Page Operations ---
    def insert_page(self, page_data: Dict[str, Any]) -> str:
        page_id = page_data.get("id", str(uuid.uuid4()))
        conn = self.get_connection()
        cursor = conn.cursor()
        if self.use_postgres:
            cursor.execute("""
                INSERT INTO pages (id, document_id, page_number, raw_text, image_path)
                VALUES (%s, %s, %s, %s, %s)
            """, (page_id, page_data['document_id'], page_data['page_number'], page_data.get('raw_text'), page_data.get('image_path')))
        else:
            cursor.execute("""
                INSERT INTO pages (id, document_id, page_number, raw_text, image_path)
                VALUES (?, ?, ?, ?, ?)
            """, (page_id, page_data['document_id'], page_data['page_number'], page_data.get('raw_text'), page_data.get('image_path')))
        conn.commit()
        conn.close()
        return page_id

    def get_pages_for_doc(self, doc_id: str) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        if self.use_postgres:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("SELECT * FROM pages WHERE document_id = %s ORDER BY page_number", (doc_id,))
            rows = [dict(r) for r in cursor.fetchall()]
        else:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM pages WHERE document_id = ? ORDER BY page_number", (doc_id,))
            rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    # --- Table Operations ---
    def insert_table(self, table_data: Dict[str, Any]) -> str:
        table_id = table_data.get("id", str(uuid.uuid4()))
        rows_json_str = json.dumps(table_data['rows_json'])
        bbox_str = json.dumps(table_data.get('bbox', []))
        conn = self.get_connection()
        cursor = conn.cursor()
        if self.use_postgres:
            cursor.execute("""
                INSERT INTO tables (id, document_id, page_number, title, rows_json, markdown, bbox)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (table_id, table_data['document_id'], table_data['page_number'], table_data.get('title'),
                  rows_json_str, table_data['markdown'], bbox_str))
        else:
            cursor.execute("""
                INSERT INTO tables (id, document_id, page_number, title, rows_json, markdown, bbox)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (table_id, table_data['document_id'], table_data['page_number'], table_data.get('title'),
                  rows_json_str, table_data['markdown'], bbox_str))
        conn.commit()
        conn.close()
        return table_id

    def get_tables_for_doc(self, doc_id: str) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        if self.use_postgres:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("SELECT * FROM tables WHERE document_id = %s ORDER BY page_number", (doc_id,))
            rows = [dict(r) for r in cursor.fetchall()]
        else:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tables WHERE document_id = ? ORDER BY page_number", (doc_id,))
            rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        for r in rows:
            if isinstance(r.get('rows_json'), str):
                r['rows_json'] = json.loads(r['rows_json'])
            if isinstance(r.get('bbox'), str):
                r['bbox'] = json.loads(r['bbox'])
        return rows

    # --- Chunk Operations ---
    def insert_chunk(self, chunk_data: Dict[str, Any]) -> str:
        chunk_id = chunk_data.get("id", str(uuid.uuid4()))
        embedding = chunk_data.get("embedding", [])
        conn = self.get_connection()
        cursor = conn.cursor()
        if self.use_postgres:
            cursor.execute("""
                INSERT INTO chunks (id, document_id, page_number, source_type, table_id, content, embedding, tsv)
                VALUES (%s, %s, %s, %s, %s, %s, %s, to_tsvector('english', %s))
            """, (chunk_id, chunk_data['document_id'], chunk_data['page_number'], chunk_data['source_type'],
                  chunk_data.get('table_id'), chunk_data['content'], embedding, chunk_data['content']))
        else:
            emb_str = json.dumps(embedding)
            cursor.execute("""
                INSERT INTO chunks (id, document_id, page_number, source_type, table_id, content, embedding)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (chunk_id, chunk_data['document_id'], chunk_data['page_number'], chunk_data['source_type'],
                  chunk_data.get('table_id'), chunk_data['content'], emb_str))
            # Insert into SQLite FTS table
            doc = self.get_document(chunk_data['document_id'])
            part_num = doc.get('part_number', '') if doc else ''
            cursor.execute("""
                INSERT INTO chunks_fts (content, chunk_id, part_number) VALUES (?, ?, ?)
            """, (chunk_data['content'], chunk_id, part_num))
        conn.commit()
        conn.close()
        return chunk_id

    # --- Spec Operations ---
    def insert_spec(self, spec_data: Dict[str, Any]) -> str:
        spec_id = spec_data.get("id", str(uuid.uuid4()))
        conn = self.get_connection()
        cursor = conn.cursor()
        if self.use_postgres:
            cursor.execute("""
                INSERT INTO specs (id, document_id, table_id, page_number, name, value_raw, unit_raw, value_si, unit_si, min_value_si, max_value_si, condition)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (spec_id, spec_data['document_id'], spec_data.get('table_id'), spec_data['page_number'],
                  spec_data['name'], spec_data.get('value_raw'), spec_data.get('unit_raw'),
                  spec_data.get('value_si'), spec_data.get('unit_si'),
                  spec_data.get('min_value_si'), spec_data.get('max_value_si'),
                  spec_data.get('condition')))
        else:
            cursor.execute("""
                INSERT INTO specs (id, document_id, table_id, page_number, name, value_raw, unit_raw, value_si, unit_si, min_value_si, max_value_si, condition)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (spec_id, spec_data['document_id'], spec_data.get('table_id'), spec_data['page_number'],
                  spec_data['name'], spec_data.get('value_raw'), spec_data.get('unit_raw'),
                  spec_data.get('value_si'), spec_data.get('unit_si'),
                  spec_data.get('min_value_si'), spec_data.get('max_value_si'),
                  spec_data.get('condition')))
        conn.commit()
        conn.close()
        return spec_id

    # --- Search Methods for Hybrid Retrieval ---
    def vector_search(self, query_embedding: List[float], top_k: int = 20) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        if self.use_postgres:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT c.*, d.filename, d.part_number, d.manufacturer,
                       1 - (c.embedding <=> %s::vector) as score
                FROM chunks c
                JOIN documents d ON c.document_id = d.id
                ORDER BY c.embedding <=> %s::vector ASC
                LIMIT %s
            """, (query_embedding, query_embedding, top_k))
            results = [dict(r) for r in cursor.fetchall()]
        else:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT c.*, d.filename, d.part_number, d.manufacturer
                FROM chunks c
                JOIN documents d ON c.document_id = d.id
            """)
            rows = cursor.fetchall()
            results = []
            for r in rows:
                row_dict = dict(r)
                emb = json.loads(row_dict['embedding']) if row_dict.get('embedding') else []
                score = self._cosine_similarity(query_embedding, emb) if emb else 0.0
                row_dict['score'] = score
                results.append(row_dict)
            results = sorted(results, key=lambda x: x['score'], reverse=True)[:top_k]
        conn.close()
        return results

    def keyword_search(self, query_text: str, top_k: int = 20) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        if self.use_postgres:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT c.*, d.filename, d.part_number, d.manufacturer,
                       ts_rank(c.tsv, plainto_tsquery('english', %s)) as score
                FROM chunks c
                JOIN documents d ON c.document_id = d.id
                WHERE c.tsv @@ plainto_tsquery('english', %s)
                ORDER BY score DESC
                LIMIT %s
            """, (query_text, query_text, top_k))
            results = [dict(r) for r in cursor.fetchall()]
        else:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            # FTS5 search
            clean_query = " OR ".join([f'"{token}"' for token in query_text.replace("-", " ").split()])
            try:
                cursor.execute("""
                    SELECT c.*, d.filename, d.part_number, d.manufacturer, fts.rank as score
                    FROM chunks_fts fts
                    JOIN chunks c ON fts.chunk_id = c.id
                    JOIN documents d ON c.document_id = d.id
                    WHERE chunks_fts MATCH ?
                    ORDER BY fts.rank ASC
                    LIMIT ?
                """, (clean_query, top_k))
                results = [dict(r) for r in cursor.fetchall()]
            except Exception:
                # Substring fallback search
                words = query_text.lower().split()
                cursor.execute("""
                    SELECT c.*, d.filename, d.part_number, d.manufacturer
                    FROM chunks c
                    JOIN documents d ON c.document_id = d.id
                """)
                all_chunks = [dict(r) for r in cursor.fetchall()]
                results = []
                for chk in all_chunks:
                    score = sum(1 for w in words if w in chk['content'].lower())
                    if score > 0:
                        chk['score'] = score
                        results.append(chk)
                results = sorted(results, key=lambda x: x['score'], reverse=True)[:top_k]
        conn.close()
        return results

    def structured_spec_search(self, spec_name_contains: str, min_val_si: Optional[float] = None,
                               max_val_si: Optional[float] = None, unit_si: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        query = """
            SELECT s.*, d.filename, d.part_number, d.manufacturer, c.id as chunk_id, c.content as chunk_content
            FROM specs s
            JOIN documents d ON s.document_id = d.id
            LEFT JOIN chunks c ON s.table_id = c.table_id
            WHERE LOWER(s.name) LIKE %s
        """ if self.use_postgres else """
            SELECT s.*, d.filename, d.part_number, d.manufacturer, c.id as chunk_id, c.content as chunk_content
            FROM specs s
            JOIN documents d ON s.document_id = d.id
            LEFT JOIN chunks c ON s.table_id = c.table_id
            WHERE LOWER(s.name) LIKE ?
        """
        params = [f"%{spec_name_contains.lower()}%"]

        if min_val_si is not None:
            if self.use_postgres:
                query += " AND (s.value_si >= %s OR s.max_value_si >= %s)"
            else:
                query += " AND (s.value_si >= ? OR s.max_value_si >= ?)"
            params.extend([min_val_si, min_val_si])

        if max_val_si is not None:
            if self.use_postgres:
                query += " AND (s.value_si <= %s OR s.min_value_si <= %s)"
            else:
                query += " AND (s.value_si <= ? OR s.min_value_si <= ?)"
            params.extend([max_val_si, max_val_si])

        if unit_si:
            if self.use_postgres:
                query += " AND LOWER(s.unit_si) = %s"
            else:
                query += " AND LOWER(s.unit_si) = ?"
            params.append(unit_si.lower())

        if self.use_postgres:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute(query, params)
            results = [dict(r) for r in cursor.fetchall()]
        else:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(query, params)
            results = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return results

    @staticmethod
    def _cosine_similarity(v1: List[float], v2: List[float]) -> float:
        if not v1 or not v2 or len(v1) != len(v2):
            return 0.0
        dot = sum(a * b for a, b in zip(v1, v2))
        norm1 = math.sqrt(sum(a * a for a in v1))
        norm2 = math.sqrt(sum(b * b for b in v2))
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return dot / (norm1 * norm2)

db = Database()
