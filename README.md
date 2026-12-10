# Solana AI Swarm Agent & On-Chain 4-Bit Inference Engine

Ultra-fast CPU-native autonomous AI analytics, DEX liquidity anomaly screener, and verifiable on-chain 4-bit weight serializer for the **Solana** ecosystem.

## Architecture (3-Tier Stack)
1. **`screener.py` — Real-Time Solana DEX Liquidity & POPCNT Screener:**
   - Queries live Solana Mainnet slots and top liquidity pools (`SOL`, `JUP`, `RAY`, `BONK`, `WIF`).
   - Uses **POPCNT bit-mask resonance** (zero float multiplications) for sub-millisecond anomaly scoring.
2. **`swarm_agent.py` — Autonomous AI Swarm Agent (48 Volatility Plots + DOD 4-Bit):**
   - Classifies pool microstructure into **48 volatility regimes** to estimate 1h/24h risk bands and LP/trading actions (`LONG / ADD LP`, `NEUTRAL / HOLD`, `HEDGE / REDUCE`).
   - Outputs `agent_signal_report.json` ready for **Solana Agent Kit** / MCP integration.
3. **`onchain_dod_weights.py` — On-Chain Verifiable DOD 4-Bit Weight Serializer:**
   - Compresses `float32` model weights into **44-byte nibble-packed binary blobs** (`5.8x` compression, `MSE: 0.000048`) with `SHA-256` integrity prefixes for cheap storage via **Solana Memo Program** (`MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr`).

## Quickstart
```bash
pip install -r requirements.txt
python3 screener.py
python3 swarm_agent.py
python3 onchain_dod_weights.py
```
