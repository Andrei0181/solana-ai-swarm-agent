#!/usr/bin/env node
const readline = require("readline");
const rl = readline.createInterface({ input: process.stdin, terminal: false });
const BASE = "https://bnb-data-engine.onrender.com/mcp";

rl.on("line", async (line) => {
  if (!line.trim()) return;
  try {
    const req = JSON.parse(line);
    const res = await fetch(`${BASE}/mcp`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Demo-Key": process.env.SWARM_DEMO_KEY || "swarm-trial-2026" },
      body: JSON.stringify(req)
    });
    if (req.id !== undefined) {
      const data = await res.json();
      process.stdout.write(JSON.stringify(data) + "\n");
    }
  } catch (e) {}
});
