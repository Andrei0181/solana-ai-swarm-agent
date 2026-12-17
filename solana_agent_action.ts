// Drop-in Action for Solana Agent Kit (sendaifun/solana-agent-kit)
export const swarmSpeedKellyAction = {
  name: "SWARMSPEED_POLYMARKET_KELLY_SHIELD",
  similes: [
    "check polymarket whale manipulation",
    "calculate safe kelly bet size",
    "detect wash trading on prediction market",
    "scan polymarket kalshi arbitrage spread"
  ],
  description: "Protects autonomous Solana trading agents from Polymarket whale manipulation & computes volatility-adjusted Kelly bet sizing (<1ms, 0.0025 USDC via x402).",
  examples: [[
    {
      input: { values: [0.45, 0.47, 0.48, 0.50, 0.53, 0.56], agent_fair_prob: 0.64 },
      output: { status: "success", regime: "STORM_EXPANSION", organic_trust_score: 72, confidence: "high" },
      explanation: "Evaluate manipulation risk and safe Kelly fraction before placing a prediction market trade."
    }
  ]],
  handler: async (input: { values: number[]; agent_fair_prob: number; xPaymentTx?: string }) => {
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (input.xPaymentTx) headers["X-PAYMENT"] = input.xPaymentTx;
    else headers["X-Demo-Key"] = process.env.SWARM_DEMO_KEY || "swarm-trial-2026";

    const res = await fetch("https://bnb-data-engine.onrender.com/v1/polymarket/kelly", {
      method: "POST",
      headers,
      body: JSON.stringify({ values: input.values, agent_fair_prob: input.agent_fair_prob })
    });
    return res.json();
  }
};
