
"""Tests for the KemiLang Flask analysis endpoint."""

import unittest

from app import app


class TestFlaskAPI(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def post_source(self, source, **options):
        return self.client.post(
            "/api/analyze",
            json={"source": source, **options},
        )

    def test_home_page(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"KemiLang", response.data)

    def test_valid_program(self):
        response = self.post_source("show 2;")

        self.assertEqual(response.status_code, 200)

        data = response.get_json()

        self.assertTrue(data["ok"])
        self.assertEqual(data["stage"], "complete")
        self.assertEqual(data["syntax"]["errors"], [])
        self.assertEqual(data["tokens"][0]["type"], "SHOW_IO")
        self.assertIsNotNone(data["parse_tree"])
        self.assertEqual(data["ast"]["node_type"], "Program")

    def test_token_groups_and_details(self):
        data = self.post_source(
            "mass m = 36 g;"
        ).get_json()

        tokens = data["tokens"]

        self.assertEqual(tokens[0]["group"], "KEYWORD")
        self.assertEqual(tokens[0]["type"], "MASS_DECL")

        unit = next(
            token
            for token in tokens
            if token["type"] == "G_UNIT"
        )

        self.assertTrue(unit["details"])

    def test_multiple_syntax_errors(self):
        data = self.post_source(
            "show ;\nshow 2;\nshow ;"
        ).get_json()

        self.assertFalse(data["ok"])
        self.assertEqual(data["stage"], "syntax")
        self.assertEqual(len(data["syntax"]["errors"]), 2)

        for error in data["syntax"]["errors"]:
            self.assertIn("col", error)
            self.assertIn("[Syntax]", error["message"])

    def test_lexical_and_syntax_errors(self):
        data = self.post_source(
            "mass m = 36g;\nshow ;"
        ).get_json()

        self.assertFalse(data["ok"])
        self.assertEqual(data["stage"], "mixed")

        phases = [
            error["phase"]
            for error in data["diagnostics"]
        ]

        self.assertIn("lexical", phases)
        self.assertIn("syntax", phases)

        self.assertEqual(
            len(data["syntax"]["errors"]),
            len(data["diagnostics"]),
        )

    def test_leftmost_and_rightmost_derivations(self):
        data = self.post_source("show 2;").get_json()

        rows = data["derivations"]

        self.assertTrue(rows)

        directions = {
            row["direction"] for row in rows
        }

        self.assertEqual(
            directions,
            {"leftmost", "rightmost"},
        )

        self.assertTrue(
            any(
                row["text"] == "LEFTMOST DERIVATION"
                for row in rows
            )
        )

        self.assertTrue(
            any(
                row["text"] == "RIGHTMOST DERIVATION"
                for row in rows
            )
        )

        self.assertEqual(
            rows[-1]["sentential_form"],
            ["SHOW_IO", "INT_LIT", "SEMICOL_DL"],
        )

    def test_valid_temperature_example(self):
        data = self.post_source(
            "temp t2 = 25 Cel;"
        ).get_json()

        self.assertTrue(data["ok"])
        self.assertEqual(data["syntax"]["errors"], [])

    def test_derivation_display_limit(self):
        source = "show 2;\n" * 70

        data = self.post_source(source).get_json()

        self.assertTrue(data["ok"])
        self.assertEqual(data["derivations"], [])
        self.assertIn(
            "smaller program",
            data["derivation_note"],
        )

    def test_invalid_source_type(self):
        response = self.client.post(
            "/api/analyze",
            json={"source": 123},
        )

        self.assertEqual(response.status_code, 400)

    def test_source_too_long(self):
        response = self.post_source(
            "a" * 100_001
        )

        self.assertEqual(response.status_code, 413)

    def test_filename_in_diagnostics(self):
        data = self.post_source(
            "show ;",
            filename="experiment.kemi",
        ).get_json()

        self.assertFalse(data["ok"])

        self.assertEqual(
            data["diagnostics"][0]["filename"],
            "experiment.kemi",
        )


if __name__ == "__main__":
    unittest.main()
