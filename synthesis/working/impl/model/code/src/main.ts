import { readFileSync } from "node:fs";
import { performance } from "node:perf_hooks";
import { parsePath, solve } from "./wis.ts";

function benchmark(weights: number[]): number[] {
  const times: number[] = [];
  const batch = 10000;
  for (let i = 0; i < 1000; i++) solve(weights);
  for (let j = 0; j < 11; j++) {
    const start = performance.now();
    for (let i = 0; i < batch; i++) solve(weights);
    times.push((performance.now() - start) * 1000 / batch);
  }
  return times;
}

const args = process.argv.slice(2);
const measure = args[0] === "--benchmark";
if (measure) args.shift();
const cache = "../../../../../../sources/_cache/";
const files = args.length ? args : [
  new URL(cache + "SRC-012/problem16.6test.txt", import.meta.url),
  new URL(cache + "SRC-013/problem16.6.txt", import.meta.url)
];

for (const file of files) {
  const weights = parsePath(readFileSync(file, "utf8"));
  const { weight, vertices } = solve(weights);
  const n = weights.length;
  const count = vertices.length;
  if (measure) {
    const times = benchmark(weights);
    const sorted = [...times].sort((a, b) => a - b);
    console.log(JSON.stringify({
      n, count, weight, timesUs: times, medianUs: sorted[5]
    }));
  } else {
    console.log(JSON.stringify({ n, count, weight, vertices }));
  }
}
