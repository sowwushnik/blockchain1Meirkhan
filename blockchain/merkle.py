from hashlibrar.sha256 import sha256


def get_merkle_root(records: list[str]) -> str:
    if not records:
        return sha256("")

    level = [sha256(record) for record in records]

    while len(level) > 1:
        if len(level) % 2 != 0:
            level.append(level[-1])

        next_level = []
        for i in range(0, len(level), 2):
            combined = level[i] + level[i + 1]
            next_level.append(sha256(combined))
        level = next_level

    return level[0]


def get_merkle_proof(records: list[str], index: int) -> list[tuple[str, str]]:
    if index < 0 or index >= len(records):
        raise IndexError("Record index out of range")

    level = [sha256(record) for record in records]
    proof = []
    idx = index

    while len(level) > 1:
        if len(level) % 2 != 0:
            level.append(level[-1])

        if idx % 2 == 0:
            sibling_hash = level[idx + 1]
            direction = "right"
        else:
            sibling_hash = level[idx - 1]
            direction = "left"

        proof.append((sibling_hash, direction))

        next_level = []
        for i in range(0, len(level), 2):
            next_level.append(sha256(level[i] + level[i + 1]))

        level = next_level
        idx //= 2

    return proof


def verify_merkle_proof(record: str, proof: list[tuple[str, str]], merkle_root: str) -> bool:
    current_hash = sha256(record)

    for sibling_hash, direction in proof:
        if direction == "left":
            current_hash = sha256(sibling_hash + current_hash)
        elif direction == "right":
            current_hash = sha256(current_hash + sibling_hash)
        else:
            return False

    return current_hash == merkle_root