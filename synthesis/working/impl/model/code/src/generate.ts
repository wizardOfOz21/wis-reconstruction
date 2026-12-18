import { writeFileSync } from "node:fs";

const n = Number(process.argv[2]);
const file = process.argv[3];
if (process.argv.length !== 4 || !Number.isInteger(n) || n < 0) {
  console.error("Usage: npm run generate -- <length> <file>");
  process.exit(1);
}

const weights = Array.from({ length: n },
  () => 1 + Math.floor(Math.random() * 1000));
writeFileSync(file, [n, ...weights].join("\n") + "\n");
