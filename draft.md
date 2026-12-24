# Assignment 1 Report Draft — Bitcoin-style Mining

## Statement of Contribution (Start)
In this assignment, I organized the public Git repository, structured the project modules, ran the console clients (`Miner1` and `Miner2`), verified the blockchain, tested tampering in `chain.json`, and captured all required screenshots. I used an AI assistant to help generate the initial implementation of SHA-256, Merkle tree, block/file handling, Proof of Work miner, verifier, console client, unit tests, and documentation templates (logged in `PROMPTS.md`).

## Git Repository
- **Repository:** https://github.com/sowwushnik/blockchain1Meirkhan/tree/assignment-1
- **Branch:** `assignment-1`
- **Last commit hash (full):** `<вставьте вывод git rev-parse HEAD>`
- **Author stats (`git shortlog -sn`):**
  - `8  sowwushnik-alt`
- **Commit log (`git log --oneline`):**
  - `4b8af63` working with md files
  - `cade63b` verifier with main
  - `f8dc749` miners
  - `36bee5a` block
  - `b28177d` merkle tree
  - `f553f4a` sha256
  - `1070cce` setup base
  - `ae5db9d` first commit

---

## Task 1. Hash function by hand (`hashlibrar/sha256.py`)
- **Written by:** AI-assisted (see `PROMPTS.md`)
- **Use of tools:** Asked for a Python SHA-256 implementation without cryptographic libraries.
- **Code snippet (`hashlibrar/sha256.py`, lines 18–31):**
```python
def _rotr(value: int, shift: int) -> int:
    return ((value >> shift) | (value << (32 - shift))) & 0xffffffff


def _pad_message(data: bytes) -> bytearray:
    bit_length = len(data) * 8
    padded = bytearray(data)
    padded.append(0x80)

    while (len(padded) % 64) != 56:
        padded.append(0x00)

    padded += bit_length.to_bytes(8, byteorder="big")
    return padded