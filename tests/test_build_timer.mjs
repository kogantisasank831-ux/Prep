import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const source = readFileSync(new URL("../build-timer.js", import.meta.url), "utf8");
const context = vm.createContext({ Date, Math });
vm.runInContext(source, context, { filename: "build-timer.js" });

test("the clock counts down and then shows time over", () => {
  assert.equal(context.formatBuildClock(3600), "60:00");
  assert.equal(context.formatBuildClock(59.2), "01:00");
  assert.equal(context.formatBuildClock(0), "00:00");
  assert.equal(context.formatBuildClock(-61), "+01:01");
});

test("the stage follows elapsed time and ends at the limit", () => {
  const ends = [10, 45, 60];
  assert.equal(context.currentBuildStage(ends, 0), 0);
  assert.equal(context.currentBuildStage(ends, 599), 0);
  assert.equal(context.currentBuildStage(ends, 600), 1);
  assert.equal(context.currentBuildStage(ends, 3600), -1);
});
