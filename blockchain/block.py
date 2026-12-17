import json
import os
from datetime import datetime, timezone
from hashlibrar.sha256 import sha256
from blockchain.merkle import get_merkle_root

DEFAULT_CHAIN_FILE = "chain.json"


class Block:
    def __init__(
        self,
        index: int,
        timestamp: str,
        previous_hash: str,
        merkle_root: str,
        miner: str,
        nonce: int,
        records: list[str],
        block_hash: str | None = None,
    ):
        self.index = index
        self.timestamp = timestamp
        self.previous_hash = previous_hash
        self.merkle_root = merkle_root
        self.miner = miner
        self.nonce = nonce
        self.records = records
        self.block_hash = block_hash if block_hash is not None else self.calculate_hash()

    def calculate_hash(self) -> str:
        header_str = (
            f"{self.index}|{self.timestamp}|{self.previous_hash}|"
            f"{self.merkle_root}|{self.miner}|{self.nonce}"
        )
        return sha256(header_str)

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "previous_hash": self.previous_hash,
            "merkle_root": self.merkle_root,
            "miner": self.miner,
            "nonce": self.nonce,
            "block_hash": self.block_hash,
            "records": self.records,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Block":
        return cls(
            index=data["index"],
            timestamp=data["timestamp"],
            previous_hash=data["previous_hash"],
            merkle_root=data["merkle_root"],
            miner=data["miner"],
            nonce=data["nonce"],
            records=data["records"],
            block_hash=data["block_hash"],
        )


def create_genesis_block() -> Block:
    records = ["Genesis Block - Assignment 1"]
    merkle_root = get_merkle_root(records)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    return Block(
        index=0,
        timestamp=timestamp,
        previous_hash="0" * 64,
        merkle_root=merkle_root,
        miner="Genesis",
        nonce=0,
        records=records,
    )


def load_chain_data(filepath: str = DEFAULT_CHAIN_FILE) -> dict:
    if not os.path.exists(filepath):
        genesis = create_genesis_block()
        initial_data = {
            "blocks": [genesis.to_dict()],
            "pending_records": [],
        }
        save_chain_data(initial_data, filepath)
        return initial_data

    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def save_chain_data(data: dict, filepath: str = DEFAULT_CHAIN_FILE) -> None:
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def add_pending_record(record: str, filepath: str = DEFAULT_CHAIN_FILE) -> None:
    data = load_chain_data(filepath)
    data["pending_records"].append(record)
    save_chain_data(data, filepath)