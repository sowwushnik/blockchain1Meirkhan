import json
import os
import time
from hashlibrar.sha256 import sha256
from blockchain.merkle import get_merkle_root
from blockchain.transaction import Transaction, make_genesis_tx


DEFAULT_CHAIN_FILE = "chain_pos.json"


class Block:
    def __init__(
        self,
        index,
        previous_hash,
        transactions,
        validator="",
        signature=None,
        timestamp=None,
        merkle_root=None,
        block_hash=None,
    ):
        self.index = index
        self.timestamp = timestamp if timestamp is not None else int(time.time())
        self.previous_hash = previous_hash
        self.transactions = transactions
        self.validator = validator
        self.signature = signature

        tx_strings = [tx.id for tx in self.transactions]
        self.merkle_root = merkle_root if merkle_root is not None else get_merkle_root(tx_strings)
        self.block_hash = block_hash if block_hash is not None else self.calculate_hash()

    def calculate_hash(self):
        header = (
            f"{self.index}|{self.timestamp}|{self.previous_hash}|"
            f"{self.merkle_root}|{self.validator}"
        )
        return sha256(header)

    def to_dict(self):
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "previous_hash": self.previous_hash,
            "merkle_root": self.merkle_root,
            "validator": self.validator,
            "signature": self.signature,
            "block_hash": self.block_hash,
            "transactions": [tx.to_dict() for tx in self.transactions],
        }

    @classmethod
    def from_dict(cls, data):
        txs = [Transaction.from_dict(tx_d) for tx_d in data.get("transactions", [])]
        return cls(
            index=data["index"],
            timestamp=data["timestamp"],
            previous_hash=data["previous_hash"],
            merkle_root=data["merkle_root"],
            validator=data.get("validator", ""),
            signature=data.get("signature"),
            block_hash=data.get("block_hash"),
            transactions=txs,
        )


def create_genesis_block(validator_address, stake_amount=50):
    genesis_tx = make_genesis_tx(validator_address, amount=stake_amount)
    return Block(
        index=0,
        previous_hash="0" * 64,
        transactions=[genesis_tx],
        validator=validator_address,
        signature=None,
    )


def save_chain_data(data, filepath=DEFAULT_CHAIN_FILE):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_chain_data(filepath=DEFAULT_CHAIN_FILE, genesis_validator_address=None):
    if not os.path.exists(filepath):
        if genesis_validator_address is None:
            raise FileNotFoundError(
                f"Chain file '{filepath}' not found and no genesis_validator_address provided."
            )
        genesis_block = create_genesis_block(genesis_validator_address, stake_amount=50)
        data = {
            "blocks": [genesis_block.to_dict()],
            "pending_transactions": [],
        }
        save_chain_data(data, filepath)
        return data

    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)