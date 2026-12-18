import { readFileSync } from "node:fs";
import { parsePath, solve } from "./wis.ts";
import { brute } from "./brute.ts";

const useBrute = process.argv[3] === "--brute";
if (process.argv.length !== (useBrute ? 4 : 3)) {
  console.error("Usage: npm start -- <file> [--brute]");
  process.exit(1);
}

const run = useBrute ? brute : solve;
const weights = parsePath(readFileSync(process.argv[2], "utf8"));
const { weight, vertices } = run(weights);
console.log(weight);
console.log(vertices.join(","));
