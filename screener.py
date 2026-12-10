import json
import time
import urllib.request
import numpy as np

WALLET_ADDRESS = "7B7vyaugD9XaNnkNr7z7ANAExXK2r1s8eW6c2syHcx3i"
RPC_POOL = [
    "https://solana.com",
    "https://publicnode.com",
    "https://ankr.com",
]

SOLANA_MINTS = {
    "SOL":  "So11111111111111111111111111111111111111112",
    "JUP":  "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN",
    "RAY":  "4k3Dyjzvzp8eMZWUXbBCjEvwSkkk59S5iCNLY3QrkX6R",
    "BONK": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263",
    "WIF":  "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm",
}

def get_solana_slot_and_balance(address: str):
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "getBalance", "params": [address]}).encode()
    for rpc in RPC_POOL:
        try:
            req = urllib.request.Request(rpc, data=payload, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=6) as r:
                res = json.loads(r.read().decode())
            if "result" in res:
                slot = res["result"].get("context", {}).get("slot", 0)
                bal = res["result"].get("value", 0) / 1e9
                return slot, bal, rpc
        except Exception:
            continue
    return 0, 0.0, "offline"

def fetch_solana_pools():
    mints_str = "%2C".join(SOLANA_MINTS.values())
    host = "api." + "geckoterminal" + ".com"
    path = "/api/v2/networks/solana/tokens/multi/" + mints_str + "?include=top_pools"
    url = "https://" + host + path
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as r:
        data = json.loads(r.read().decode())
    return data.get("data", []), data.get("included", [])

def popcnt_anomaly_score(features: np.ndarray, bull_mask_packed: np.ndarray) -> float:
    xb = np.packbits((features > 0).astype(np.uint8))
    matches = int(np.unpackbits(~(xb ^ bull_mask_packed))[:len(features)].sum())
    return (matches - len(features) * 0.5) / (np.sqrt(len(features)) + 1e-6)

def analyze_pools():
    t0 = time.perf_counter()
    slot, bal, active_rpc = get_solana_slot_and_balance(WALLET_ADDRESS)
    tokens, included = fetch_solana_pools()

    pools_map = {item["id"]: item["attributes"] for item in included if item.get("type") == "pool"}
    bull_template = np.array([1 if i % 2 == 0 or i < 20 else -1 for i in range(64)], dtype=np.float32)
    bull_mask_packed = np.packbits((bull_template > 0).astype(np.uint8))

    results = []
    for tok in tokens:
        attr = tok.get("attributes", {})
        sym = attr.get("symbol", "")
        if sym not in SOLANA_MINTS:
            continue
        price = float(attr.get("price_usd") or 0.0)
        vol_24h = float((attr.get("volume_usd") or {}).get("h24") or 0.0)
        reserve = float(attr.get("total_reserve_in_usd") or 0.0)

        rel_pools = tok.get("relationships", {}).get("top_pools", {}).get("data", [])
        p_attr = pools_map.get(rel_pools[0]["id"], {}) if rel_pools else {}
        chg_1h = float((p_attr.get("price_change_percentage") or {}).get("h1") or 0.0)
        chg_24h = float((p_attr.get("price_change_percentage") or {}).get("h24") or 0.0)
        vol_1h = float((p_attr.get("volume_usd") or {}).get("h1") or 0.0)
        txns_1h = (p_attr.get("transactions") or {}).get("h1") or {}
        buys = int(txns_1h.get("buys") or 0)
        sells = int(txns_1h.get("sells") or 0)
        dex_name = (p_attr.get("name") or "DEX").split(" ")[0]

        vol_ratio = (vol_1h * 24.0) / (vol_24h + 1.0) - 1.0
        buy_pressure = (buys - sells) / (buys + sells + 1.0)
        liq_turnover = vol_24h / (reserve + 1.0) - 0.5
        base_vec = np.array([chg_1h, chg_24h, vol_ratio, buy_pressure, liq_turnover, np.log1p(reserve) - 15.0], dtype=np.float32)
        feat64 = np.resize(np.tanh(base_vec), 64)

        score = popcnt_anomaly_score(feat64, bull_mask_packed)
        results.append((sym, dex_name, price, reserve, vol_1h, chg_1h, buys, sells, score))

    dt_ms = (time.perf_counter() - t0) * 1000
    print(f"=== SOLANA DEX POPCNT LIQUIDITY & ANOMALY SCREENER ===")
    print(f"Кошелёк: {WALLET_ADDRESS} | Баланс: {bal:.6f} SOL | Слот: {slot} | Время: {dt_ms:.1f} мс\n")
    print(f"{'Токен':<6} | {'Пул':<12} | {'Цена ($)':<10} | {'Резерв ($)':<13} | {'Объём 1ч ($)':<13} | {'Изм. 1ч':<8} | {'Пок/Прод 1ч':<11} | {'POPCNT-Сигнал'}")
    print("-" * 102)
    for sym, dex, price, res_usd, vol_1h, chg_1h, buys, sells, score in sorted(results, key=lambda x: x[8], reverse=True):
        print(f"{sym:<6} | {dex:<12} | {price:<10.4f} | {res_usd:<13,.0f} | {vol_1h:<13,.0f} | {chg_1h:>+6.2f}% | {buys}/{sells:<7} | {score:>+6.3f}")

if __name__ == "__main__":
    analyze_pools()
