# Solana AI Swarm Agent & x402 Skill Economy

CPU-native AI inference, DEX anomaly screener, and inter-agent settlement stack for Solana.

## Modules
1. `screener.py` — POPCNT bit-mask DEX pool screener (`0.93 ms` latency).
2. `swarm_agent.py` — 48-plot volatility regime router with DOD 4-Bit weights.
3. `onchain_dod_weights.py` — 44-byte SHA-256 weight serializer for Solana Memo / PDA storage.
4. `x402_skill_gateway.py` — HTTP 402 (`x402`) AI-to-AI micro-payment and skill-based labor valuation engine optimized for Alpenglow 200ms finality.

## Run
```bash
pip install -r requirements.txt
python3 screener.py && python3 swarm_agent.py && python3 onchain_dod_weights.py && python3 x402_skill_gateway.py
```
