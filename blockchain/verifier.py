from blockchain.block import Block, DEFAULT_CHAIN_FILE, load_chain_data
from blockchain.merkle import get_merkle_root


def verify_blockchain(filepath: str = DEFAULT_CHAIN_FILE) -> tuple[bool, str]:
    data = load_chain_data(filepath)
    raw_blocks = data.get("blocks", [])

    if not raw_blocks:
        return False, "Blockchain is empty"

    for i, raw_block in enumerate(raw_blocks):
        block = Block.from_dict(raw_block)

        if block.index != i:
            return False, f"Block {block.index}: wrong block number (expected {i})"

        if i > 0:
            prev_block = Block.from_dict(raw_blocks[i - 1])
            if block.previous_hash != prev_block.block_hash:
                return False, f"Block {block.index}: wrong previous block hash"

        # 2. Пересчёт и проверка Merkle root
        expected_merkle = get_merkle_root(block.records)
        if block.merkle_root != expected_merkle:
            return False, f"Block {block.index}: wrong Merkle root"

        expected_hash = block.calculate_hash()
        if block.block_hash != expected_hash:
            return False, f"Block {block.index}: wrong block hash"

        if i > 0 and not block.block_hash.startswith("00"):
            return False, f"Block {block.index}: hash does not start with 00"

    return True, "Blockchain is valid"