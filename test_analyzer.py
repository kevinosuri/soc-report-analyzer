import io
import json
import os
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

import analyzer


class AnalyzerTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def run_cli(self, mode, path, response=None, error=None, key="test"):
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": key, "OPENAI_MODEL": ""}),
            patch("sys.argv", ["analyzer.py", mode, str(path)]),
            patch.object(analyzer, "urlopen", return_value=io.StringIO(json.dumps(response)),
                         side_effect=error) as request,
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            try:
                code = analyzer.main()
            except SystemExit as exc:
                code = exc.code
        return code, stdout.getvalue(), stderr.getvalue(), request

    def test_both_modes_end_to_end(self):
        report = self.folder / "report.md"
        report.write_text("First line.\nContainment confirmed.", encoding="utf-8")
        good = {"topic": "Evidence", "claim": "Review fact", "section": 1,
                "quote": "First line. Containment confirmed."}
        wrong_page = {**good, "section": 2}
        wrong_quote = {**good, "quote": "Containment pending."}
        analysis = {"findings": [good, wrong_page, wrong_quote], "unknowns": ["Scope?"]}
        response = {"status": "completed", "output": [{"type": "message", "content": [
            {"type": "output_text", "text": json.dumps(analysis)},
        ]}]}
        for mode in analyzer.PROFILES:
            with self.subTest(mode=mode):
                code, output, errors, request = self.run_cli(mode, report, response)
                self.assertEqual(code, 0, errors)
                result = json.loads(output)
                self.assertEqual(result["mode"], mode)
                self.assertEqual(result["findings"], [good])
                self.assertEqual(result["unknowns"], ["Scope?"])
                self.assertEqual(result["findings_with_unmatched_evidence"], 2)
                payload = json.loads(request.call_args.args[0].data)
                self.assertFalse(payload["store"])
                self.assertTrue(payload["text"]["format"]["strict"])
                self.assertIn(analyzer.PROFILES[mode], payload["input"][0]["content"])

    def test_pdf_preserves_physical_pages(self):
        writer = PdfWriter()
        writer.add_blank_page(200, 200)
        page = writer.add_blank_page(200, 200)
        name = NameObject
        page[name("/Resources")] = DictionaryObject({
            name("/Font"): DictionaryObject({name("/F1"): DictionaryObject({
                name("/Type"): name("/Font"),
                name("/Subtype"): name("/Type1"),
                name("/BaseFont"): name("/Helvetica"),
            })}),
        })
        stream = DecodedStreamObject()
        stream.set_data(b"BT /F1 12 Tf 20 100 Td (Audit evidence) Tj ET")
        page[name("/Contents")] = stream
        path = self.folder / "report.pdf"
        writer.write(path)
        label, sections = analyzer.load_sections(path)
        self.assertEqual((label, sections), ("PDF page", ["", "Audit evidence"]))

    def test_rejects_empty_unsupported_and_oversized_input(self):
        for name, value, message in [
            ("empty.txt", " ", "No extractable text"),
            ("report.csv", "data", "Choose a PDF"),
            ("large.txt", "a" * (analyzer.MAX_CHARS + 1), "exceeds 100,000"),
        ]:
            with self.subTest(name=name):
                path = self.folder / name
                path.write_text(value)
                with self.assertRaisesRegex(ValueError, message):
                    analyzer.load_sections(path)

    def test_missing_key_and_http_error(self):
        report = self.folder / "report.txt"
        report.write_text("Example report")
        code, output, error, request = self.run_cli("soc2", report, key="")
        self.assertEqual(code, 2)
        self.assertEqual(output, "")
        self.assertIn("OPENAI_API_KEY", error)
        request.assert_not_called()
        failure = HTTPError("https://api.openai.com/v1/responses", 401, "Unauthorized", {}, None)
        code, output, error, _ = self.run_cli("soc2", report, error=failure)
        self.assertEqual(code, 1)
        self.assertEqual(output, "")
        self.assertIn("HTTP 401", error)

    def test_incomplete_or_invalid_model_output(self):
        report = self.folder / "report.txt"
        report.write_text("Example report")
        for response in [
            {"status": "incomplete"},
            {"status": "completed", "output": [{"type": "message", "content": [
                {"type": "output_text", "text": '{"findings":[{"section":true}],"unknowns":[]}'},
            ]}]},
        ]:
            with self.subTest(response=response):
                code, output, error, _ = self.run_cli("incident", report, response)
                self.assertEqual(code, 1)
                self.assertEqual(output, "")
                self.assertIn("Analysis failed", error)
