# PROMPTS.md — Log of AI Requests (Assignment 2)

This file records the requests made to an AI assistant during the development of **Assignment 2 (Proof of Stake + UTXO)** in branch `assignment-2`.

## Tool Used
- Gemini (chat assistant)

## Requests Log

### Task 1 & Task 2 — RSA & Digital Signatures
1. **Prompt:** "Напиши signature.py"
   - **Purpose:** Implement RSA digital signature signing and verification using the custom `sha256` and `mod_pow` functions.
   - **Output:** `crypto_librar/signature.py`.

2. **Prompt:** "Напиши test_signature.py"
   - **Purpose:** Create unit tests for valid signature, tampered message, and wrong public key.
   - **Output:** `tests/test_signature.py`.

3. **Prompt:** Shared `RecursionError: maximum recursion depth exceeded` traceback from `crypto_librar/rsa.py` (`extended_gcd`).
   - **Purpose:** Debug infinite recursion in `extended_gcd`.
   - **Output:** Iterative version of `extended_gcd`.

4. **Prompt:** "Напиши test_rsa"
   - **Purpose:** Create unit tests for the small spec example ($p=61, q=53$), math helpers, key uniqueness, and encryption/decryption.
   - **Output:** `tests/test_rsa.py`.

### Task 3 — Accounts and Wallets
5. **Prompt:** "напиши wallet.py"
   - **Purpose:** Implement wallet/account management, RSA key storage in a separate JSON file, and UTXO balance calculation (`available` and `locked`).
   - **Output:** `blockchain/wallet.py`.

### Task 4 — Transactions and UTXO
6. **Prompt:** "Давай напишем transaction.py, test_transactions.py"
   - **Purpose:** Implement transaction structure, signing, and the 8 UTXO validation rules, plus unit tests.
   - **Output:** `blockchain/transaction.py`, `tests/test_transactions.py`.

### Task 5 — Proof of Stake
7. **Prompt:** "Task 5 сделай"
   - **Purpose:** Update block header (`validator`, `signature`), implement deterministic PoS validator selection, block signing, reward transaction, and a 100-block experiment test.
   - **Output:** `blockchain/block.py`, `blockchain/pos.py`, `tests/test_pos.py`.

### Task 6 — Full Verification
8. **Prompt:** "Task 6"
   - **Purpose:** Implement full chain verification from an empty UTXO set and unit tests for the 4 required attacks (changed amount, double spend, forged signature, wrong validator).
   - **Output:** `blockchain/verifier.py`, `tests/test_verify.py`.

9. **Prompt:** Shared test failures (`Block 0: wrong transaction id` and `total coins mismatch: actual 260, expected 270`).
   - **Purpose:** Fix operator precedence in `verifier.py` (`tx.id != tx.calculate_id()`) and ensure unique `tx.id` for reward transactions created in the same second in `test_verify.py`.
   - **Output:** Fixed `blockchain/verifier.py` and `tests/test_verify.py`.

### Task 7 — Console Client and Block Explorer
10. **Prompt:** "Пиши main.py"
    - **Purpose:** Implement CLI menu, multi-client support via `--wallet` and `--chain`, block explorer, transaction search, and the `View: virtual assistant` footer.
    - **Output:** `main.py`.

### Testing & Documentation
11. **Prompt:** "Напиши лист тестов для проверки на баги и ошибки" / "Есть ли еще тестовые команды?"
    - **Purpose:** Get a QA checklist and verification commands for the project.

12. **Prompt:** "Какие скриншоты, данные нужны для репорта" / "Мы README.md не обновили" / "Напиши PROMPTS.md"
    - **Purpose:** Checklist for the PDF report and drafts for `README.md` and `PROMPTS.md`.