import io
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import main


class CliTests(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory(prefix="packing tests ")
        self.addCleanup(workspace.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(workspace.name)
        browser = patch("main.webbrowser.open")
        self.open_browser = browser.start()
        self.addCleanup(browser.stop)

    def test_default_report_opens_local_uri_from_another_directory(self):
        with redirect_stdout(io.StringIO()):
            main.main([])
        report = Path.cwd() / "report.html"
        self.assertIn("Monday", report.read_text(encoding="utf-8"))
        self.open_browser.assert_called_once_with(report.as_uri())

    def test_custom_output_and_zero_budget_without_opening(self):
        with redirect_stdout(io.StringIO()):
            main.main(["--no-open", "--budget", "0", "--output", "local.html"])
        report = Path("local.html").read_text(encoding="utf-8")
        self.assertIn('"budget":0,', report)
        self.assertFalse(Path("report.html").exists())
        self.open_browser.assert_not_called()

    def test_prevent_accidental_template_overwrite(self):
        with patch("main.TEMPLATES", Path.cwd()), redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                main.main([])
        self.assertFalse(Path("report.html").exists())

    def test_bad_arguments_leave_files_untouched(self):
        source = Path("manual.md")
        source.write_text("Keep me", encoding="utf-8")
        for args in (["--budget", "-1"], ["--output", "manual.md"]):
            with self.subTest(args=args), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    main.main(args)
                self.assertEqual(error.exception.code, 2)
        self.assertEqual(source.read_text(encoding="utf-8"), "Keep me")
        self.assertFalse(Path("report.html").exists())
        self.open_browser.assert_not_called()
