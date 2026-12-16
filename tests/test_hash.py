import unittest
from hashlibrar.sha256 import sha256


class TestSHA256(unittest.TestCase):
    def test_empty_string(self):
        expected = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        self.assertEqual(sha256(""), expected)

    def test_abc(self):
        expected = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        self.assertEqual(sha256("abc"), expected)

    def test_bytes_input(self):
        self.assertEqual(sha256(b"abc"), sha256("abc"))

    def test_deterministic(self):
        self.assertEqual(sha256("Blockchain 1"), sha256("Blockchain 1"))

    def test_avalanche_effect(self):
        hash1 = sha256("Hello, world!")
        hash2 = sha256("Hello, world?")

        diff_bits = bin(int(hash1, 16) ^ int(hash2, 16)).count("1")
        print(f"\nAvalanche effect: changed {diff_bits} out of 256 bits ({diff_bits / 256:.1%})")

        self.assertGreater(diff_bits, 80)


if __name__ == "__main__":
    unittest.main()