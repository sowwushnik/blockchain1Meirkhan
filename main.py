import argparse
import os
from blockchain.wallet import Wallet, short_address
from blockchain.block import (
    Block,
    load_chain_data,
    save_chain_data,
    DEFAULT_CHAIN_FILE,
)
from blockchain.transaction import (
    Transaction,
    make_faucet_tx,
    validate_transaction,
    apply_transaction_to_utxo,
)
from blockchain.pos import (
    build_utxo_set,
    get_stakes_from_utxo,
    select_validator,
    create_block,
)
from blockchain.verifier import verify_blockchain


def print_footer():
    print("\nView: virtual assistant")


def ensure_chain_exists(wallet, chain_file):
    """Если файла цепи ещё нет — создаём genesis-блок со стартовым валидатором (50 locked)."""
    if os.path.exists(chain_file):
        return

    print(f"Chain file '{chain_file}' not found. Initializing genesis block...")
    accounts = wallet.list_accounts()
    if not accounts:
        name = input("Enter starting validator account name (e.g. Victor): ").strip() or "Victor"
        print(f"Generating RSA keys for '{name}'...")
        acc = wallet.create_account(name, bits=512)
    else:
        acc = accounts[0]
        name = acc["name"]

    load_chain_data(chain_file, genesis_validator_address=acc["address"])
    print(f"Genesis block created! Starting validator: {name} ({short_address(acc['address'])}) with 50 locked coins.")


def get_current_utxo_and_pending(chain_file):
    data = load_chain_data(chain_file)
    blocks = [Block.from_dict(b) for b in data["blocks"]]
    utxo_set = build_utxo_set(blocks)
    pending_txs = [Transaction.from_dict(t) for t in data.get("pending_transactions", [])]
    return data, blocks, utxo_set, pending_txs


def select_utxos_for_amount(address, amount, utxo_set, locked=False, pending_txs=None):
    """Подбирает нужные UTXO для заданной суммы (учитывая уже занятые в pending)."""
    pending_spent = set()
    if pending_txs:
        for p_tx in pending_txs:
            for inp in p_tx.inputs:
                pending_spent.add((inp["tx_id"], inp["output_index"]))

    selected = []
    total = 0
    for (tx_id, idx), utxo in utxo_set.items():
        if utxo["address"] != address:
            continue
        if bool(utxo.get("locked", False)) != locked:
            continue
        if (tx_id, idx) in pending_spent:
            continue
        selected.append({"tx_id": tx_id, "output_index": idx, "signature": None})
        total += utxo["amount"]
        if total >= amount:
            break

    return selected, total


def action_create_account(wallet, chain_file):
    name = input("New account name: ").strip()
    if not name:
        print("Account name cannot be empty.")
        return

    try:
        print(f"Generating RSA keys for '{name}'...")
        acc = wallet.create_account(name, bits=512)
    except ValueError as e:
        print(f"Error: {e}")
        return

    data = load_chain_data(chain_file)
    faucet_tx = make_faucet_tx(acc["address"], amount=100)
    data["pending_transactions"].append(faucet_tx.to_dict())
    save_chain_data(data, chain_file)

    print(f"Created account: {name} ({short_address(acc['address'])})")
    print("Faucet transaction (100 coins) added to pending list. Create a block to confirm it.")


def action_show_accounts(wallet, chain_file):
    _, blocks, utxo_set, _ = get_current_utxo_and_pending(chain_file)
    accounts = wallet.list_accounts()
    if not accounts:
        print("No accounts in this wallet yet.")
        return

    print("\n--- Wallet Accounts ---")
    for acc in accounts:
        print(" ", wallet.display_account_summary(acc["name"], utxo_set))

    stakes = get_stakes_from_utxo(utxo_set)
    last_block = blocks[-1]
    if stakes:
        next_val = select_validator(last_block.block_hash, last_block.index + 1, stakes)
        name = wallet.find_name_by_address(next_val)
        label = f"{name} ({short_address(next_val)})" if name else short_address(next_val)
        print(f"\nNext block (#{last_block.index + 1}) validator: {label}")


