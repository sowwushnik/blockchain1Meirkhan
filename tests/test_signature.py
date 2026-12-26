import unittest
from crypto_librar.rsa import generate_keys
from crypto_librar.signature import sign, verify


class TestDigitalSignature(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.public_key_1, cls.private_key_1 = generate_keys(bits=512)
        cls.public_key_2, cls.private_key_2 = generate_keys(bits=512)
        cls.message = "Alice -> Bob: 30 coins"

    def test_valid_signature(self):
        signature = sign(self.message, self.private_key_1)
        self.assertTrue(verify(self.message, signature, self.public_key_1))

    def test_changed_message(self):
        signature = sign(self.message, self.private_key_1)
        tampered_message = "Alice -> Bob: 300 coins"
        self.assertFalse(verify(tampered_message, signature, self.public_key_1))

    def test_wrong_public_key(self):
        signature = sign(self.message, self.private_key_1)
        self.assertFalse(verify(self.message, signature, self.public_key_2))


if __name__ == "__main__":
    unittest.main()