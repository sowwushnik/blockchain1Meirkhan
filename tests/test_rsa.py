import unittest
from crypto_librar.rsa import generate_keys, encrypt, decrypt, is_prime, mod_pow, gcd


class TestRSA(unittest.TestCase):
    def test_small_example_from_spec(self):
        public_key = (17, 3233)
        private_key = (2753, 3233)
        message = 65

        ciphertext = encrypt(message, public_key)
        self.assertEqual(ciphertext, 2790)

        decrypted = decrypt(ciphertext, private_key)
        self.assertEqual(decrypted, 65)

    def test_math_helpers(self):
        self.assertTrue(is_prime(61))
        self.assertTrue(is_prime(53))
        self.assertFalse(is_prime(561))
        self.assertEqual(gcd(48, 18), 6)
        self.assertEqual(mod_pow(65, 17, 3233), 2790)

    def test_generate_keys_are_unique(self):
        pub1, priv1 = generate_keys(bits=512)
        pub2, priv2 = generate_keys(bits=512)
        self.assertNotEqual(pub1, pub2)
        self.assertNotEqual(priv1, priv2)
        self.assertGreaterEqual(pub1[1].bit_length(), 511)

    def test_encrypt_decrypt_text_and_wrong_key(self):
        pub1, priv1 = generate_keys(bits=512)
        pub2, priv2 = generate_keys(bits=512)

        message = "Hello, Proof of Stake blockchain! This message is long enough to test splitting."
        ciphertext = encrypt(message, pub1)

        decrypted = decrypt(ciphertext, priv1)
        self.assertEqual(decrypted, message)

        wrong_decrypted = decrypt(ciphertext, priv2)
        self.assertNotEqual(wrong_decrypted, message)


if __name__ == "__main__":
    unittest.main()