# Vigenere Cipher Tool

[![tests](../../actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)

A small Python tool that encrypts and decrypts text with the Vigenere cipher, and then **cracks it without the key** to show why it is not secure.

The Vigenere cipher uses a word as the key. Each key letter moves one letter of the text along the alphabet (`A` moves it 0 places, `B` moves it 1, and so on), and the key repeats until the text ends. The same letter can therefore be encrypted in different ways, which is why the cipher was once thought to be unbreakable.

**This is for learning only. Never use it to protect real secrets.**

## How the cracking works

The weak point is that the key repeats. If the key has 5 letters, then letters 1, 6, 11, ... were all moved by the same amount, so they form a simple Caesar cipher. The tool:

1. Tries every key length from 1 to 12.
2. Splits the letters into one group per key letter, and finds the shift that makes each group look most like normal English (`e` and `t` are common, `q` and `z` are rare).
3. Gives each key a score for how English-like the result is, minus a cost for every key letter. Without that cost, long keys would win too often, because they can fit any text a little better by luck.

The lesson for modern security: repeating a key leaves a pattern that an attacker can use, even when the number of possible keys is huge.

## How to run

Python 3.10 or newer, no extra packages.

```
python vigenere_cipher.py encrypt --key lemon "Attack at dawn!"
python vigenere_cipher.py decrypt --key lemon "Lxfopv ef rnhr!"
python vigenere_cipher.py crack --file samples/secret.txt
```

Every command takes either text in quotes or `--file` with a UTF-8 text file. `crack` also has `--max-key N` for the longest key length to try (default 12) and `--top N` for how many guesses to list (default 3).

## Example output

Real output from the three commands above:

```
Lxfopv ef rnhr!
```

```
Attack at dawn!
```

```
Best guesses (a higher score is more like English):
  score    -981.4  key HARBOUR
      The museum closes at six, but the night guard alwa...
  score   -1137.5  key ABRFHRNDKNV
      Age ibviyc grcleu tt gth, fgt jrn aiaea unuht vvgb...
  score   -1138.6  key HNUYOIHXK
      Tub pueoec mziohr tn jpe, ydf cbv xsanm tanla tpdq...

Most likely text (key HARBOUR):
The museum closes at six, but the night guard always starts his round at eight. Wait behind the stone lions until you hear his keys, then count slowly to one hundred. The blue door near the garden has a broken lock that nobody has repaired since the summer. Take only the small wooden box from the second shelf and leave everything else exactly where it stands. We will meet at the railway bridge before sunrise.
```

## Limits

- Cracking needs enough text, and longer keys need more. This is how often the exact key was found in a test with 200 random keys for each box, using pieces of two short English texts:

  | Key length | 50 letters | 100 letters | 150 letters | 250 letters |
  | --- | --- | --- | --- | --- |
  | 3 | 78% | 100% | 100% | 100% |
  | 5 | 18.5% | 63.5% | 81% | 100% |
  | 8 | 0% | 15% | 64% | 100% |
  | 12 | 0% | 0% | 15% | 100% |

- The tool always prints a best guess, even when it is wrong. If the text is not readable, the guess failed.
- Keys longer than `--max-key` are not found.
- The letter frequencies are for English, so other languages may be guessed wrongly.
- Only the letters A to Z are changed, and only they use up a key letter. Numbers, punctuation, accented letters and other alphabets stay as they are.
- Control characters in the input are printed as codes such as `\x1b`, so a strange file cannot affect your terminal. Characters your terminal cannot show are printed as codes too.

For real encryption, use a modern, well-tested library instead.

## Run the tests

```
python -m unittest -v
```

The same tests run on GitHub Actions for Python 3.10 and 3.13.
