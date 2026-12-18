import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { parsePath, solve } from "../src/wis.ts";

function run(script: string, ...args: string[]) {
  return execFileSync(process.execPath, ["src/" + script + ".ts", ...args],
    { encoding: "utf8" });
}

test("one file per invocation, two output lines", t => {
  const dir = mkdtempSync(join(tmpdir(), "wis-output-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const example = join(dir, "example.txt");
  const empty = join(dir, "empty.txt");
  writeFileSync(example, "5\n3\n7\n5\n2\n6\n");
  writeFileSync(empty, "0\n");
  assert.equal(run("main", example), "14\n1,3,5\n");
  assert.equal(run("main", empty), "0\n\n");
  for (const args of [[], [example, empty]]) {
    const result = spawnSync(process.execPath, ["src/main.ts", ...args]);
    assert.equal(result.status, 1);
    assert.equal(result.stdout.length, 0);
  }
});

test("generated paths can be solved and measured", t => {
  const dir = mkdtempSync(join(tmpdir(), "wis-random-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const file = join(dir, "path.txt");
  for (const n of [0, 1, 1000]) {
    run("generate", String(n), file);
    const weights = parsePath(readFileSync(file, "utf8"));
    assert.equal(weights.length, n);
    assert.ok(weights.every(w => w >= 1 && w <= 1000));
    const result = solve(weights);
    assert.equal(run("main", file),
      result.weight + "\n" + result.vertices.join(",") + "\n");
  }
  const stats = JSON.parse(run("benchmark", file));
  assert.equal(stats.n, 1000);
  assert.equal(stats.timesUs.length, 11);
  assert.equal(stats.medianUs, stats.timesUs.sort((a: number, b: number) => a - b)[5]);
  for (const n of ["-1", "2.5", "abc"]) {
    assert.equal(spawnSync(process.execPath, ["src/generate.ts", n, file]).status, 1);
  }
});
