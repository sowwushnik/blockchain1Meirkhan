from hashlibrar.sha256 import sha256
from crypto_librar.rsa import mod_pow


def _hash_to_int(message, n):
    hex_hash = sha256(message)
    h = int(hex_hash, 16)
    return h % n


def sign(message, private_key):
    d, n = private_key
    h = _hash_to_int(message, n)
    return mod_pow(h, d, n)


def verify(message, signature, public_key):
    e, n = public_key
    h = _hash_to_int(message, n)
    recovered = mod_pow(signature, e, n)
    return recovered == h