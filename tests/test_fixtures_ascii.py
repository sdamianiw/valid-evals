"""Fixtures are ASCII, so tests that read them with the platform encoding (cp1252 on Windows) see the same text."""

import unittest
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / "fixtures"


class FixturesAreAscii(unittest.TestCase):
    def test_every_fixture_file_is_ascii(self):
        bad = sorted(str(p.relative_to(FIXTURES)) for p in FIXTURES.rglob("*")
                     if p.is_file() and any(b > 127 for b in p.read_bytes()))
        self.assertEqual(bad, [], "write JSON fixtures with ensure_ascii=True")


if __name__ == "__main__":
    unittest.main()
