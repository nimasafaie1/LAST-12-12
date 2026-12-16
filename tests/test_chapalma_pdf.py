import tempfile
import unittest
from pathlib import Path
from reportlab.pdfgen import canvas
from chapalma_pdf import PDFExtractionError, analyze_pdf, classify_question, extract_pdf, split_questions

class PDFArchiveTests(unittest.TestCase):
    def make_pdf(self, path):
        pdf = canvas.Canvas(str(path))
        pdf.drawString(72, 760, "1. Calculate the force acting on an object.")
        pdf.drawString(72, 730, "Use Newton law and acceleration.")
        pdf.drawString(72, 690, "2. Explain the chemical reaction rate.")
        pdf.save()

    def test_extract_and_preserve_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.pdf"
            self.make_pdf(path)
            before = path.read_bytes()
            result = extract_pdf(path)
            self.assertEqual(result["page_count"], 1)
            self.assertIn("Newton", result["pages"][0]["text"])
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(result["ocr_required_pages"], [])

    def test_question_splitting(self):
        questions = split_questions([{"page": 1, "text": "1. First question\ncontinued\n2. Second question"}])
        self.assertEqual([q["number"] for q in questions], [1, 2])
        self.assertIn("continued", questions[0]["text"])

    def test_keyword_match_with_evidence(self):
        catalog = [{"grade": "دهم", "subject": "فیزیک", "chapter": "اندازه‌گیری",
                    "keywords": ["newton", "acceleration"]}]
        result = classify_question("Newton law and acceleration", catalog)
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["chapter"], "اندازه‌گیری")
        self.assertEqual(set(result["evidence"]), {"newton", "acceleration"})

    def test_weak_match_not_guessed(self):
        result = classify_question("unrelated sentence", [{"chapter": "فصل یک", "keywords": ["photosynthesis", "chlorophyll"]}])
        self.assertEqual(result["status"], "unclassified")

    def test_equal_matches_ambiguous(self):
        catalog = [{"chapter": "الف", "keywords": ["force", "mass"]},
                   {"chapter": "ب", "keywords": ["force", "mass"]}]
        self.assertEqual(classify_question("force and mass", catalog)["status"], "ambiguous")

    def test_rejects_non_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.txt"
            path.write_text("not pdf")
            with self.assertRaises(PDFExtractionError):
                extract_pdf(path)

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.pdf"
            self.make_pdf(path)
            catalog = [{"subject": "Physics", "chapter": "Newton laws",
                        "keywords": ["newton", "acceleration"]}]
            result = analyze_pdf(path, catalog)
            self.assertEqual(result["question_count"], 2)
            self.assertEqual(result["questions"][0]["classification"]["chapter"], "Newton laws")

if __name__ == "__main__":
    unittest.main()
