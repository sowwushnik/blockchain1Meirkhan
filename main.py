from blockchain.block import (
    DEFAULT_CHAIN_FILE,
    add_pending_record,
    load_chain_data,
)
from blockchain.merkle import get_merkle_proof, verify_merkle_proof
from blockchain.miner import mine_block
from blockchain.verifier import verify_blockchain


def show_menu(miner_name: str, filepath: str, blocks_count: int) -> None:
    print("\n=== My Blockchain ===")
    print(f"Miner: {miner_name}")
    print(f"file: {filepath}")
    print(f"blocks: {blocks_count}")
    print("author: Meirkhan")
    print("interface: handmade")
    print("-" * 25)
    print("1. Add a record")
    print("2. Show waiting records")
    print("3. Mine")
    print("4. Verify")
    print("5. Show blocks and block details")
    print("6. Check a record with a Merkle proof")
    print("0. Exit")


def handle_add_record(filepath: str) -> None:
    record = input("Enter record (e.g. Alice -> Bob: 30): ").strip()
    if not record:
        print("Record cannot be empty.")
        return
    add_pending_record(record, filepath)
    print(f"Record added to waiting pool: {record}")


def handle_show_waiting(filepath: str) -> None:
    data = load_chain_data(filepath)
    pending = data.get("pending_records", [])
    if not pending:
        print("No waiting records.")
        return
    print(f"\nWaiting records ({len(pending)}):")
    for idx, rec in enumerate(pending, start=1):
        print(f"  {idx}. {rec}")


def handle_mine(miner_name: str, filepath: str) -> None:
    print(f"\nMining new block as {miner_name}...")
    new_block = mine_block(miner_name, filepath)
    print("Block mined successfully!")
    print(f"  Block number: {new_block.index}")
    print(f"  Records count: {len(new_block.records)}")
    print(f"  Merkle root: {new_block.merkle_root}")
    print(f"  Nonce found: {new_block.nonce}")
    print(f"  Block hash: {new_block.block_hash}")


def handle_verify(filepath: str) -> None:
    is_valid, message = verify_blockchain(filepath)
    if is_valid:
        print(f"\n[OK] {message}")
    else:
        print(f"\n[ERROR] {message}")


def handle_show_blocks(filepath: str) -> None:
    data = load_chain_data(filepath)
    blocks = data.get("blocks", [])
    print(f"\nTotal blocks: {len(blocks)}")
    for b in blocks:
        print("=" * 50)
        print(f"Block #{b['index']}")
        print(f"  Timestamp:     {b['timestamp']}")
        print(f"  Miner:         {b['miner']}")
        print(f"  Nonce:         {b['nonce']}")
        print(f"  Previous Hash: {b['previous_hash']}")
        print(f"  Merkle Root:   {b['merkle_root']}")
        print(f"  Block Hash:    {b['block_hash']}")
        print(f"  Records ({len(b['records'])}):")
        for idx, rec in enumerate(b["records"]):
            print(f"    [{idx}] {rec}")


def handle_merkle_proof(filepath: str) -> None:
    data = load_chain_data(filepath)
    blocks = data.get("blocks", [])

    try:
        block_num = int(input(f"Enter block number (0 - {len(blocks) - 1}): ").strip())
    except ValueError:
        print("Invalid block number.")
        return

    if block_num < 0 or block_num >= len(blocks):
        print("Block not found.")
        return

    block = blocks[block_num]
    records = block["records"]
    print(f"\nRecords in Block #{block_num}:")
    for idx, rec in enumerate(records):
        print(f"  [{idx}] {rec}")

    try:
        rec_idx = int(input("Enter record index to verify: ").strip())
    except ValueError:
        print("Invalid record index.")
        return

    if rec_idx < 0 or rec_idx >= len(records):
        print("Record index out of range.")
        return

    selected_record = records[rec_idx]
    proof = get_merkle_proof(records, rec_idx)
    is_valid = verify_merkle_proof(selected_record, proof, block["merkle_root"])

    print(f"\nMerkle proof for: '{selected_record}'")
    if not proof:
        print("  (Single record block — record hash equals Merkle root)")
    else:
        for step, (sibling_hash, direction) in enumerate(proof, start=1):
            print(f"  Step {step}: ({direction}) {sibling_hash}")

    print(f"Verification result: {'VALID' if is_valid else 'INVALID'}")


def main() -> None:
    miner_name = input("Enter miner name (e.g. Miner1): ").strip()
    if not miner_name:
        miner_name = "Miner1"

    filepath = DEFAULT_CHAIN_FILE

    load_chain_data(filepath)

    while True:
        data = load_chain_data(filepath)
        blocks_count = len(data.get("blocks", []))

        show_menu(miner_name, filepath, blocks_count)
        choice = input("\nSelect action: ").strip()

        if choice == "1":
            handle_add_record(filepath)
        elif choice == "2":
            handle_show_waiting(filepath)
        elif choice == "3":
            handle_mine(miner_name, filepath)
        elif choice == "4":
            handle_verify(filepath)
        elif choice == "5":
            handle_show_blocks(filepath)
        elif choice == "6":
            handle_merkle_proof(filepath)
        elif choice == "0":
            print("Exiting...")
            break
        else:
            print("Unknown option. Please try again.")


if __name__ == "__main__":
    main()