def action_send_coins(wallet, chain_file):
    sender_name = input("From account name: ").strip()
    try:
        sender_addr = wallet.get_address(sender_name)
        sender_priv = wallet.get_private_key(sender_name)
    except ValueError as e:
        print(f"Error: {e}")
        return

    recipient_input = input("To account name (or full address 'e:n'): ").strip()
    try:
        recipient_addr = wallet.get_address(recipient_input)
    except ValueError:
        if ":" in recipient_input:
            recipient_addr = recipient_input
        else:
            print(f"Account '{recipient_input}' not found in wallet. Enter full address 'e:n' for external account.")
            return

    try:
        amount = int(input("Amount (whole positive number): ").strip())
    except ValueError:
        print("Error: amount must be a whole number.")
        return

    if amount <= 0:
        print("Error: amount must be positive.")
        return

    note = input("Note (optional): ").strip()

    data, _, utxo_set, pending_txs = get_current_utxo_and_pending(chain_file)
    inputs, total = select_utxos_for_amount(sender_addr, amount, utxo_set, locked=False, pending_txs=pending_txs)

    if total < amount:
        print(f"Error: insufficient available funds (available for new tx: {total}, needed: {amount}).")
        return

    outputs = [{"address": recipient_addr, "amount": amount, "locked": False}]
    change = total - amount
    if change > 0:
        outputs.append({"address": sender_addr, "amount": change, "locked": False})

    tx = Transaction(tx_type="transfer", inputs=inputs, outputs=outputs, note=note)
    tx.sign_inputs(sender_priv)

    ok, reason = validate_transaction(tx, utxo_set, pending_txs=pending_txs, expected_sender=sender_addr)
    if not ok:
        print(f"Transaction rejected: {reason}")
        return

    data["pending_transactions"].append(tx.to_dict())
    save_chain_data(data, chain_file)
    print(f"Transfer added to pending list! TX ID: {tx.id}")


def action_stake_or_unstake(wallet, chain_file, tx_type="stake"):
    name = input("Account name: ").strip()
    try:
        addr = wallet.get_address(name)
        priv = wallet.get_private_key(name)
    except ValueError as e:
        print(f"Error: {e}")
        return

    try:
        amount = int(input(f"Amount to {tx_type}: ").strip())
    except ValueError:
        print("Error: amount must be a whole number.")
        return

    if amount <= 0:
        print("Error: amount must be positive.")
        return

    data, _, utxo_set, pending_txs = get_current_utxo_and_pending(chain_file)
    from_locked = tx_type == "unstake"
    to_locked = tx_type == "stake"

    inputs, total = select_utxos_for_amount(addr, amount, utxo_set, locked=from_locked, pending_txs=pending_txs)
    if total < amount:
        kind = "locked" if from_locked else "available"
        print(f"Error: insufficient {kind} funds (found: {total}, needed: {amount}).")
        return

    outputs = [{"address": addr, "amount": amount, "locked": to_locked}]
    change = total - amount
    if change > 0:
        outputs.append({"address": addr, "amount": change, "locked": from_locked})

    tx = Transaction(tx_type=tx_type, inputs=inputs, outputs=outputs, note=f"{tx_type} {amount} coins")
    tx.sign_inputs(priv)

    ok, reason = validate_transaction(tx, utxo_set, pending_txs=pending_txs, expected_sender=addr)
    if not ok:
        print(f"{tx_type.capitalize()} rejected: {reason}")
        return

    data["pending_transactions"].append(tx.to_dict())
    save_chain_data(data, chain_file)
    print(f"{tx_type.capitalize()} transaction added to pending list! TX ID: {tx.id}")


def action_create_block(wallet, chain_file):
    block, _, msg = create_block(wallet, filepath=chain_file)
    print(msg)
    if block is not None:
        print(f"Block hash: {block.block_hash}")
        print(f"Transactions in block: {len(block.transactions)}")


def action_verify(chain_file):
    ok, msg = verify_blockchain(filepath=chain_file)
    print(msg)


