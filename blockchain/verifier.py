from blockchain.merkle import get_merkle_root
from blockchain.block import Block, load_chain_data, DEFAULT_CHAIN_FILE
from blockchain.transaction import (
    validate_transaction,
    apply_transaction_to_utxo,
)
from blockchain.pos import (
    BLOCK_REWARD,
    get_stakes_from_utxo,
    select_validator,
    verify_block_signature,
)


def verify_blockchain_blocks(blocks):
    if not blocks:
        return False, "Block 0: blockchain is empty"

    utxo_set = {}
    faucet_accounts = set()
    genesis_validator = None
    previous_hash = "0" * 64

    for expected_index, block in enumerate(blocks):
        if block.index != expected_index:
            return False, f"Block {block.index}: wrong block number (expected {expected_index})"

        if block.index > 0 and block.previous_hash != previous_hash:
            return False, f"Block {block.index}: wrong previous hash"

        tx_ids = [tx.id for tx in block.transactions]
        calc_merkle = get_merkle_root(tx_ids)
        if calc_merkle != block.merkle_root:
            return False, f"Block {block.index}: wrong Merkle root"

        calc_hash = block.calculate_hash()
        if calc_hash != block.block_hash:
            return False, f"Block {block.index}: wrong block hash"

        if block.index == 0:
            if len(block.transactions) != 1 or block.transactions[0].type != "genesis":
                return False, "Block 0: genesis block must contain exactly one genesis transaction"
            gen_tx = block.transactions[0]
            if len(gen_tx.outputs) != 1 or gen_tx.outputs[0]["amount"] != 50 or not gen_tx.outputs[0].get("locked", False):
                return False, "Block 0: genesis transaction must give 50 locked coins to starting validator"
            genesis_validator = gen_tx.outputs[0]["address"]
        else:
            stakes_before = get_stakes_from_utxo(utxo_set)
            try:
                expected_validator = select_validator(block.previous_hash, block.index, stakes_before)
            except ValueError as e:
                return False, f"Block {block.index}: {e}"

            if block.validator != expected_validator:
                return False, f"Block {block.index}: wrong validator"

            if not verify_block_signature(block):
                return False, f"Block {block.index}: wrong validator signature"

        reward_count = 0
        for tx in block.transactions:
            if tx.id != tx.calculate_id():
                return False, f"Block {block.index}: wrong transaction id"

            if tx.type == "faucet":
                if len(tx.outputs) != 1 or tx.outputs[0]["amount"] != 100 or tx.outputs[0].get("locked", False):
                    return False, f"Block {block.index}: invalid faucet transaction"
                addr = tx.outputs[0]["address"]
                if addr == genesis_validator:
                    return False, f"Block {block.index}: starting validator cannot receive faucet coins"
                if addr in faucet_accounts:
                    return False, f"Block {block.index}: duplicate faucet for account"
                faucet_accounts.add(addr)

            elif tx.type == "reward":
                reward_count += 1
                if block.index == 0:
                    return False, "Block 0: genesis block cannot contain reward transaction"
                if len(tx.outputs) != 1 or tx.outputs[0]["amount"] != BLOCK_REWARD:
                    return False, f"Block {block.index}: invalid reward amount"
                if tx.outputs[0]["address"] != block.validator:
                    return False, f"Block {block.index}: reward sent to wrong address"

            elif tx.type == "genesis":
                if block.index != 0:
                    return False, f"Block {block.index}: genesis transaction allowed only in block 0"

            else:
                ok, reason = validate_transaction(tx, utxo_set, pending_txs=[])
                if not ok:
                    return False, f"Block {block.index}: {reason}"

            apply_transaction_to_utxo(tx, utxo_set)

        if block.index > 0 and reward_count != 1:
            return False, f"Block {block.index}: must contain exactly one reward transaction (found {reward_count})"

        previous_hash = block.block_hash

    blocks_after_genesis = len(blocks) - 1
    expected_total = 50 + 100 * len(faucet_accounts) + BLOCK_REWARD * blocks_after_genesis
    actual_total = sum(u["amount"] for u in utxo_set.values())
    if actual_total != expected_total:
        return False, f"Block {len(blocks) - 1}: total coins mismatch (actual {actual_total}, expected {expected_total})"

    return True, "Blockchain is valid"


def verify_blockchain(filepath=DEFAULT_CHAIN_FILE):
    data = load_chain_data(filepath)
    blocks = [Block.from_dict(b) for b in data["blocks"]]
    return verify_blockchain_blocks(blocks)