import copy
import unittest
from crypto_librar.rsa import generate_keys
from blockchain.wallet import format_address
from blockchain.block import Block, create_genesis_block
from blockchain.transaction import Transaction, make_faucet_tx, make_reward_tx
from blockchain.pos import sign_block
from blockchain.merkle import get_merkle_root
from blockchain.verifier import verify_blockchain_blocks


class TestFullVerification(unittest.TestCase):
    def setUp(self):
        self.v_pub, self.v_priv = generate_keys(bits=512)
        self.a_pub, self.a_priv = generate_keys(bits=512)
        self.b_pub, self.b_priv = generate_keys(bits=512)

        self.v_addr = format_address(self.v_pub)
        self.a_addr = format_address(self.a_pub)
        self.b_addr = format_address(self.b_pub)

        self.b0 = create_genesis_block(self.v_addr, stake_amount=50)

        self.faucet_a = make_faucet_tx(self.a_addr, 100)
        self.faucet_b = make_faucet_tx(self.b_addr, 100)
        r1 = make_reward_tx(self.v_addr, 10)
        r1.note = "block reward 1"
        r1.id = r1.calculate_id()
        self.b1 = Block(1, self.b0.block_hash, [r1, self.faucet_a, self.faucet_b], validator=self.v_addr)
        sign_block(self.b1, self.v_priv)

        tx = Transaction(
            tx_type="transfer",
            inputs=[{"tx_id": self.faucet_a.id, "output_index": 0, "signature": None}],
            outputs=[
                {"address": self.b_addr, "amount": 30, "locked": False},
                {"address": self.a_addr, "amount": 70, "locked": False},
            ],
            note="for lunch",
        )
        tx.sign_inputs(self.a_priv)
        r2 = make_reward_tx(self.v_addr, 10)
        r2.note = "block reward 2"
        r2.id = r2.calculate_id()
        self.b2 = Block(2, self.b1.block_hash, [r2, tx], validator=self.v_addr)
        sign_block(self.b2, self.v_priv)

        self.valid_chain = [self.b0, self.b1, self.b2]

    def test_valid_chain(self):
        ok, msg = verify_blockchain_blocks(self.valid_chain)
        self.assertTrue(ok, msg)

    def test_attack_1_changed_amount(self):
        chain = copy.deepcopy(self.valid_chain)
        chain[2].transactions[1].outputs[0]["amount"] = 90
        ok, msg = verify_blockchain_blocks(chain)
        self.assertFalse(ok)
        self.assertIn("Block 2", msg)

    def test_attack_2_double_spend(self):
        chain = copy.deepcopy(self.valid_chain)
        dup_tx = Transaction(
            tx_type="transfer",
            inputs=[{"tx_id": self.faucet_a.id, "output_index": 0, "signature": None}],
            outputs=[{"address": self.b_addr, "amount": 100, "locked": False}],
            note="double spend",
        )
        dup_tx.sign_inputs(self.a_priv)
        chain[2].transactions.append(dup_tx)
        chain[2].merkle_root = get_merkle_root([t.id for t in chain[2].transactions])
        sign_block(chain[2], self.v_priv)

        ok, msg = verify_blockchain_blocks(chain)
        self.assertFalse(ok)
        self.assertIn("already spent", msg)

    def test_attack_3_forged_signature(self):
        chain = copy.deepcopy(self.valid_chain)
        chain[2].transactions[1].inputs[0]["signature"] += 1
        ok, msg = verify_blockchain_blocks(chain)
        self.assertFalse(ok)
        self.assertIn("Invalid signature", msg)

    def test_attack_4_wrong_validator(self):
        chain = copy.deepcopy(self.valid_chain)
        chain[2].validator = self.a_addr
        sign_block(chain[2], self.a_priv)
        ok, msg = verify_blockchain_blocks(chain)
        self.assertFalse(ok)
        self.assertIn("wrong validator", msg)


if __name__ == "__main__":
    unittest.main()