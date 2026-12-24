"""No network, source files, credentials or real observations needed."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app as service


class InterfaceTests(unittest.TestCase):
    def setUp(self):
        self.client = service.app.test_client()

    def test_local_entry(self):
        for url in ("/", "/?read=de&year=2100", "/?lang=en&country=DEU&module=water"):
            with self.client.get(url) as r:
                self.assertEqual(r.status_code, 200)
                self.assertIn(b"Human Futures 2.0", r.data)
                self.assertIn(b"v2/future.js", r.data)
        for url in ("/?classic=1", "/?view=quality", "/?module=compound"):
            with self.client.get(url) as r:
                self.assertEqual(r.status_code, 200)
                self.assertNotIn(b"v2/future.js", r.data)

    def test_allowlist(self):
        for path in ("future.js", "earth.js", "orbit.css"):
            with self.client.get("/v2/" + path) as r:
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
        for path in ("app.py", "index.html", "profiles/AB1.json", "other.json", "../app.py"):
            self.assertEqual(self.client.get("/v2/" + path).status_code, 404)

    def test_weekly_change_missing_data_and_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "profiles").mkdir()
            source = root / "heat.json"
            profile = root / "profiles" / "ZZZ.json"
            archived = {"i": {"ssp370": [[[1, 2, 3, None], 17]]}}
            profile.write_text(json.dumps(archived), encoding="utf-8")

            def update(middle):
                stats = {"p10": 0, "median": middle, "p90": 4}
                data = {"metadata": {"retrieved_at": "2026-01-01"},
                        "countries": {"ZZZ": {"scenarios": {"ssp370": {"2020-2039": stats}}}}}
                temporary = root / "new.json"
                temporary.write_text(json.dumps(data), encoding="utf-8")
                temporary.replace(source)

            with patch.object(service, "UI", root), patch.object(service, "HEAT_FILE", source):
                url = "/v2/profiles/ZZZ.json"
                update(0)
                first = self.client.get(url)
                self.assertEqual(first.json["i"]["ssp370"][0][0][1], 0)
                headers = {"If-None-Match": first.headers["ETag"]}
                self.assertEqual(self.client.get(url, headers=headers).status_code, 304)
                update(3)
                revised = self.client.get(url, headers=headers)
                self.assertEqual(revised.status_code, 200)
                self.assertEqual(revised.json["i"]["ssp370"][0], [[0, 3, 4, None], 17])
                update(8)
                self.assertIsNone(self.client.get(url).json["i"]["ssp370"][0][0])
                source.unlink()
                self.assertEqual(self.client.get(url).json["i"], archived["i"])


if __name__ == "__main__":
    unittest.main()
