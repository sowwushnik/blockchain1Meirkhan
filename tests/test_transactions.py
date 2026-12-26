import unittest
from crypto_librar.rsa import generate_keys
from blockchain.wallet import format_address
from blockchain.transaction import (
    Transaction,
    make_genesis_tx,
    make_faucet_tx,
    apply_transaction_to_utxo,
    validate_transaction,
)


class TestTransactions(unittest.TestCase):
    def setUp(self):
        self.alice_pub, self.alice_priv = generate_keys(bits=512)
        self.bob_pub, self.bob_priv = generate_keys(bits=512)
        self.alice_addr = format_address(self.alice_pub)
        self.bob_addr = format_address(self.bob_pub)

        self.utxo_set = {}
        self.alice_faucet = make_faucet_tx(self.alice_addr, 100)
        apply_transaction_to_utxo(self.alice_faucet, self.utxo_set)

        self.genesis_tx = make_genesis_tx(self.bob_addr, 50)
        apply_transaction_to_utxo(self.genesis_tx, self.utxo_set)

    def _make_alice_to_bob(self, amount=30, change=70):
        tx = Transaction(
            tx_type="transfer",
            inputs=[{"tx_id": self.alice_faucet.id, "output_index": 0, "signature": None}],
            outputs=[
                {"address": self.bob_addr, "amount": amount, "locked": False},
                {"address": self.alice_addr, "amount": change, "locked": False},
            ],
            note="for lunch",
        )
        tx.sign_inputs(self.alice_priv)
        return tx

    def test_valid_transfer(self):
        tx = self._make_alice_to_bob(30, 70)
        ok, reason = validate_transaction(tx, self.utxo_set, expected_sender=self.alice_addr)
        self.assertTrue(ok, reason)

    def test_reject_nonexistent_input(self):
        tx = Transaction(
            tx_type="transfer",
            inputs=[{"tx_id": "fake_id", "output_index": 0, "signature": None}],
            outputs=[{"address": self.bob_addr, "amount": 100, "locked": False}],
        )
        tx.sign_inputs(self.alice_priv)
        ok, reason = validate_transaction(tx, self.utxo_set)
        self.assertFalse(ok)
        self.assertIn("does not exist", reason)

    def test_reject_double_spend_in_mempool(self):
        tx1 = self._make_alice_to_bob(30, 70)
        tx2 = self._make_alice_to_bob(40, 60)
        ok, reason = validate_transaction(tx2, self.utxo_set, pending_txs=[tx1])
        self.assertFalse(ok)
        self.assertIn("waiting transaction", reason)

    def test_reject_wrong_owner(self):
        tx = self._make_alice_to_bob(30, 70)
        ok, reason = validate_transaction(tx, self.utxo_set, expected_sender=self.bob_addr)
        self.assertFalse(ok)
        self.assertIn("does not belong", reason)

    def test_reject_wrong_signature(self):
        tx = self._make_alice_to_bob(30, 70)
        tx.outputs[0]["amount"] = 90  # подделка суммы после подписи
        ok, reason = validate_transaction(tx, self.utxo_set)
        self.assertFalse(ok)
        self.assertIn("Invalid signature", reason)

    def test_reject_bad_amount(self):
        tx = Transaction(
            tx_type="transfer",
            inputs=[{"tx_id": self.alice_faucet.id, "output_index": 0, "signature": None}],
            outputs=[{"address": self.bob_addr, "amount": -10, "locked": False}],
        )
        tx.sign_inputs(self.alice_priv)
        ok, reason = validate_transaction(tx, self.utxo_set)
        self.assertFalse(ok)
        self.assertIn("positive whole number", reason)

    def test_reject_mismatched_sums(self):
        tx = self._make_alice_to_bob(40, 70)  # 40 + 70 = 110 != 100
        ok, reason = validate_transaction(tx, self.utxo_set)
        self.assertFalse(ok)
        self.assertIn("does not equal", reason)

    def test_reject_spending_locked_output(self):
        tx = Transaction(
            tx_type="transfer",
            inputs=[{"tx_id": self.genesis_tx.id, "output_index": 0, "signature": None}],
            outputs=[{"address": self.alice_addr, "amount": 50, "locked": False}],
        )
        tx.sign_inputs(self.bob_priv)
        ok, reason = validate_transaction(tx, self.utxo_set)
        self.assertFalse(ok)
        self.assertIn("locked output", reason)

    def test_reject_unstake_leaving_no_locked_coins(self):
        tx = Transaction(
            tx_type="unstake",
            inputs=[{"tx_id": self.genesis_tx.id, "output_index": 0, "signature": None}],
            outputs=[{"address": self.bob_addr, "amount": 50, "locked": False}],
        )
        tx.sign_inputs(self.bob_priv)
        ok, reason = validate_transaction(tx, self.utxo_set)
        self.assertFalse(ok)
        self.assertIn("no locked coins", reason)


if __name__ == "__main__":
    unittest.main()