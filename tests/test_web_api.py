"""The admin page's requests to the app (app/web/src/api.ts), run in node: none waits
for ever (RULE FIVE review, W1)."""

import subprocess
from pathlib import Path

API = Path(__file__).resolve().parents[1] / "app/web/src/api.ts"

CHECKS = """
import assert from "node:assert/strict";
const { api, ApiError, DEADLINE_MS } = await import(process.argv[1]);

// Every request carries a deadline.
let given;
globalThis.fetch = async (_url, options) => {
  given = options;
  return { ok: true, json: async () => ({ saved: true }) };
};
assert.deepEqual(await api("people").put("a", { name: "Alex" }), { saved: true });
assert.ok(given.signal instanceof AbortSignal);
assert.ok(DEADLINE_MS > 0);

// One that reaches it is said as that, not left waiting nor as a bare "timed out".
globalThis.fetch = async () => {
  throw new DOMException("The operation timed out.", "TimeoutError");
};
await assert.rejects(api("people").put("a", {}), (err) => {
  assert.ok(err instanceof ApiError);
  assert.match(err.message, /didn't answer within 60 seconds/);
  return true;
});

// Any other failure is passed on as it was.
globalThis.fetch = async () => {
  throw new TypeError("Failed to fetch");
};
await assert.rejects(api("people").get(""), TypeError);
"""


def test_a_request_never_answered_is_said_not_waited_on():
    result = subprocess.run(
        ["node", "--experimental-strip-types", "--no-warnings"]
        + ["--input-type=module", "-e", CHECKS, API.as_uri()],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
