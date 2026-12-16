# ChapAlma PDF archive MVP

Read-only first step toward the exam-PDF archive. It is isolated from Telegram,
the live bot, production databases, and servers.

## Capabilities
- Extracts text page-by-page from text-based PDFs using pypdf.
- Flags pages with little extractable text as likely needing OCR.
- Splits at recognizable numbered question headings.
- Matches questions against a supplied JSON keyword catalog.
- Returns status, a keyword match score (not a calibrated probability), matched
  keywords, and catalog provenance. Weak matches are unclassified; tied best
  matches are ambiguous.

## Limitations
- OCR is not implemented. Scanned pages are flagged, not treated as extracted.
- Question splitting is heuristic; columns, formulas, tables, and unusual
  numbering require validation on real exams.
- Chapter matching is keyword-based, not semantic AI. The example catalog is
  illustrative, unverified, and must not be used as authoritative classification.
- Catalog entries should include source, source_page, and verified metadata.
- Input PDFs are opened read-only and never modified.

## Run
Install requirements, then:
```bash
python chapalma_pdf.py "path/to/exam.pdf" --catalog pdf_chapter_catalog.example.json --output analysis.json
```

Populate the catalog only from verified textbook sources. Use null or
"نامشخص" for unknown metadata; preserve source/provenance for every entry.
