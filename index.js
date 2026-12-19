#!/usr/bin/env node
const URL = "https://" + "bnb-data-engine." + "onrender" + ".com/mcp";
process.stdin.setEncoding("utf8");
let buf = "";
process.stdin.on("data", chunk => {
  buf += chunk;
  const lines = buf.split("\n");
  buf = lines.pop();
  for (const line of lines) {
    if (!line.trim()) continue;
    fetch(URL, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Demo-Key": process.env.SWARMSPEED_KEY || "" },
      body: line
    })
      .then(r => r.text())
      .then(t => { if (t.trim()) process.stdout.write(t.trim() + "\n"); })
      .catch(e => {
        try {
          const req = JSON.parse(line);
          if (req.id !== undefined) {
            process.stdout.write(JSON.stringify({ jsonrpc: "2.0", id: req.id, error: { code: -32000, message: e.message } }) + "\n");
          }
        } catch (_) {}
      });
  }
});
