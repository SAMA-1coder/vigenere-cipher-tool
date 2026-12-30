import contextlib
import io
import os
import tempfile
import unittest

import vigenere_cipher as vc

SENTENCE = "The quick brown fox jumps over the lazy dog while the sun is setting."
PARAGRAPH = (
    "Every morning the baker opened the shop before the sun came up. She lit the "
    "ovens, mixed the dough and listened to the radio while the first loaves were "
    "rising. By the time the street was awake, the whole corner smelled of warm "
    "bread, and a short line of neighbours was already waiting outside the door."
)


def run(*args):
    """Run the command line and return (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = vc.main(list(args))
    return code, out.getvalue(), err.getvalue()


class CipherTests(unittest.TestCase):
    def test_known_example(self):
        self.assertEqual(vc.encrypt("ATTACKATDAWN", "LEMON"), "LXFOPVEFRNHR")
        self.assertEqual(vc.decrypt("LXFOPVEFRNHR", "LEMON"), "ATTACKATDAWN")

    def test_only_letters_use_up_the_key(self):
        self.assertEqual(vc.encrypt("Attack at dawn!", "lemon"), "Lxfopv ef rnhr!")

    def test_key_case_does_not_matter(self):
        self.assertEqual(vc.encrypt(SENTENCE, "LeMoN"), vc.encrypt(SENTENCE, "lemon"))

    def test_other_characters_do_not_change(self):
        text = "123 !? \u00e9 \u0928\n"
        self.assertEqual(vc.encrypt(text, "KEY"), text)

    def test_can_be_reversed(self):
        for key in ("A", "z", "KEY", "alongerkeythanusual"):
            with self.subTest(key=key):
                self.assertEqual(vc.decrypt(vc.encrypt(SENTENCE, key), key), SENTENCE)

    def test_bad_keys_are_rejected(self):
        for key in ("", "two words", "abc1", "caf\u00e9", "\u0131", "\u017f"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                vc.encrypt(SENTENCE, key)


class CrackTests(unittest.TestCase):
    def test_finds_keys_of_different_lengths(self):
        for key in ("D", "TO", "KEY", "LEMON", "ORANGE", "MOUNTAIN", "STRAWBERRY"):
            with self.subTest(key=key):
                found = vc.crack(vc.encrypt(PARAGRAPH, key))[0][1]
                self.assertEqual(found, key)

    def test_unencrypted_text_gives_key_a(self):
        self.assertEqual(vc.crack(PARAGRAPH)[0][1], "A")

    def test_repeated_keys_are_shortened(self):
        self.assertEqual(vc.shortest_repeat("KEYKEYKEY"), "KEY")
        self.assertEqual(vc.shortest_repeat("AAAA"), "A")
        self.assertEqual(vc.shortest_repeat("BANANA"), "BANANA")

    def test_guesses_are_in_order_and_respect_the_longest_key(self):
        guesses = vc.crack(vc.encrypt(PARAGRAPH, "LEMON"), max_key=4)
        scores = [score for score, _ in guesses]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertLessEqual(max(len(key) for _, key in guesses), 4)

    def test_text_shorter_than_the_longest_key(self):
        self.assertTrue(vc.crack("Hi"))

    def test_text_without_letters_is_an_error(self):
        with self.assertRaises(ValueError):
            vc.crack("12345 !!!")


class OutputTests(unittest.TestCase):
    def test_control_characters_are_shown_as_codes(self):
        self.assertEqual(vc.make_printable("a\x1b[31mb\n"), "a\\x1b[31mb\n")

    def test_preview_is_short_and_on_one_line(self):
        result = vc.preview("word\n" * 100)
        self.assertNotIn("\n", result)
        self.assertEqual(len(result), vc.PREVIEW_LENGTH + 3)


class CommandLineTests(unittest.TestCase):
    def test_encrypt_and_decrypt(self):
        self.assertEqual(run("encrypt", "--key", "KEY", "Hello"), (0, "Rijvs\n", ""))
        self.assertEqual(run("decrypt", "--key", "KEY", "Rijvs"), (0, "Hello\n", ""))

    def test_crack_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "secret.txt")
            with open(path, "w", encoding="utf-8") as file:
                file.write(vc.encrypt(PARAGRAPH, "ORANGE") + "\n")
            code, out, _ = run("crack", "--file", path, "--top", "1")
        self.assertEqual(code, 0)
        self.assertIn("Most likely text (key ORANGE):\n" + PARAGRAPH, out)

    def test_bad_key_gives_an_error(self):
        code, _, err = run("encrypt", "--key", "k3y", "Hello")
        self.assertEqual(code, 2)
        self.assertIn("only the letters A to Z", err)

    def test_missing_file(self):
        code, _, err = run("crack", "--file", "no-such-file.txt")
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_binary_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "data.bin")
            with open(path, "wb") as file:
                file.write(b"\xff\xfe\x80")
            code, _, err = run("crack", "--file", path)
        self.assertEqual((code, err), (2, "error: the file is not UTF-8 text\n"))

    def test_bad_arguments_are_rejected(self):
        for args in (
            ["encrypt", "hello"],
            ["crack"],
            ["crack", "--top", "0", "hello"],
            ["crack", "--max-key", "x", "hello"],
            ["crack", "--file", "a.txt", "hello"],
        ):
            with self.subTest(args=args), self.assertRaises(SystemExit):
                run(*args)


if __name__ == "__main__":
    unittest.main()
