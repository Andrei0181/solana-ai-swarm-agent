import json
from swarm_agent import run_agent, WALLET_ADDRESS

# Жёсткие лимиты риска для Steve Capital / OOBE Protocol Guardrails
RISK_GUARDRAILS = {
    "max_single_trade_usdc": 25.0,
    "max_daily_drawdown_pct": 3.5,
    "allowed_tokens": ["SOL", "JUP", "RAY", "USDC"],
    "require_popcnt_confirmation": True,
    "min_alpha_threshold": 0.35,
}

def generate_oobe_mcp_directive():
    """Формирует верифицированную торговую директиву для Steve Capital (OOBE SAP MCP)."""
    run_agent()
    with open("agent_signal_report.json", "r") as f:
        report = json.load(f)

    approved_actions = []
    for sig in report.get("signals", []):
        sym = sig["symbol"]
        alpha = sig["alpha_score"]
        vol_1h = sig["vol_1h_pct"]

        if sym not in RISK_GUARDRAILS["allowed_tokens"]:
            continue
        if vol_1h > RISK_GUARDRAILS["max_daily_drawdown_pct"]:
            decision = "BLOCKED_BY_VOLATILITY_GUARDRAIL"
            alloc_usdc = 0.0
        elif alpha >= RISK_GUARDRAILS["min_alpha_threshold"]:
            decision = "EXECUTE_SWAP_OR_LP"
            alloc_usdc = round(RISK_GUARDRAILS["max_single_trade_usdc"] * min(alpha, 1.0), 2)
        else:
            decision = "HOLD_CAPITAL_SAFE"
            alloc_usdc = 0.0

        approved_actions.append({
            "asset": sym,
            "regime": sig["regime_plot"],
            "alpha_score": alpha,
            "volatility_1h_pct": vol_1h,
            "mcp_action": decision,
            "allocated_usdc": alloc_usdc,
        })

    mcp_payload = {
        "protocol": "OOBE-SAP-MCP-v1",
        "agent_framework": "Steve Capital Autonomous Swarm",
        "treasury_wallet": WALLET_ADDRESS,
        "slot": report.get("slot", 0),
        "guardrails": RISK_GUARDRAILS,
        "directives": approved_actions,
    }
    with open("oobe_mcp_payload.json", "w") as f:
        json.dump(mcp_payload, f, indent=2)
    print("=== OOBE / STEVE CAPITAL MCP DIRECTIVE GENERATED ===")
    print(json.dumps(mcp_payload, indent=2))

if __name__ == "__main__":
    generate_oobe_mcp_directive()
