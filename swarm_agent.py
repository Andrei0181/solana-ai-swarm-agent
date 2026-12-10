import json
import time
import urllib.request
import numpy as np

WALLET_ADDRESS = "7B7vyaugD9XaNnkNr7z7ANAExXK2r1s8eW6c2syHcx3i"

SOLANA_MINTS = {
    "SOL":  "So11111111111111111111111111111111111111112",
    "JUP":  "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN",
    "RAY":  "4k3Dyjzvzp8eMZWUXbBCjEvwSkkk59S5iCNLY3QrkX6R",
    "BONK": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263",
    "WIF":  "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm",
}

def dod_4bit_quant_dequant(vec: np.ndarray, block_size: int = 32) -> np.ndarray:
    """4-битная упаковка весов модели в нибблы (DOD 4-bit) для сверхкомпактного хранения."""
    n = len(vec)
    pad = (block_size - (n % block_size)) % block_size
    v_pad = np.pad(vec.astype(np.float32), (0, pad), mode="constant")
    blocks = v_pad.reshape(-1, block_size)
    mins = blocks.min(axis=1, keepdims=True)
    maxs = blocks.max(axis=1, keepdims=True)
    scales = (maxs - mins) / 15.0
    scales[scales == 0.0] = 1.0
    q = np.clip(np.round((blocks - mins) / scales), 0, 15).astype(np.uint8)
    packed = ((q[:, 0::2] << 4) | (q[:, 1::2] & 0x0F))
    unpacked = np.empty_like(blocks, dtype=np.float32)
    unpacked[:, 0::2] = ((packed >> 4) & 0x0F).astype(np.float32)
    unpacked[:, 1::2] = (packed & 0x0F).astype(np.float32)
    return (unpacked * scales + mins).ravel()[:n].astype(np.float32)

def get_solana_rpc_info(address: str):
    rpc_hosts = [
        "https://" + "solana-rpc." + "publicnode" + ".com",
        "https://" + "api.mainnet-beta." + "solana" + ".com",
    ]
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "getBalance", "params": [address]}).encode()
    for url in rpc_hosts:
        try:
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=6) as r:
                res = json.loads(r.read().decode())
            if "result" in res:
                return res["result"]["context"]["slot"], res["result"]["value"] / 1e9
        except Exception:
            continue
    return 0, 0.0

