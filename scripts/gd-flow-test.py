"""Offline tests: no network, git changes or release calls."""
import importlib.util
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("detect", Path(__file__).with_name("gd-detect.py"))
detect = importlib.util.module_from_spec(spec)
spec.loader.exec_module(detect)


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.up = dict(tag_name="v1.1.5", published_at="2026-12-23T02:24:32Z", draft=False, prerelease=False)
        self.gd = dict(self.up, tag_name="v1.1.401")
        self.tag = False
        self.error = None
        self.existing = None
        self.mock = patch.object(detect, "run", side_effect=self.fake)
        self.mock.start()
        self.addCleanup(self.mock.stop)

    def fake(self, *args):
        if args[0] == "gh":
            if self.error:
                raise self.error
            if args[-1].endswith("/latest"):
                return json.dumps(self.up if detect.UPSTREAM in args[-1] else self.gd)
            if self.existing is None:
                raise subprocess.CalledProcessError(1, "404")
            return json.dumps(self.existing)
        if args[1] == "rev-parse":
            return "a" * 40
        if args[1] == "ls-remote":
            return "a" * 40 if self.tag else ""
        self.assertIn(args[1], ("merge-base", "fetch"))
        return ""

    def test_new_stable(self):
        self.assertEqual(detect.inspect("1"), dict(version="1.1.501", upstream="v1.1.5",
                                                   target="a" * 40, needed="true"))

    def test_already_published(self):
        self.gd["tag_name"] = "v1.1.501"
        self.existing = self.gd
        self.tag = True
        self.assertEqual(detect.inspect("1")["needed"], "false")

    def test_upstream_not_stable(self):
        for field in ("draft", "prerelease"):
            with patch.dict(self.up, {field: True}), self.assertRaises(ValueError):
                detect.inspect("1")

    def test_incomplete_gd(self):
        self.tag = True
        with self.assertRaises(subprocess.CalledProcessError):
            detect.inspect("1")
        for field in ("draft", "prerelease"):
            self.existing = dict(self.up, tag_name="v1.1.501", **{field: True})
            with self.assertRaises(ValueError):
                detect.inspect("1")

    def test_api_errors(self):
        for err in (subprocess.TimeoutExpired("gh", 90), subprocess.CalledProcessError(1, "HTTP 429")):
            self.error = err
            with self.assertRaises(type(err)):
                detect.inspect("1")

    def test_invalid_revision(self):
        for revision in ("0", "100", "x"):
            with self.assertRaises(ValueError):
                detect.inspect(revision)

    def test_no_downgrade(self):
        self.gd["tag_name"] = "v1.1.601"
        with self.assertRaises(ValueError):
            detect.inspect("1")


if __name__ == "__main__":
    unittest.main()
