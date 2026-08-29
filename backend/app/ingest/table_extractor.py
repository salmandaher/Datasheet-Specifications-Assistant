import re
from typing import List, Dict, Any, Tuple, Optional

class TableExtractor:
    @staticmethod
    def extract_page_tables(plumber_page, page_num: int) -> List[Dict[str, Any]]:
        """Extract tables from a single pdfplumber page with title detection, markdown formatting, and bounding box."""
        extracted_tables = []
        tables = plumber_page.find_tables()
        
        # Get page height/width for bbox normalization
        page_width = float(plumber_page.width)
        page_height = float(plumber_page.height)

        for i, table_obj in enumerate(tables):
            raw_table = table_obj.extract()
            if not raw_table or len(raw_table) < 2:
                continue

            bbox = table_obj.bbox # (x0, top, x1, bottom)
            normalized_bbox = [
                round(bbox[0] / page_width, 4),
                round(bbox[1] / page_height, 4),
                round(bbox[2] / page_width, 4),
                round(bbox[3] / page_height, 4)
            ]

            # Clean matrix cells
            clean_rows = []
            for row in raw_table:
                clean_row = [str(cell).strip().replace("\n", " ") if cell is not None else "" for cell in row]
                if any(clean_row):
                    clean_rows.append(clean_row)

            if len(clean_rows) < 2:
                continue

            # Detect preceding heading / caption title
            title = TableExtractor._find_preceding_heading(plumber_page, bbox[1])
            if not title:
                title = f"Table {i+1} (Page {page_num})"

            # Render Markdown table
            markdown_table = TableExtractor.rows_to_markdown(clean_rows, title)

            extracted_tables.append({
                "page_number": page_num,
                "title": title,
                "rows_json": clean_rows,
                "markdown": markdown_table,
                "bbox": normalized_bbox,
                "raw_bbox": bbox
            })

        return extracted_tables

    @staticmethod
    def _find_preceding_heading(plumber_page, table_top: float) -> Optional[str]:
        """Scan text blocks above table_top to find the nearest preceding heading/title."""
        try:
            words = plumber_page.extract_words()
            # Words above table top within 60 points
            above_words = [w for w in words if w['top'] < table_top and (table_top - w['top']) < 70]
            if not above_words:
                return None
            
            # Sort by top coordinate descending (closest to table top first)
            above_words.sort(key=lambda w: w['top'], reverse=True)
            
            # Group words by line (similar top y coordinate)
            lines = {}
            for w in above_words:
                line_key = round(w['top'] / 3) * 3
                if line_key not in lines:
                    lines[line_key] = []
                lines[line_key].append(w['text'])

            # Return the line text closest to the table top that looks like a title/caption
            for line_y in sorted(lines.keys(), reverse=True):
                line_text = " ".join(lines[line_y]).strip()
                if len(line_text) > 3 and not line_text.lower().startswith("page"):
                    return line_text
        except Exception:
            pass
        return None

    @staticmethod
    def rows_to_markdown(rows: List[List[str]], title: Optional[str] = None) -> str:
        """Convert matrix of rows into formatted markdown table string with prepended title."""
        if not rows:
            return ""
        
        md_lines = []
        if title:
            md_lines.append(f"### {title}\n")

        headers = rows[0]
        md_lines.append("| " + " | ".join(headers) + " |")
        md_lines.append("| " + " | ".join(["---"] * len(headers)) + " |")

        for row in rows[1:]:
            # Pad row if missing trailing cells
            padded_row = row + [""] * (len(headers) - len(row))
            md_lines.append("| " + " | ".join(padded_row[:len(headers)]) + " |")

        return "\n".join(md_lines)

    @staticmethod
    def extract_prose_excluding_tables(plumber_page, table_bboxes: List[Tuple[float, float, float, float]]) -> str:
        """Extract text from page while masking out bounding boxes occupied by tables."""
        if not table_bboxes:
            return plumber_page.extract_text() or ""

        # Crop non-table regions or filter words outside table bboxes
        words = plumber_page.extract_words()
        prose_words = []
        
        for w in words:
            w_box = (w['x0'], w['top'], w['x1'], w['bottom'])
            is_inside_table = False
            for t_box in table_bboxes:
                # Check overlap
                if not (w_box[2] < t_box[0] or w_box[0] > t_box[2] or w_box[3] < t_box[1] or w_box[1] > t_box[3]):
                    is_inside_table = True
                    break
            if not is_inside_table:
                prose_words.append(w['text'])

        return " ".join(prose_words)
