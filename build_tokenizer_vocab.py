#!/usr/bin/env python3
"""
Fetch the vocabularies behind the "try your own sentence" tool on tokenizer-tax.html.

Downloads OpenAI's published cl100k_base and o200k_base files, checks them against
the SHA-256 values that tiktoken itself checks, and writes them in a smaller form
for the browser: one base64 token per line, where the line number is the rank.

    python3 build_tokenizer_vocab.py

Writes assets/tokenizer/*.txt. Standard library only. The vocabularies come from
tiktoken (MIT licence, assets/tokenizer/LICENSE.txt) and do not change, so this
only needs running again if a tokenizer is added.
"""

import hashlib
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "assets", "tokenizer")
SRC = "https://openaipublic.blob.core.windows.net/encodings/{}.tiktoken"
SHA256 = {
    "cl100k_base": "223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7",
    "o200k_base": "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d",
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, expected in SHA256.items():
        with urllib.request.urlopen(SRC.format(name), timeout=120) as r:
            raw = r.read()
        if hashlib.sha256(raw).hexdigest() != expected:
            sys.exit(f"error: {name} does not match its published checksum")
        pairs = [line.split() for line in raw.splitlines() if line]
        if [int(rank) for _, rank in pairs] != list(range(len(pairs))):
            sys.exit(f"error: {name} ranks are not consecutive")
        path = os.path.join(OUT, f"{name}.txt")
        with open(path, "wb") as f:
            f.write(b"\n".join(token.rstrip(b"=") for token, _ in pairs))
        print(f"  {name:<12} {len(pairs):>7,} tokens  {os.path.getsize(path):>9,} bytes")


if __name__ == "__main__":
    main()
