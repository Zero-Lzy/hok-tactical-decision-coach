import copy
import json
import tempfile
import unittest
from pathlib import Path

from coach import CASES, load_case, review


class CoachTest(unittest.TestCase):
    def test_two_development_cases(self):
        for case, action in [("GAME-01", "clear_from_tower"), ("GAME-02", "hold_together")]:
            with self.subTest(case=case):
                result = review(load_case(CASES / f"{case}.json"), None)
                self.assertEqual(result["action"], action)
                self.assertEqual(len(result["evidence"]), 3)
                self.assertTrue(result["alternative"] and result["change_if"])

    def test_future_observation_does_not_change_advice(self):
        sample = load_case(CASES / "GAME-02.json")
        altered = copy.deepcopy(sample)
        altered["frames"][-1]["enemy"] = "unseen"
        before = review(sample, 620)
        self.assertEqual(before, review(altered, 620))
        self.assertEqual([row["t"] for row in before["evidence"]], [616, 620])
        self.assertNotEqual(review(sample, 624)["action"], review(altered, 624)["action"])

    def test_unknown_wave_and_invalid_time(self):
        sample = load_case(CASES / "GAME-01.json")
        sample["frames"][0]["wave"] = "unknown"
        self.assertEqual(review(sample, 484)["action"], "seek_evidence")
        with self.assertRaises(ValueError):
            review(sample, 483)
        sample["frames"][1]["t"] = 484
        with self.assertRaises(ValueError):
            review(sample, 484)

    def test_image_must_match_annotation(self):
        sample = load_case(CASES / "GAME-01.json")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.json"
            sample["image"] = "frame.png"
            (path.parent / "frame.png").write_bytes(b"wrong image")
            path.write_text(json.dumps(sample))
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                load_case(path)
