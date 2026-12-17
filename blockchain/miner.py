from datetime import datetime, timezone
from blockchain.block import Block, DEFAULT_CHAIN_FILE, load_chain_data, save_chain_data
from blockchain.merkle import get_merkle_root


def mine_block(miner_name: str, filepath: str = DEFAULT_CHAIN_FILE) -> Block:
    data = load_chain_data(filepath)
    last_block = Block.from_dict(data["blocks"][-1])

    reward_record = f"reward -> {miner_name}: 50"
    block_records = [reward_record] + data["pending_records"]

    merkle_root = get_merkle_root(block_records)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    new_index = last_block.index + 1

    nonce = 0
    while True:
        candidate = Block(
            index=new_index,
            timestamp=timestamp,
            previous_hash=last_block.block_hash,
            merkle_root=merkle_root,
            miner=miner_name,
            nonce=nonce,
            records=block_records,
        )
        if candidate.block_hash.startswith("00"):
            break
        nonce += 1

    data["blocks"].append(candidate.to_dict())
    data["pending_records"] = []
    save_chain_data(data, filepath)

    return candidate