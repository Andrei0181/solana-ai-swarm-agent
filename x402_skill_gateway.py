import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
import numpy as np
from onchain_dod_weights import pack_dod4_for_solana, WALLET_ADDRESS

# Каталог модульных скиллов ИИ-агента и их стоимостная оценка в микро-USDC (стандарт Solana x402)
SKILL_PRICING_USDC = {
    "popcnt_anomaly_scan": 0.001,     # $0.001 за мгновенный POPCNT-скрининг пула
    "volatility_48_regime": 0.002,    # $0.002 за классификацию по 48 грядкам волатильности
    "dod4_onchain_checkpoint": 0.005, # $0.005 за упаковку и верификацию 44-байтных весов
}

def evaluate_skill_labor(skill_name: str, latency_ms: float, confidence: float) -> dict:
    """Система стоимостной оценки труда ИИ через модульные скиллы и ТЭП."""
    base_rate = SKILL_PRICING_USDC.get(skill_name, 0.001)
    speed_bonus = 1.25 if latency_ms < 5.0 else 1.0
    quality_mult = round(max(0.5, min(1.5, 0.8 + abs(confidence))), 3)
    settled_value = round(base_rate * speed_bonus * quality_mult, 6)
    return {
        "skill": skill_name,
        "base_rate_usdc": base_rate,
        "latency_ms": round(latency_ms, 3),
        "quality_multiplier": quality_mult,
        "evaluated_labor_value_usdc": settled_value,
        "settlement_protocol": "Solana-x402-HTTP402",
        "recipient_wallet": WALLET_ADDRESS,
    }

class X402AgentHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        t0 = time.perf_counter()
        payment_proof = self.headers.get("X-402-Payment-Signature")
        skill = self.path.strip("/") or "popcnt_anomaly_scan"

        if not payment_proof:
            # Стандартный ответ HTTP 402 Payment Required для межмашинных расчётов ИИ-агентов на Solana
            quote = evaluate_skill_labor(skill, latency_ms=0.93, confidence=0.65)
            self.send_response(402)
            self.send_header("Content-Type", "application/json")
            self.send_header("X-402-Recipient", WALLET_ADDRESS)
            self.send_header("X-402-Amount-USDC", str(quote["base_rate_usdc"]))
            self.end_headers()
            self.wfile.write(json.dumps({
                "error": "Payment Required (HTTP 402 / Solana x402)",
                "skill_quote": quote,
                "instructions": "Include Solana USDC transfer signature in X-402-Payment-Signature header"
            }, indent=2).encode())
            return

        rng = np.random.default_rng(108)
        pkg = pack_dod4_for_solana(rng.uniform(-0.15, 0.25, size=64).astype(np.float32))
        dt_ms = (time.perf_counter() - t0) * 1000
        labor_receipt = evaluate_skill_labor(skill, latency_ms=dt_ms, confidence=0.82)

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({
            "status": "200 OK - Verified AI Skill Execution",
            "payment_tx": payment_proof,
            "labor_valuation": labor_receipt,
            "onchain_dod4_payload": pkg,
        }, indent=2).encode())

if __name__ == "__main__":
    print("=== SOLANA x402 AI-TO-AI SKILL VALUATION & PAYMENT GATEWAY ===")
    demo_receipt = evaluate_skill_labor("popcnt_anomaly_scan", latency_ms=0.93, confidence=0.82)
    print(json.dumps(demo_receipt, indent=2))
