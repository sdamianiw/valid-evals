"""prose_check: deterministic lint for text a human will read (issue comments, PR bodies, README prose)."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import prose_check  # noqa: E402


def rules(text):
    return sorted({f.rule for f in prose_check.check(text)})


class Flags(unittest.TestCase):
    def test_dashes(self):
        self.assertEqual(rules("The run — all of it — failed."), ["dash"])
        self.assertEqual(rules("The run – all of it."), ["dash"])
        self.assertEqual(rules("The run -- all of it."), ["dash"])

    def test_semicolon(self):
        self.assertEqual(rules("One task; two models."), ["semicolon"])

    def test_stock_words(self):
        self.assertEqual(rules("This is a crucial result."), ["stock_word"])
        self.assertEqual(rules("Let us delve into it."), ["stock_word"])
        self.assertEqual(rules("Additionally, it failed."), ["stock_word"])

    def test_chatbot_residue_and_staging(self):
        self.assertEqual(rules("I hope this helps!"), ["chatbot"])
        self.assertEqual(rules("Let me know if you want more."), ["chatbot"])
        self.assertEqual(rules("Here's the thing: it failed."), ["staging"])
        self.assertEqual(rules("Let's dive in."), ["staging"])

    def test_not_just(self):
        self.assertEqual(rules("It is not just a bug, it is a design choice."), ["not_x_but_y"])

    def test_bold_label_list(self):
        self.assertEqual(rules("- **Speed:** faster"), ["bold_label"])

    def test_curly_quotes(self):
        self.assertEqual(rules("He said “fine”."), ["curly_quote"])

    def test_line_numbers(self):
        f = prose_check.check("fine\nOne; two")[0]
        self.assertEqual((f.line, f.rule), (2, "semicolon"))


class Ignores(unittest.TestCase):
    def test_code_and_urls(self):
        text = ("Run `a; b -- c` first.\n```\nx = 1; y = 2  # crucial — ok\n```\n"
                "See https://example.com/a;b and keep high-quality hyphens.")
        self.assertEqual(rules(text), [])

    def test_plain_technical_text(self):
        text = ("One sided p = 0.13, so no reduction was detected. "
                "The table has 4 rows and 20 of 40 runs stayed silent.")
        self.assertEqual(rules(text), [])

    def test_word_boundaries(self):
        self.assertEqual(rules("The keyboard is robustly built. Showcases are rare? Testaments."), [])


class RepoProse(unittest.TestCase):
    def test_published_prose_is_clean(self):
        # The READMEs are what readers of an issue land on. A tell kept on purpose needs this list changed in review.
        for p in ["README.md", "examples/injection/README.md", "CLAUDE.md", "docs/AGENT_PRINCIPLES.md"]:
            self.assertEqual(prose_check.check((ROOT / p).read_text(encoding="utf-8")), [], p)


class Cli(unittest.TestCase):
    def run_cli(self, text):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as fh:
            fh.write(text)
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "prose_check.py"), fh.name],
                              capture_output=True, text=True)

    def test_exit_codes(self):
        bad = self.run_cli("One; two")
        self.assertEqual(bad.returncode, 1)
        self.assertIn(":1:", bad.stdout)
        self.assertIn("semicolon", bad.stdout)
        self.assertEqual(self.run_cli("Clean text.").returncode, 0)

    def test_missing_file_fails_closed(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "prose_check.py"), "/nonexistent.md"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