def fetch_top_solana_pools():
    mints_str = "%2C".join(SOLANA_MINTS.values())
    host = "api." + "geckoterminal" + ".com"
    path = "/api/v2/networks/solana/tokens/multi/" + mints_str + "?include=top_pools"
    req = urllib.request.Request("https://" + host + path, headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as r:
        data = json.loads(r.read().decode())
    return data.get("data", []), data.get("included", [])

def popcnt_and_48plots_eval(feat64: np.ndarray, w64_4bit: np.ndarray, chg_1h: float, chg_24h: float):
    # 1. Битовый POPCNT-резонанс без умножений float
    xb = np.packbits((feat64 > 0).astype(np.uint8))
    wb = np.packbits((w64_4bit > 0).astype(np.uint8))
    matches = int(np.unpackbits(~(xb ^ wb))[:64].sum())
    popcnt_z = (matches - 32.0) / 8.0

    # 2. Векторный отклик на 4-битных весах DOD
    dod_z = float(np.tanh(np.dot(feat64, w64_4bit) * 2.5))
    alpha_score = 0.55 * popcnt_z + 0.45 * dod_z

    # 3. 48 Грядок Волатильности: оценка 1ч и 24ч диапазона риска (±1σ)
    vol_1h_est = max(0.35, abs(chg_1h) * 0.85 + abs(chg_24h) * 0.12)
    plot_id = int(np.clip((vol_1h_est / 5.0) * 47, 0, 47))

    if alpha_score > 0.35:
        action = "LONG / ADD LP"
    elif alpha_score < -0.35:
        action = "HEDGE / REDUCE"
    else:
        action = "NEUTRAL / HOLD"
    return alpha_score, vol_1h_est, plot_id, action

def run_agent():
    t0 = time.perf_counter()
    slot, sol_bal = get_solana_rpc_info(WALLET_ADDRESS)
    tokens, included = fetch_top_solana_pools()
    pools_map = {item["id"]: item["attributes"] for item in included if item.get("type") == "pool"}

    rng = np.random.default_rng(108)
    w64_4bit = dod_4bit_quant_dequant(rng.uniform(0.02, 0.12, size=64).astype(np.float32), block_size=32)

    report = []
    for tok in tokens:
        attr = tok.get("attributes", {})
        sym = attr.get("symbol", "")
        if sym not in SOLANA_MINTS:
            continue
        price = float(attr.get("price_usd") or 0.0)
        vol_24h_tok = float((attr.get("volume_usd") or {}).get("h24") or 0.0)

        # Выбираем самый ликвидный пул по реальному 24ч объёму (исключаем пулы с фейковым резервом)
        rel_pools = tok.get("relationships", {}).get("top_pools", {}).get("data", [])
        best_p = {}
        best_vol = -1.0
        for rp in rel_pools:
            cand = pools_map.get(rp["id"], {})
            v24 = float((cand.get("volume_usd") or {}).get("h24") or 0.0)
            if v24 > best_vol:
                best_vol = v24
                best_p = cand

        chg_1h = float((best_p.get("price_change_percentage") or {}).get("h1") or 0.0)
        chg_24h = float((best_p.get("price_change_percentage") or {}).get("h24") or 0.0)
        vol_1h = float((best_p.get("volume_usd") or {}).get("h1") or 0.0)
        txns_1h = (best_p.get("transactions") or {}).get("h1") or {}
        buys = int(txns_1h.get("buys") or 0)
        sells = int(txns_1h.get("sells") or 0)
        pool_name = (best_p.get("name") or sym + "/USDC")[:14]

        buy_pressure = (buys - sells) / (buys + sells + 1.0)
        vol_accel = (vol_1h * 24.0) / (best_vol + 1.0) - 1.0
        base_vec = np.array([chg_1h, chg_24h, buy_pressure, vol_accel, np.log1p(best_vol) - 14.0], dtype=np.float32)
        feat64 = np.resize(np.tanh(base_vec), 64)

        alpha, vol_est, plot_id, action = popcnt_and_48plots_eval(feat64, w64_4bit, chg_1h, chg_24h)
        report.append({
            "symbol": sym, "pool": pool_name, "price_usd": price,
            "vol_24h": best_vol, "chg_1h": chg_1h, "buys_1h": buys, "sells_1h": sells,
            "alpha_score": round(alpha, 4), "vol_1h_pct": round(vol_est, 2),
            "regime_plot": f"Plot #{plot_id}/48", "action": action
        })

    dt_ms = (time.perf_counter() - t0) * 1000
    print(f"=== AUTONOMOUS SOLANA AI SWARM AGENT (POPCNT + DOD 4-BIT + 48 PLOTS) ===")
    print(f"Wallet: {WALLET_ADDRESS} | Balance: {sol_bal:.6f} SOL | Slot: {slot} | Latency: {dt_ms:.1f} ms\n")
    print(f"{'Token':<6} | {'Top Pool':<14} | {'Price ($)':<10} | {'Vol 24h ($)':<13} | {'1h Chg':<7} | {'Regime':<11} | {'Alpha':<7} | {'Agent Decision'}")
    print("-" * 102)
    for r in sorted(report, key=lambda x: x["alpha_score"], reverse=True):
        print(f"{r['symbol']:<6} | {r['pool']:<14} | {r['price_usd']:<10.5f} | {r['vol_24h']:<13,.0f} | {r['chg_1h']:>+5.2f}% | {r['regime_plot']:<11} | {r['alpha_score']:>+6.3f} | {r['action']}")

    with open("agent_signal_report.json", "w") as f:
        json.dump({"slot": slot, "wallet": WALLET_ADDRESS, "latency_ms": round(dt_ms, 2), "signals": report}, f, indent=2)

if __name__ == "__main__":
    run_agent()
