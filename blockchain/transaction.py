import json
import time
from hashlibrar.sha256 import sha256
from crypto_librar.signature import sign, verify
from blockchain.wallet import parse_address


SYSTEM_TX_TYPES = {"faucet", "reward", "genesis"}
VALID_TX_TYPES = {"faucet", "reward", "genesis", "transfer", "stake", "unstake"}


def _canonical_json(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


class Transaction:
    def __init__(self, tx_type, inputs=None, outputs=None, note="", timestamp=None, tx_id=None):
        if tx_type not in VALID_TX_TYPES:
            raise ValueError(f"Unknown transaction type: {tx_type}")

        self.type = tx_type
        self.inputs = inputs if inputs is not None else []
        self.outputs = outputs if outputs is not None else []
        self.note = note
        self.timestamp = timestamp if timestamp is not None else int(time.time())
        self.id = tx_id if tx_id is not None else self.calculate_id()

    def payload_for_id(self):
        clean_inputs = [
            {"tx_id": inp["tx_id"], "output_index": inp["output_index"]}
            for inp in self.inputs
        ]
        return {
            "type": self.type,
            "inputs": clean_inputs,
            "outputs": self.outputs,
            "note": self.note,
            "timestamp": self.timestamp,
        }

    def payload_for_signature(self):
        clean_inputs = [
            {"tx_id": inp["tx_id"], "output_index": inp["output_index"]}
            for inp in self.inputs
        ]
        return {
            "type": self.type,
            "inputs": clean_inputs,
            "outputs": self.outputs,
            "note": self.note,
        }

    def calculate_id(self):
        return sha256(_canonical_json(self.payload_for_id()))

    def sign_inputs(self, private_key):
        msg = _canonical_json(self.payload_for_signature())
        sig = sign(msg, private_key)
        for inp in self.inputs:
            inp["signature"] = sig
        self.id = self.calculate_id()

    def to_dict(self):
        return {
            "id": self.id,
            "type": self.type,
            "inputs": self.inputs,
            "outputs": self.outputs,
            "note": self.note,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            tx_type=data["type"],
            inputs=data.get("inputs", []),
            outputs=data.get("outputs", []),
            note=data.get("note", ""),
            timestamp=data.get("timestamp"),
            tx_id=data.get("id"),
        )


def make_genesis_tx(validator_address, amount=50):
    return Transaction(
        tx_type="genesis",
        inputs=[],
        outputs=[{"address": validator_address, "amount": amount, "locked": True}],
        note="genesis validator stake",
    )


def make_faucet_tx(address, amount=100):
    return Transaction(
        tx_type="faucet",
        inputs=[],
        outputs=[{"address": address, "amount": amount, "locked": False}],
        note="new account faucet",
    )


def make_reward_tx(validator_address, amount=10):
    return Transaction(
        tx_type="reward",
        inputs=[],
        outputs=[{"address": validator_address, "amount": amount, "locked": False}],
        note="block reward",
    )


def apply_transaction_to_utxo(tx, utxo_set):
    for inp in tx.inputs:
        key = (inp["tx_id"], inp["output_index"])
        utxo_set.pop(key, None)

    for idx, out in enumerate(tx.outputs):
        utxo_set[(tx.id, idx)] = {
            "address": out["address"],
            "amount": out["amount"],
            "locked": bool(out.get("locked", False)),
        }


def validate_transaction(tx, utxo_set, pending_txs=None, expected_sender=None):
    if pending_txs is None:
        pending_txs = []

    if tx.type not in VALID_TX_TYPES:
        return False, f"Invalid transaction type: {tx.type}"

    output_sum = 0
    for out in tx.outputs:
        amount = out.get("amount")
        if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
            return False, "Amount must be a positive whole number"
        output_sum += amount

    if not tx.outputs:
        return False, "Transaction must have at least one output"

    if tx.type in SYSTEM_TX_TYPES:
        return True, "OK"

    if not tx.inputs:
        return False, "Non-system transaction must have at least one input"

    pending_spent = set()
    for p_tx in pending_txs:
        for p_inp in p_tx.inputs:
            pending_spent.add((p_inp["tx_id"], p_inp["output_index"]))

    seen_in_tx = set()
    input_sum = 0
    unstaked_amount = 0
    sign_msg = _canonical_json(tx.payload_for_signature())
    owner_address = expected_sender

    for inp in tx.inputs:
        ref = (inp.get("tx_id"), inp.get("output_index"))

        if ref in seen_in_tx:
            return False, f"Duplicate input {ref} used twice in the same transaction"
        if ref in pending_spent:
            return False, f"Input {ref} is already used in a waiting transaction"
        seen_in_tx.add(ref)

        if ref not in utxo_set:
            return False, f"Input {ref} does not exist or is already spent"

        utxo = utxo_set[ref]

        if owner_address is None:
            owner_address = utxo["address"]
        elif utxo["address"] != owner_address:
            return False, f"Input {ref} does not belong to sender"

        sig = inp.get("signature")
        if sig is None:
            return False, "Missing signature"
        pub_key = parse_address(utxo["address"])
        if not verify(sign_msg, sig, pub_key):
            return False, "Invalid signature"

        if tx.type in ("transfer", "stake") and utxo.get("locked", False):
            return False, f"Cannot spend locked output {ref} in a {tx.type} transaction"

        if tx.type == "unstake" and utxo.get("locked", False):
            unstaked_amount += utxo["amount"]

        input_sum += utxo["amount"]

    if input_sum != output_sum:
        return False, f"Input sum ({input_sum}) does not equal output sum ({output_sum})"

    if tx.type == "unstake":
        total_locked = sum(
            u["amount"] for u in utxo_set.values() if u.get("locked", False)
        )
        new_locked = sum(
            out["amount"] for out in tx.outputs if out.get("locked", False)
        )
        if total_locked - unstaked_amount + new_locked <= 0:
            return False, "Unstake rejected: no locked coins would remain in the system"

    return True, "OK"