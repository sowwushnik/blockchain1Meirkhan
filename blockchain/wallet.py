import json
import os
from crypto_librar.rsa import generate_keys


def format_address(public_key):
    e, n = public_key
    return f"{e}:{n}"


def parse_address(address_str):
    e_str, n_str = address_str.split(":")
    return int(e_str), int(n_str)


def short_address(address_str):
    if len(address_str) <= 12:
        return address_str
    return f"{address_str[:4]}...{address_str[-4:]}"


class Wallet:
    def __init__(self, wallet_file="wallet.json"):
        self.wallet_file = wallet_file
        self.accounts = {}
        self.load()

    def load(self):
        if os.path.exists(self.wallet_file):
            with open(self.wallet_file, "r", encoding="utf-8") as f:
                self.accounts = json.load(f)
        else:
            self.accounts = {}

    def save(self):
        with open(self.wallet_file, "w", encoding="utf-8") as f:
            json.dump(self.accounts, f, indent=2)

    def create_account(self, name, bits=512):
        if name in self.accounts:
            raise ValueError(f"Account '{name}' already exists in this wallet.")

        pub_key, priv_key = generate_keys(bits=bits)
        address = format_address(pub_key)

        self.accounts[name] = {
            "name": name,
            "address": address,
            "public_key": [pub_key[0], pub_key[1]],
            "private_key": [priv_key[0], priv_key[1]],
        }
        self.save()
        return self.accounts[name]

    def get_account(self, name):
        if name not in self.accounts:
            raise ValueError(f"Account '{name}' not found in wallet.")
        return self.accounts[name]

    def get_private_key(self, name):
        acc = self.get_account(name)
        return tuple(acc["private_key"])

    def get_public_key(self, name):
        acc = self.get_account(name)
        return tuple(acc["public_key"])

    def get_address(self, name):
        return self.get_account(name)["address"]

    def find_name_by_address(self, address):
        for name, acc in self.accounts.items():
            if acc["address"] == address:
                return name
        return None

    def list_accounts(self):
        return list(self.accounts.values())

    @staticmethod
    def calculate_balance(address, utxo_set):
        available = 0
        locked = 0
        for utxo in utxo_set.values():
            if utxo.get("address") == address:
                if utxo.get("locked", False):
                    locked += utxo["amount"]
                else:
                    available += utxo["amount"]
        return available, locked

    def display_account_summary(self, name, utxo_set):
        acc = self.get_account(name)
        available, locked = self.calculate_balance(acc["address"], utxo_set)
        return f"{name} ({short_address(acc['address'])}) | Available: {available} | Locked: {locked}"