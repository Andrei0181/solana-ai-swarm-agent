import base64
import hashlib
import json
import struct
import numpy as np

SOLANA_MEMO_PROGRAM_ID = "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
WALLET_ADDRESS = "7B7vyaugD9XaNnkNr7z7ANAExXK2r1s8eW6c2syHcx3i"

def pack_dod4_for_solana(weights: np.ndarray, block_size: int = 32) -> dict:
    """Упаковывает float32-веса в 4-битный бинарный пакет (<64 байт) для Solana Memo/PDA."""
    w = weights.astype(np.float32).ravel()
    n = len(w)
    pad = (block_size - (n % block_size)) % block_size
    w_pad = np.pad(w, (0, pad), mode="constant").reshape(-1, block_size)

    mins = w_pad.min(axis=1, keepdims=True)
    maxs = w_pad.max(axis=1, keepdims=True)
    scales = (maxs - mins) / 15.0
    scales[scales == 0.0] = 1.0

    q = np.clip(np.round((w_pad - mins) / scales), 0, 15).astype(np.uint8)
    packed_nibbles = ((q[:, 0::2] << 4) | (q[:, 1::2] & 0x0F)).tobytes()
    header = struct.pack("<HH", n, block_size) + mins.astype(np.float16).tobytes() + scales.astype(np.float16).tobytes()
    raw_blob = header + packed_nibbles

    b64_payload = base64.b64encode(raw_blob).decode("ascii")
    sha256_hex = hashlib.sha256(raw_blob).hexdigest()[:16]
    return {
        "program_id": SOLANA_MEMO_PROGRAM_ID,
        "authority": WALLET_ADDRESS,
        "byte_size": len(raw_blob),
        "sha256_prefix": sha256_hex,
        "memo_payload": f"DOD4:{sha256_hex}:{b64_payload}"
    }

def unpack_dod4_from_solana(memo_payload: str) -> np.ndarray:
    """Восстанавливает веса модели из ончейн-транзакции Solana Memo."""
    _, sha_expected, b64_data = memo_payload.split(":", 2)
    raw_blob = base64.b64decode(b64_data)
    assert hashlib.sha256(raw_blob).hexdigest()[:16] == sha_expected, "Checksum mismatch!"

    n, block_size = struct.unpack("<HH", raw_blob[:4])
    n_blocks = (n + block_size - 1) // block_size
    offset = 4
    mins = np.frombuffer(raw_blob[offset:offset + n_blocks * 2], dtype=np.float16).astype(np.float32).reshape(n_blocks, 1)
    offset += n_blocks * 2
    scales = np.frombuffer(raw_blob[offset:offset + n_blocks * 2], dtype=np.float16).astype(np.float32).reshape(n_blocks, 1)
    offset += n_blocks * 2

    packed = np.frombuffer(raw_blob[offset:], dtype=np.uint8).reshape(n_blocks, block_size // 2)
    unpacked = np.empty((n_blocks, block_size), dtype=np.float32)
    unpacked[:, 0::2] = ((packed >> 4) & 0x0F).astype(np.float32)
    unpacked[:, 1::2] = (packed & 0x0F).astype(np.float32)
    return (unpacked * scales + mins).ravel()[:n]

if __name__ == "__main__":
    rng = np.random.default_rng(108)
    orig_w = rng.uniform(-0.15, 0.25, size=64).astype(np.float32)
    tx_pkg = pack_dod4_for_solana(orig_w, block_size=32)
    restored_w = unpack_dod4_from_solana(tx_pkg["memo_payload"])
    mse = float(np.mean((orig_w - restored_w) ** 2))
    print("=== ON-CHAIN VERIFIABLE DOD 4-BIT WEIGHTS (SOLANA MEMO) ===")
    print(f"Размер бинарного пакета: {tx_pkg['byte_size']} байт (вместо {orig_w.nbytes} байт float32 — сжатие в {orig_w.nbytes / tx_pkg['byte_size']:.1f}x)")
    print(f"Ошибка восстановления MSE: {mse:.6f} | SHA-256: {tx_pkg['sha256_prefix']}")
    print(f"Готовый Memo-пакет для транзакции Solana:\n{tx_pkg['memo_payload']}")
