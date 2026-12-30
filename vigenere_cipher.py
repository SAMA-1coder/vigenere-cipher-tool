"""Encrypt, decrypt and crack text with the Vigenere cipher (for learning only)."""

import argparse
import math
import sys

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
PREVIEW_LENGTH = 50
DEFAULT_MAX_KEY = 12

# How often each letter (A to Z) appears in typical English text, in percent.
ENGLISH_PERCENT = [
    8.17, 1.49, 2.78, 4.25, 12.70, 2.23, 2.02, 6.09, 6.97, 0.15, 0.77, 4.03, 2.41,
    6.75, 7.51, 1.93, 0.10, 5.99, 6.33, 9.06, 2.76, 0.98, 2.36, 0.15, 1.97, 0.07,
]
LETTER_SCORES = [math.log(percent / sum(ENGLISH_PERCENT)) for percent in ENGLISH_PERCENT]

# Every extra key letter gives 26 times more keys to choose from, so a longer key
# always fits a little better by luck. This cost cancels that advantage.
KEY_LETTER_COST = math.log(len(ALPHABET))


def clean_key(key):
    """Return the key in capitals, or raise ValueError if it is not only A to Z."""
    if not key or any(char not in ALPHABET + ALPHABET.lower() for char in key):
        raise ValueError("the key must contain only the letters A to Z")
    return key.upper()


def letter_numbers(text):
    """Return the English letters of the text as numbers from 0 (A) to 25 (Z)."""
    return [
        ALPHABET.index(char.upper())
        for char in text
        if char.isascii() and char.isalpha()
    ]


def apply_key(text, key, direction):
    """Move each letter by the matching key letter: 1 encrypts, -1 decrypts."""
    shifts = letter_numbers(clean_key(key))
    result = []
    position = 0
    for char in text:
        if char.isascii() and char.isalpha():
            start = ord("A") if char.isupper() else ord("a")
            shift = shifts[position % len(shifts)] * direction
            char = chr((ord(char) - start + shift) % len(ALPHABET) + start)
            # Spaces and punctuation do not use up a key letter.
            position += 1
        result.append(char)
    return "".join(result)


def encrypt(text, key):
    return apply_key(text, key, 1)


def decrypt(text, key):
    return apply_key(text, key, -1)


def best_shift(column):
    """Return (score, shift) for the shift that makes the column most like English."""
    counts = [column.count(number) for number in range(len(ALPHABET))]
    return max(
        (
            sum(
                count * LETTER_SCORES[(number - shift) % len(ALPHABET)]
                for number, count in enumerate(counts)
            ),
            shift,
        )
        for shift in range(len(ALPHABET))
    )


def shortest_repeat(key):
    """Turn a repeated key such as KEYKEY into the shortest equal one, KEY."""
    for length in range(1, len(key) + 1):
        if len(key) % length == 0 and key[:length] * (len(key) // length) == key:
            return key[:length]
    return key


def crack(text, max_key=DEFAULT_MAX_KEY):
    """Try each key length and return (score, key) pairs, best guess first."""
    letters = letter_numbers(text)
    if not letters:
        raise ValueError("the text has no English letters to analyse")

    guesses = {}
    for length in range(1, min(max_key, len(letters)) + 1):
        # Every length-th letter was moved by the same key letter, so each
        # column on its own is a simple Caesar cipher.
        columns = [best_shift(letters[start::length]) for start in range(length)]
        key = shortest_repeat("".join(ALPHABET[shift] for _, shift in columns))
        fit = sum(score for score, _ in columns)
        guesses[key] = fit - len(key) * KEY_LETTER_COST
    return sorted(((score, key) for key, score in guesses.items()), reverse=True)


def make_printable(text):
    """Show control characters as codes, so odd input cannot affect the terminal."""
    return "".join(
        char if char.isprintable() or char in "\n\t" else ascii(char)[1:-1]
        for char in text
    )


def preview(text):
    """Return the start of the text on a single line."""
    line = " ".join(text.split())
    if len(line) > PREVIEW_LENGTH:
        line = line[:PREVIEW_LENGTH] + "..."
    return make_printable(line)


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    # Options shared by every command: the text itself, or a file to read.
    source = argparse.ArgumentParser(add_help=False)
    group = source.add_mutually_exclusive_group(required=True)
    group.add_argument("text", nargs="?", help="the text to work on")
    group.add_argument("--file", help="read the text from a UTF-8 file instead")

    for name in ("encrypt", "decrypt"):
        command = commands.add_parser(name, parents=[source], help=f"{name} text")
        command.add_argument("--key", required=True, help="a word made of letters A to Z")

    cracker = commands.add_parser(
        "crack", parents=[source], help="find the key without knowing it"
    )
    cracker.add_argument(
        "--max-key",
        type=positive_int,
        default=DEFAULT_MAX_KEY,
        help=f"longest key length to try (default: {DEFAULT_MAX_KEY})",
    )
    cracker.add_argument(
        "--top", type=positive_int, default=3, help="guesses to show (default: 3)"
    )
    return parser


def read_text(args):
    if args.file is None:
        return args.text
    # "utf-8-sig" also skips the invisible mark some Windows editors add.
    with open(args.file, encoding="utf-8-sig") as file:
        return file.read().rstrip("\n")


def show_guesses(text, guesses, top):
    print("Best guesses (a higher score is more like English):")
    for score, key in guesses[:top]:
        print(f"  score {score:9.1f}  key {key}")
        print(f"      {preview(decrypt(text, key))}")
    best_key = guesses[0][1]
    print(f"\nMost likely text (key {best_key}):")
    print(make_printable(decrypt(text, best_key)))


def main(argv=None):
    args = build_parser().parse_args(argv)
    # Some Windows terminals cannot show every character; do not crash on them.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")

    try:
        text = read_text(args)
        if args.command == "encrypt":
            print(make_printable(encrypt(text, args.key)))
        elif args.command == "decrypt":
            print(make_printable(decrypt(text, args.key)))
        else:
            show_guesses(text, crack(text, args.max_key), args.top)
    except UnicodeDecodeError:
        print("error: the file is not UTF-8 text", file=sys.stderr)
        return 2
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
