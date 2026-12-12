"""Runtime tests for the public Cloudflare Worker handler using Node's Fetch API."""
from __future__ import annotations

import base64
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKER_PATH = ROOT / "cloudflare/stockland-agent-router/worker.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Worker runtime tests")
class CloudflareWorkerRuntimeTests(unittest.TestCase):
    def test_public_inference_health_validation_and_completion_cap(self):
        source = WORKER_PATH.read_bytes()
        encoded = base64.b64encode(source).decode("ascii")
        script = r"""
import assert from "node:assert/strict";
const encoded = "__WORKER_BASE64__";
const source = Buffer.from(encoded, "base64").toString("utf8");
const moduleUrl = "data:text/javascript;base64," + Buffer.from(source, "utf8").toString("base64");
const workerModule = await import(moduleUrl);
const worker = workerModule.default;
const calls = [];
const env = {
  DEFAULT_MODEL: "@cf/zai-org/glm-4.7-flash",
  ALLOWED_MODELS: "@cf/zai-org/glm-4.7-flash",
  AI: {
    async run(model, input) {
      calls.push({ model, input });
      return {
        id: "synthetic-runtime-test",
        choices: [{
          message: {
            role: "assistant",
            content: null,
            tool_calls: [{
              id: "call_test",
              type: "function",
              function: { name: "stockland_provider_route_probe", arguments: "{\"passed\":true}" }
            }]
          },
          finish_reason: "tool_calls"
        }]
      };
    }
  }
};
const health = await worker.fetch(new Request("https://worker.test/health"), env);
assert.equal(health.status, 200);
assert.equal((await health.json()).authentication, "none");

const payload = {
  model: "@cf/zai-org/glm-4.7-flash",
  messages: [{ role: "user", content: "synthetic probe" }],
  tools: [{ type: "function", function: { name: "stockland_provider_route_probe", parameters: { type: "object" } } }],
  max_tokens: 4096
};
const response = await worker.fetch(new Request("https://worker.test/v1/chat/completions", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify(payload)
}), env);
assert.equal(response.status, 200);
const completion = await response.json();
assert.equal(completion.object, "chat.completion");
assert.equal(completion.choices[0].message.tool_calls[0].function.name, "stockland_provider_route_probe");
assert.equal(calls.length, 1);
assert.equal(calls[0].model, "@cf/zai-org/glm-4.7-flash");
assert.equal(calls[0].input.max_completion_tokens, 512);
assert.equal(calls[0].input.stream, false);
assert.equal(calls[0].input.parallel_tool_calls, false);

const invalidModel = await worker.fetch(new Request("https://worker.test/v1/chat/completions", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ model: "@cf/not-allowed", messages: [{ role: "user", content: "x" }] })
}), env);
assert.equal(invalidModel.status, 400);
const invalidJson = await worker.fetch(new Request("https://worker.test/v1/chat/completions", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: "{"
}), env);
assert.equal(invalidJson.status, 400);
const wrongContentType = await worker.fetch(new Request("https://worker.test/v1/chat/completions", {
  method: "POST",
  headers: { "content-type": "text/plain" },
  body: "{}"
}), env);
assert.equal(wrongContentType.status, 415);
const wrongMethod = await worker.fetch(new Request("https://worker.test/v1/chat/completions", { method: "GET" }), env);
assert.equal(wrongMethod.status, 405);
const wrongPath = await worker.fetch(new Request("https://worker.test/not-a-route", { method: "POST" }), env);
assert.equal(wrongPath.status, 404);
const stream = await worker.fetch(new Request("https://worker.test/v1/chat/completions", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ model: "@cf/zai-org/glm-4.7-flash", messages: [{ role: "user", content: "x" }], stream: true })
}), env);
assert.equal(stream.status, 400);
console.log("PASS: public keyless Worker runtime, validation and completion limits");
""".replace("__WORKER_BASE64__", encoded)
        completed = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            check=False,
            capture_output=True,
            text=True,
            timeout=25,
        )
        self.assertEqual(0, completed.returncode, completed.stdout + completed.stderr)
        self.assertIn("PASS: public keyless Worker runtime", completed.stdout)


if __name__ == "__main__":
    unittest.main()
