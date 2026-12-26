from hashlibrar.sha256 import sha256
from crypto_librar.signature import sign, verify
from blockchain.wallet import parse_address
from blockchain.block import Block, load_chain_data, save_chain_data, DEFAULT_CHAIN_FILE
from blockchain.transaction import (
    Transaction,
    make_reward_tx,
    apply_transaction_to_utxo,
)


BLOCK_REWARD = 10


def get_stakes_from_utxo(utxo_set):
    stakes = {}
    for utxo in utxo_set.values():
        if utxo.get("locked", False) and utxo["amount"] > 0:
            addr = utxo["address"]
            stakes[addr] = stakes.get(addr, 0) + utxo["amount"]
    return stakes


def build_utxo_set(blocks):
    utxo_set = {}
    for block in blocks:
        txs = block.transactions if isinstance(block, Block) else [
            Transaction.from_dict(t) for t in block["transactions"]
        ]
        for tx in txs:
            apply_transaction_to_utxo(tx, utxo_set)
    return utxo_set


def select_validator(previous_hash, block_number, stakes):
    total_stake = sum(amount for amount in stakes.values() if amount > 0)
    if total_stake <= 0:
        raise ValueError("No locked stakes available to select a validator.")

    seed = int(sha256(f"{previous_hash}{block_number}"), 16)
    ticket = seed % total_stake

    running_total = 0
    for address in sorted(stakes.keys()):
        amount = stakes[address]
        if amount <= 0:
            continue
        running_total += amount
        if running_total > ticket:
            return address

    return sorted(stakes.keys())[-1]


def sign_block(block, validator_private_key):
    block.block_hash = block.calculate_hash()
    block.signature = sign(block.block_hash, validator_private_key)
    return block


def verify_block_signature(block):
    if block.index == 0:
        return True
    if block.signature is None or not block.validator:
        return False
    pub_key = parse_address(block.validator)
    return verify(block.block_hash, block.signature, pub_key)


def create_block(wallet, filepath=DEFAULT_CHAIN_FILE):
    data = load_chain_data(filepath)
    blocks = [Block.from_dict(b) for b in data["blocks"]]
    last_block = blocks[-1]
    new_index = last_block.index + 1

    utxo_set = build_utxo_set(blocks)
    stakes = get_stakes_from_utxo(utxo_set)

    chosen_address = select_validator(last_block.block_hash, new_index, stakes)
    validator_name = wallet.find_name_by_address(chosen_address)

    if validator_name is None:
        return None, chosen_address, f"Not your turn! Selected validator address: {chosen_address[:12]}..."

    pending_txs = [Transaction.from_dict(t) for t in data.get("pending_transactions", [])]
    reward_tx = make_reward_tx(chosen_address, amount=BLOCK_REWARD)
    block_txs = [reward_tx] + pending_txs

    new_block = Block(
        index=new_index,
        previous_hash=last_block.block_hash,
        transactions=block_txs,
        validator=chosen_address,
    )

    priv_key = wallet.get_private_key(validator_name)
    sign_block(new_block, priv_key)

    data["blocks"].append(new_block.to_dict())
    data["pending_transactions"] = []
    save_chain_data(data, filepath)

    return new_block, chosen_address, f"Block {new_index} created by {validator_name}"