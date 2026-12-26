import random

def mod_pow(base, exp, mod):
    result = 1
    base = base % mod
    while exp > 0:
        if exp & 1:
            result = (result * base) % mod
        exp >>= 1
        base = (base * base) % mod
    return result

def gcd(a, b):
    while b != 0:
        a, b = b, a%b
    return a

def extended_gcd(a, b):
    old_r, r = a, b
    old_x, x = 1, 0
    old_y, y = 0, 1

    while r != 0:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_x, x = x, old_x - q * x
        old_y, y = y, old_y - q * y

    return old_r, old_x, old_y

def is_prime(n, rounds = 20):
    if n < 2:
        return False
    small_prices = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
    for p in small_prices:
        if n == p:
            return True
        if n % p == 0:
            return False

    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1

    for _ in range(rounds):
        a = random.randrange(2, n - 1)
        x = mod_pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = mod_pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True

def mod_inverse(e, phi):
    g, x, _ = extended_gcd(e, phi)
    if g != 1:
        raise ValueError("Modular inverse does not exist")
    return x % phi

def generate_prime(bits):
    while True:
        candidate = random.getrandbits(bits)
        candidate |= (1 << (bits - 1)) | 1
        if is_prime(candidate):
            return candidate

def generate_keys(bits = 512):
    half_bits = bits // 2
    p = generate_prime(half_bits)
    q = generate_prime(half_bits)
    while p == q:
        q = generate_prime(half_bits)

    n = p * q
    phi = (p - 1) * (q - 1)

    e = 65537
    if gcd(e, phi) != 1:
        e = 3
        while gcd(e, phi) != 1:
            e += 2
    d = mod_inverse(e, phi)
    return (e, n), (d, n)

def encrypt(message, public_key):
    e, n = public_key
    if isinstance(message, int):
        if message >= n:
            raise ValueError("Integer message must be smaller than n")
        return mod_pow(message, e, n)

    data = message.encode("utf-8")
    chunk_size = max(1, (n.bit_length() - 1) // 8)
    chunks = []
    for i in range(0, len(data), chunk_size):
        part = int.from_bytes(data[i:i + chunk_size], "big")
        chunks.append(mod_pow(part, e, n))
    return chunks

def decrypt(ciphertext, private_key):
    d, n = private_key
    if isinstance(ciphertext, int):
        return mod_pow(ciphertext, d, n)

    result_bytes = bytearray()
    for block in ciphertext:
        part = mod_pow(block, d, n)
        length = max(1, (part.bit_length() + 7) // 8)
        result_bytes.extend(part.to_bytes(length, "big"))
    return result_bytes.decode("utf-8", errors="replace")