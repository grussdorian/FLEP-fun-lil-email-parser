import unittest
import runpy
from parser import parse_email, normalize, find_matches, parse_and_match


class TestParseEmail(unittest.TestCase):
    def test_valid(self):
        cases = [
            ("user@domain.com", ["user", "domain.com"]),
            ("first.last@example.org", ["first.last", "example.org"]),
            ("user+tag@domain.com", ["user+tag", "domain.com"]),
            ("user-name@my-domain.co", ["user-name", "my-domain.co"]),
            ("user_name@example.net", ["user_name", "example.net"]),
            ("12345@numbers.io", ["12345", "numbers.io"]),
            ("a@mail.sub.example.com", ["a", "mail.sub.example.com"]),
            ("x@y.z", ["x", "y.z"]),
            ("x@y.technology", ["x", "y.technology"]),
            ("  user@domain.com\t", ["user", "domain.com"]),
            ("u@d1.d2.com", ["u", "d1.d2.com"]),
            ("User@Domain.COM", ["User", "Domain.COM"]),
            ("user<name>@domain.com", ["user<name>", "domain.com"]),
            ("user@domain.com.", ["user", "domain.com."]),
        ]
        for email, expected in cases:
            with self.subTest(email=email):
                self.assertEqual(parse_email(email), expected)

    def test_invalid_value(self):
        for email in ["userdomain.com", "user@dom@ain.com", "",
                       "   ", "@domain.com", "user@", "user@domain",
                       "user name@domain.com"]:
            with self.subTest(email=email):
                with self.assertRaises(ValueError) as ctx:
                    parse_email(email)
                self.assertIn("Invalid email format", str(ctx.exception))

    def test_invalid_type(self):
        for val, msg in [(42, "email must be a string"), (None, None),
                         (["user@domain.com"], None)]:
            with self.subTest(val=val):
                with self.assertRaises(TypeError) as ctx:
                    parse_email(val)
                if msg:
                    self.assertIn(msg, str(ctx.exception))


class TestNormalize(unittest.TestCase):
    def test_all(self):
        cases = [
            ("Hello", "hello"), ("WORLD", "world"), ("JoHnDoE", "johndoe"),
            ("john.doe+tag", "johndoetag"), ("@#$%^&*()", ""),
            ("", ""), ("user123", "user123"),
            ("alreadyclean", "alreadyclean"), ("Straße", "strasse"),
        ]
        for inp, exp in cases:
            with self.subTest(inp=inp):
                self.assertEqual(normalize(inp), exp)