def action_block_explorer(wallet, chain_file):
    _, blocks, _, pending = get_current_utxo_and_pending(chain_file)
    print(f"\n--- Block Explorer ({len(blocks)} blocks, {len(pending)} pending txs) ---")
    for b in blocks:
        val_name = wallet.find_name_by_address(b.validator)
        val_label = f"{val_name} ({short_address(b.validator)})" if val_name else short_address(b.validator)
        print(
            f"Block #{b.index} | Hash: {b.block_hash[:12]}... | "
            f"Prev: {b.previous_hash[:12]}... | Validator: {val_label} | Txs: {len(b.transactions)}"
        )

    choice = input("\nEnter block number to view details (or Enter to return): ").strip()
    if not choice:
        return
    try:
        idx = int(choice)
        b = blocks[idx]
    except (ValueError, IndexError):
        print("Invalid block number.")
        return

    print(f"\n=== Block #{b.index} Details ===")
    print(f"Timestamp:   {b.timestamp}")
    print(f"Prev Hash:   {b.previous_hash}")
    print(f"Merkle Root: {b.merkle_root}")
    print(f"Validator:   {short_address(b.validator)}")
    print(f"Signature:   {str(b.signature)[:20]}..." if b.signature is not None else "Signature:   None (genesis)")
    print(f"Block Hash:  {b.block_hash}")
    print("Transactions:")
    for tx in b.transactions:
        print(f"  - [{tx.type}] ID: {tx.id} | Note: {tx.note}")
        for out in tx.outputs:
            lock_str = "LOCKED" if out.get("locked") else "avail"
            print(f"      -> {short_address(out['address'])}: {out['amount']} ({lock_str})")


def action_search_tx(chain_file):
    tx_id = input("Enter transaction ID (or prefix): ").strip()
    if not tx_id:
        return

    _, blocks, _, pending = get_current_utxo_and_pending(chain_file)
    for b in blocks:
        for tx in b.transactions:
            if tx.id.startswith(tx_id):
                print(f"\nFound in Block #{b.index}!")
                print(f"  ID:        {tx.id}")
                print(f"  Type:      {tx.type}")
                print(f"  Timestamp: {tx.timestamp}")
                print(f"  Note:      {tx.note}")
                print(f"  Inputs:    {len(tx.inputs)}")
                print("  Outputs:")
                for out in tx.outputs:
                    lock_str = "LOCKED" if out.get("locked") else "avail"
                    print(f"    -> {short_address(out['address'])}: {out['amount']} ({lock_str})")
                return

    for tx in pending:
        if tx.id.startswith(tx_id):
            print(f"\nFound in pending list (not yet in a block)!")
            print(f"  ID:   {tx.id}")
            print(f"  Type: {tx.type}")
            print(f"  Note: {tx.note}")
            return

    print("Transaction not found.")


def main():
    parser = argparse.ArgumentParser(description="Proof of Stake Blockchain Console Client")
    parser.add_argument("--wallet", default="wallet.json", help="Path to wallet JSON file")
    parser.add_argument("--chain", default=DEFAULT_CHAIN_FILE, help="Path to shared blockchain JSON file")
    args = parser.parse_args()

    wallet = Wallet(wallet_file=args.wallet)
    ensure_chain_exists(wallet, args.chain)

    while True:
        _, blocks, _, pending = get_current_utxo_and_pending(args.chain)
        print("\n=== PoS Blockchain Client ===")
        print(f"Wallet: {args.wallet} | Chain: {args.chain} | Blocks: {len(blocks)} | Pending: {len(pending)}")
        print("1. Create account (+100 faucet)")
        print("2. Show accounts & balances")
        print("3. Send coins (transfer)")
        print("4. Stake coins")
        print("5. Unstake coins")
        print("6. Create block (PoS)")
        print("7. Verify blockchain")
        print("8. Block explorer")
        print("9. Search transaction by ID")
        print("0. Exit")
        print_footer()

        choice = input("\nSelect option: ").strip()
        if choice == "1":
            action_create_account(wallet, args.chain)
        elif choice == "2":
            action_show_accounts(wallet, args.chain)
        elif choice == "3":
            action_send_coins(wallet, args.chain)
        elif choice == "4":
            action_stake_or_unstake(wallet, args.chain, tx_type="stake")
        elif choice == "5":
            action_stake_or_unstake(wallet, args.chain, tx_type="unstake")
        elif choice == "6":
            action_create_block(wallet, args.chain)
        elif choice == "7":
            action_verify(args.chain)
        elif choice == "8":
            action_block_explorer(wallet, args.chain)
        elif choice == "9":
            action_search_tx(args.chain)
        elif choice == "0":
            print("Goodbye!")
            print_footer()
            break
        else:
            print("Invalid option. Try again.")


if __name__ == "__main__":
    main()