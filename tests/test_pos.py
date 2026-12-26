import unittest
from hashlibrar.sha256 import sha256
from crypto_librar.rsa import generate_keys
from blockchain.wallet import format_address
from blockchain.block import create_genesis_block, Block
from blockchain.pos import select_validator, sign_block, verify_block_signature


class TestProofOfStake(unittest.TestCase):
    def test_select_validator_is_deterministic(self):
        stakes = {
            "addr_victor": 50,
            "addr_bob": 30,
            "addr_alice": 20,
        }
        v1 = select_validator("abc123", 1, stakes)
        v2 = select_validator("abc123", 1, stakes)
        self.assertEqual(v1, v2)
        self.assertIn(v1, stakes)

    def test_block_signature_verification(self):
        pub, priv = generate_keys(bits=512)
        addr = format_address(pub)
        genesis = create_genesis_block(addr, stake_amount=50)

        block = Block(
            index=1,
            previous_hash=genesis.block_hash,
            transactions=[],
            validator=addr,
        )
        sign_block(block, priv)
        self.assertTrue(verify_block_signature(block))

        block.timestamp += 10
        block.block_hash = block.calculate_hash()
        self.assertFalse(verify_block_signature(block))

    def test_100_blocks_experiment(self):
        stakes = {
            "Victor": 50,
            "Bob": 30,
            "Alice": 20,
        }
        counts = {name: 0 for name in stakes}
        prev_hash = "0" * 64
        total_blocks = 100

        for block_num in range(1, total_blocks + 1):
            chosen = select_validator(prev_hash, block_num, stakes)
            counts[chosen] += 1
            prev_hash = sha256(f"{prev_hash}|{block_num}|{chosen}")

        print("\n=== PoS Experiment (100 blocks, stakes 50/30/20) ===")
        for name, stake in stakes.items():
            share = (counts[name] / total_blocks) * 100
            print(f"{name}: {counts[name]} blocks ({share:.1f}% vs {stake}% stake)")

        self.assertEqual(sum(counts.values()), total_blocks)
        for name in stakes:
            self.assertGreater(counts[name], 0)


if __name__ == "__main__":
    unittest.main()