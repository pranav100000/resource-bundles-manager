CHUNK_SIZE = 8192
MAX_HASHES_PER_REQUEST = 1000
MAX_PATH_LENGTH = 4096
BUNDLE_ID_LENGTH = 12
HASH_LENGTH = 64
HEX_CHARS = frozenset("0123456789abcdef")


def is_valid_hash(value: str) -> bool:
    return len(value) == HASH_LENGTH and all(c in HEX_CHARS for c in value)


def is_valid_bundle_id(value: str) -> bool:
    return len(value) == BUNDLE_ID_LENGTH and all(c in HEX_CHARS for c in value)