class TestFindMatches(unittest.TestCase):
    L = "example.com"

    def _m(self, local, entities, **kw):
        return find_matches([local, self.L], entities, **kw)

    def test_exact(self):
        m = self._m("john", ["john"])
        self.assertEqual(m[0]["entity"], "john")
        self.assertIn("exact", m[0]["match_types"])

    def test_exact_casefold(self):
        m = self._m("JOHN", ["john"])
        self.assertIn("exact", m[0]["match_types"])

    def test_prefix(self):
        m = self._m("johnsmith", ["john"])
        self.assertIn("prefix", m[0]["match_types"])
        self.assertNotIn("substring", m[0]["match_types"])

    def test_prefix_casefold(self):
        m = self._m("JOHNSMITH", ["john"])
        self.assertIn("prefix", m[0]["match_types"])
        self.assertNotIn("substring", m[0]["match_types"])

    def test_suffix(self):
        m = self._m("johnsmith", ["smith"])
        self.assertIn("suffix", m[0]["match_types"])
        self.assertNotIn("substring", m[0]["match_types"])

    def test_suffix_casefold(self):
        m = self._m("JOHNSMITH", ["SMITH"])
        self.assertIn("suffix", m[0]["match_types"])
        self.assertNotIn("substring", m[0]["match_types"])

    def test_substring(self):
        m = self._m("johnsmith", ["ohnsmi"])
        types = m[0]["match_types"]
        self.assertIn("substring", types)
        self.assertNotIn("prefix", types)
        self.assertNotIn("suffix", types)

    def test_substring_casefold(self):
        m = self._m("ABCDEFGH", ["def"])
        types = m[0]["match_types"]
        self.assertIn("substring", types)
        self.assertNotIn("prefix", types)
        self.assertNotIn("suffix", types)

    def test_partial_prefix(self):
        m = self._m("johnson", ["johnston"])
        self.assertTrue(any(t.startswith("partial_prefix_")
                            for t in m[0]["match_types"]))

    def test_partial_prefix_len(self):
        m = self._m("abcdef", ["abcxyz"])
        k = int([t for t in m[0]["match_types"]
                 if t.startswith("partial_prefix_")][0].split("_")[-1])
        self.assertEqual(k, 3)

    def test_partial_suffix(self):
        m = self._m("running", ["swimming"])
        self.assertTrue(any(t.startswith("partial_suffix_")
                            for t in m[0]["match_types"]))

    def test_partial_suffix_len(self):
        m = self._m("testing", ["coding"])
        k = int([t for t in m[0]["match_types"]
                 if t.startswith("partial_suffix_")][0].split("_")[-1])
        self.assertEqual(k, 3)

    def test_no_match(self):
        self.assertEqual(self._m("abc", ["xyz"]), [])
        self.assertEqual(self._m("ab", ["ac"]), [])
        self.assertEqual(self._m("a", ["bcdefghijklm"]), [])

    def test_skip_empty_entity(self):
        self.assertEqual(len(self._m("john", ["john", ""])), 1)
        self.assertEqual(len(self._m("john", ["john", "@#$%"])), 1)

    def test_skip_duplicate(self):
        self.assertEqual(len(self._m("alice", ["alice", "alice"])), 1)
        self.assertEqual(len(self._m("john", ["john", "JOHN"])), 1)

    def test_custom_min_partial(self):
        m = self._m("johnson", ["johnston"], min_partial_len=6)
        self.assertEqual(m, [])
        m = self._m("ab", ["ac"], min_partial_len=1)
        self.assertIn("partial_prefix_1", m[0]["match_types"])

    def test_multi_entity(self):
        m = self._m("johnsmith", ["john", "smith", "ohnsmi", "xyz"])
        by_e = {r["entity"]: r["match_types"] for r in m}
        self.assertIn("prefix", by_e["john"])
        self.assertIn("suffix", by_e["smith"])
        self.assertIn("substring", by_e["ohnsmi"])
        self.assertNotIn("xyz", by_e)

    def test_prefix_and_suffix_both(self):
        m = self._m("testtest", ["test"])
        types = m[0]["match_types"]
        self.assertIn("prefix", types)
        self.assertIn("suffix", types)
        self.assertNotIn("substring", types)

    def test_empty_entities(self):
        self.assertEqual(self._m("john", []), [])

    def test_entity_longer_than_local(self):
        m = self._m("abc", ["abcxyz"])
        self.assertTrue(any(t.startswith("partial_prefix_")
                            for t in m[0]["match_types"]))

    def test_suffix_over_prefix_partial(self):
        m = self._m("backing", ["packing"])
        self.assertTrue(any(t.startswith("partial_suffix_")
                            for t in m[0]["match_types"]))

    def test_normalized_special_chars(self):
        m = self._m("john.doe", ["john+doe"])
        self.assertIn("exact", m[0]["match_types"])


class TestParseAndMatch(unittest.TestCase):
    def test_with_matches(self):
        r = parse_and_match("johnsmith@example.com", ["john", "smith", "xyz"])
        self.assertEqual(r["parsed_email"], ["johnsmith", "example.com"])
        self.assertTrue(r["has_matches"])
        self.assertEqual(len(r["matches"]), 2)

    def test_no_matches(self):
        r = parse_and_match("abc@example.com", ["xyz"])
        self.assertFalse(r["has_matches"])
        self.assertEqual(r["matches"], [])

    def test_invalid_raises(self):
        with self.assertRaises(ValueError):
            parse_and_match("not-an-email", ["test"])
        with self.assertRaises(TypeError):
            parse_and_match(None, ["test"])

    def test_empty_entities(self):
        r = parse_and_match("john@example.com", [])
        self.assertFalse(r["has_matches"])


class TestMain(unittest.TestCase):
    def test_main(self):
        runpy.run_module("parser", run_name="__main__")


if __name__ == "__main__":
    unittest.main()
