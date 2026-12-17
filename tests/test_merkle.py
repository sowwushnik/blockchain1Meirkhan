import unittest
from blockchain.merkle import get_merkle_root, get_merkle_proof, verify_merkle_proof
from hashlibrar.sha256 import sha256


class TestMerkleTree(unittest.TestCase):
    def test_two_records(self):
        expected = "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da"
        self.assertEqual(get_merkle_root(["a", "b"]), expected)

    def test_three_records_odd_duplication(self):
        expected = "0bdf27bf7ec894ca7cadfe491ec1a3ece840f117989e8c5e9bd7086467bf6c38"
        self.assertEqual(get_merkle_root(["a", "b", "c"]), expected)

    def test_single_record(self):
        self.assertEqual(get_merkle_root(["only_one"]), sha256("only_one"))

    def test_merkle_proof_valid_and_tampered(self):
        records = ["Alice -> Bob: 10", "Bob -> Carol: 5", "Carol -> Dave: 2"]
        root = get_merkle_root(records)

        for idx, rec in enumerate(records):
            proof = get_merkle_proof(records, idx)
            self.assertTrue(verify_merkle_proof(rec, proof, root))
            self.assertFalse(verify_merkle_proof(rec + " (edited)", proof, root))


if __name__ == "__main__":
    unittest.main()