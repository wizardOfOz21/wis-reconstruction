import { readFileSync } from "node:fs";
import { performance } from "node:perf_hooks";
import { parsePath, solve } from "./wis.ts";
import { brute } from "./brute.ts";

const useBrute = process.argv[3] === "--brute";
if (process.argv.length !== (useBrute ? 4 : 3)) {
  console.error("Usage: npm run benchmark -- <file> [--brute]");
  process.exit(1);
}

const file = process.argv[2];
const run = useBrute ? brute : solve;
const weights = parsePath(readFileSync(file, "utf8"));
const n = weights.length;
const batch = useBrute ? Math.ceil(1_000_000 / 2 ** n)
                       : Math.ceil(1_000_000 / Math.max(1, n));
const timesUs: number[] = [];

for (let i = 0; i < Math.max(batch, 10); i++) run(weights);
for (let j = 0; j < 11; j++) {
  const start = performance.now();
  for (let i = 0; i < batch; i++) run(weights);
  timesUs.push((performance.now() - start) * 1000 / batch);
}

const medianUs = [...timesUs].sort((a, b) => a - b)[5];
const { weight, vertices } = run(weights);
console.log(JSON.stringify({
  file, method: run.name, n, count: vertices.length, weight, batch, timesUs, medianUs
}));
