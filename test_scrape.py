import os
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import scrape


class CatalogueTests(unittest.TestCase):
    def test_preserves_previous(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(scrape, "FACS", ["KICT"]):
            self.addCleanup(os.chdir, os.getcwd())
            os.chdir(directory)
            target = Path("schedule.json")
            original = json.dumps({"courses": [{"fac": "KICT"}] * 10})
            target.write_text(original)
            with patch.object(scrape, "get", side_effect=TimeoutError):
                self.assertRaises(RuntimeError, scrape.main)
            self.assertEqual(target.read_text(), original)
            rows = [{"code": "TEST", "fac": "KICT", "sec": str(i)} for i in range(10)]
            with patch.object(scrape, "faculty", return_value=rows[:5]):
                self.assertRaises(RuntimeError, scrape.main)
            self.assertEqual(target.read_text(), original)
            with patch.object(scrape, "faculty", return_value=rows):
                scrape.main()
            self.assertEqual(json.loads(target.read_text())["courses"], rows)
