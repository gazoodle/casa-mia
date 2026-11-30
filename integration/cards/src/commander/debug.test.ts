// The Camera Commander card's debug box (debug.ts): where it says the card is.
import assert from "node:assert/strict";
import test from "node:test";
import { whereOf } from "./debug.ts";

test("the debug box names each place the card can be", () => {
  assert.equal(whereOf(false, false), "page");
  assert.equal(whereOf(true, false), "commander full screen");
  assert.equal(whereOf(false, true), "page, main camera full screen");
  assert.equal(whereOf(true, true), "commander full screen, main camera full screen");
});
