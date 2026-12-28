"""Exercise the documented Python client against the compiled worker."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from python_client import open_index

WORKER = Path(sys.argv.pop(1)).resolve(strict=True)


class ClientTest(unittest.TestCase):
    def test_roundtrip(self):
        names = ["Archive/Aurora.md", "Field notes/Iceland/Aurora.md", "Art/青.png"]
        with open_index(WORKER, names) as index:
            self.assertEqual(index.search("aurora"), names[:2])
            self.assertEqual(index.search("auroar"), [])
            self.assertEqual(index.search("auroar", suggest=True), names[:2])
            self.assertEqual(index.search("青"), [names[2]])
            index.insert("Design/-draft")
            index.insert("Design/-draft")
            self.assertEqual(index.search("-draft"), ["Design/-draft"])
            index.remove("Design/-draft")
            self.assertEqual(index.search("-draft"), [])
        with self.assertRaises(RuntimeError):
            index.search("aurora")

    def test_invalid_requests_preserve_session(self):
        with open_index(WORKER, []) as index:
            for path in ("", ".", "../hello", "/absolute", "a//b", "foo\n+bar", "a/..", "雪"*1366):
                with self.assertRaises(ValueError):
                    index.insert(path)
            with self.assertRaises(ValueError):
                index.search("a\r\n+add")
            index.insert("hello")
            self.assertEqual(index.search("hello"), ["hello"])
            self.assertEqual(index.search("bar"), [])

    def test_sessions_are_independent(self):
        with open_index(WORKER, ["one.md"]) as first, open_index(WORKER, ["two.md"]) as second:
            self.assertEqual(first.search(".md"), ["one.md"])
            self.assertEqual(second.search(".md"), ["two.md"])
            first.remove("one.md")
            self.assertEqual(first.search(".md"), [])
            self.assertEqual(second.search(".md"), ["two.md"])


if __name__ == "__main__":
    unittest.main()
