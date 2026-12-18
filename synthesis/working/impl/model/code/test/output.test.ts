import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

test("two lines per file, including an empty independent set", t => {
  const dir = mkdtempSync(join(tmpdir(), "wis-output-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const example = join(dir, "example.txt");
  const empty = join(dir, "empty.txt");
  writeFileSync(example, "5\n3\n7\n5\n2\n6\n");
  writeFileSync(empty, "0\n");
  const output = execFileSync(process.execPath, ["src/main.ts", example, empty],
    { encoding: "utf8" });
  assert.equal(output, "14\n1,3,5\n0\n\n");
});
