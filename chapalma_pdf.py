"""Read-only PDF extraction and evidence-based question classification."""
from __future__ import annotations
import argparse, json, re
from pathlib import Path
from typing import Any
from pypdf import PdfReader

_DIGIT_MAP = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_START = re.compile(r"^\s*(?:(?:س(?:ؤ|و)ال)\s*)?([0-9]{1,3})\s*[.)ـ:\-、]\s*(.*)$", re.I)

class PDFExtractionError(Exception):
    pass

def normalize_text(value: str) -> str:
    value = value.translate(_DIGIT_MAP).replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ")
    value = re.sub(r"[\u064b-\u065f\u0670]", "", value)
    return re.sub(r"\s+", " ", value).strip().lower()

def extract_pdf(path: str | Path) -> dict[str, Any]:
    source = Path(path)
    if source.suffix.lower() != ".pdf":
        raise PDFExtractionError("ورودی باید فایل PDF باشد.")
    if not source.is_file():
        raise PDFExtractionError("فایل PDF پیدا نشد.")
    try:
        reader = PdfReader(str(source), strict=True)
        if reader.is_encrypted:
            raise PDFExtractionError("PDF رمزگذاری شده است و قابل استخراج نیست.")
        pages = []
        for number, page in enumerate(reader.pages, 1):
            try:
                content = (page.extract_text() or "").strip()
                error = None
            except Exception as exc:
                content, error = "", type(exc).__name__
            pages.append({"page": number, "text": content, "character_count": len(content),
                          "needs_ocr": len(normalize_text(content)) < 30, "extraction_error": error})
    except PDFExtractionError:
        raise
    except Exception as exc:
        raise PDFExtractionError(f"خواندن PDF ناموفق بود: {type(exc).__name__}") from exc
    return {"source_file": source.name, "page_count": len(pages), "pages": pages,
            "ocr_required_pages": [p["page"] for p in pages if p["needs_ocr"]]}

def split_questions(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result, current = [], None
    for page in pages:
        for line in page.get("text", "").splitlines():
            line = line.strip()
            if not line:
                continue
            match = _START.match(line.translate(_DIGIT_MAP))
            if match:
                if current:
                    current["text"] = "\n".join(current.pop("_lines")).strip()
                    result.append(current)
                current = {"number": int(match.group(1)), "start_page": page["page"],
                           "_lines": [match.group(2).strip()] if match.group(2).strip() else []}
            elif current is not None:
                current["_lines"].append(line)
    if current:
        current["text"] = "\n".join(current.pop("_lines")).strip()
        result.append(current)
    return result

def classify_question(question_text: str, catalog: list[dict[str, Any]]) -> dict[str, Any]:
    text = normalize_text(question_text)
    ranked = []
    for item in catalog:
        keys = sorted({normalize_text(str(k)) for k in item.get("keywords", []) if str(k).strip()})
        hits = [key for key in keys if key and key in text]
        ranked.append((len(hits) / len(keys) if keys else 0.0, hits, item))
    ranked.sort(key=lambda row: (row[0], len(row[1])), reverse=True)
    if not ranked or ranked[0][0] < 0.25:
        return {"status": "unclassified", "match_score": 0.0, "evidence": [], "chapter": None, "topic": None}
    score, hits, best = ranked[0]
    if len(ranked) > 1 and ranked[1][0] == score:
        return {"status": "ambiguous", "match_score": round(score, 3), "evidence": hits,
                "chapter": None, "topic": None}
    return {"status": "matched", "confidence": round(score, 3), "evidence": hits,
            "institution": best.get("institution"), "grade": best.get("grade"),
            "subject": best.get("subject"), "book": best.get("book"),
            "chapter": best.get("chapter"), "topic": best.get("topic"),
            "catalog_source": best.get("source"), "catalog_page": best.get("source_page"),
            "catalog_verified": best.get("verified", False)}

def analyze_pdf(pdf_path: str | Path, catalog: list[dict[str, Any]]) -> dict[str, Any]:
    result = extract_pdf(pdf_path)
    result["questions"] = split_questions(result["pages"])
    for question in result["questions"]:
        question["classification"] = classify_question(question["text"], catalog)
    result["question_count"] = len(result["questions"])
    return result

def main() -> int:
    parser = argparse.ArgumentParser(description="استخراج متن PDF و تطبیق سؤال با فهرست کلیدواژه فصل‌ها")
    parser.add_argument("pdf")
    parser.add_argument("--catalog", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    try:
        catalog = json.loads(Path(args.catalog).read_text(encoding="utf-8"))
        if not isinstance(catalog, list):
            raise ValueError("ساختار catalog باید آرایه JSON باشد.")
        output = json.dumps(analyze_pdf(args.pdf, catalog), ensure_ascii=False, indent=2)
        if args.output:
            Path(args.output).write_text(output + "\n", encoding="utf-8")
        else:
            print(output)
    except (OSError, ValueError, json.JSONDecodeError, PDFExtractionError) as exc:
        parser.error(str(exc))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
