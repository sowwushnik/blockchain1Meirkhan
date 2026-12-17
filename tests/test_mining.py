import os
import tempfile
import unittest
from blockchain.block import add_pending_record, load_chain_data
from blockchain.miner import mine_block


class TestMining(unittest.TestCase):
    def setUp(self):
        self.temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
        self.temp_path = self.temp_file.name
        self.temp_file.close()
        os.remove(self.temp_path)  

    def tearDown(self):
        if os.path.exists(self.temp_path):
            os.remove(self.temp_path)

    def test_mine_block_with_pending_records(self):
        add_pending_record("Alice -> Bob: 30", self.temp_path)
        add_pending_record("Bob -> Carol: 10", self.temp_path)

        mined_block = mine_block("Miner1", self.temp_path)

        self.assertEqual(mined_block.index, 1)
        self.assertEqual(mined_block.miner, "Miner1")
        self.assertTrue(mined_block.block_hash.startswith("00"))
        self.assertEqual(mined_block.records[0], "reward -> Miner1: 50")
        self.assertEqual(len(mined_block.records), 3)

        data = load_chain_data(self.temp_path)
        self.assertEqual(data["pending_records"], [])
        self.assertEqual(len(data["blocks"]), 2)

    def test_mine_empty_pending_records(self):
        mined_block = mine_block("Miner2", self.temp_path)
        self.assertTrue(mined_block.block_hash.startswith("00"))
        self.assertEqual(mined_block.records, ["reward -> Miner2: 50"])


if __name__ == "__main__":
    unittest.main()