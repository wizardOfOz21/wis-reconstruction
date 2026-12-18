import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { parsePath, solve } from "../src/wis.ts";

import { brute } from "../src/brute.ts";

function check(weights: number[], optimum: number) {
  const { weight, vertices } = solve(weights);
  assert.equal(weight, optimum);
  let sum = 0;
  let previous = -1;
  for (const vertex of vertices) {
    assert.ok(vertex >= previous + 2 && vertex <= weights.length);
    sum += weights[vertex - 1];
    previous = vertex;
  }
  assert.equal(sum, optimum);
  return vertices;
}

test("empty path, zero weights, ties and vertex numbering", () => {
  assert.deepEqual(check(parsePath("0"), 0), []);
  assert.deepEqual(check([0, 0], 0), []);
  assert.deepEqual(check([5, 5], 5), [1]);
  assert.deepEqual(check([3, 7, 5], 8), [1, 3]);
});

test("invalid input format", () => {
  for (const input of ["", "1", "2 1", "1 -2", "1 3.2", "0 1"]) {
    assert.throws(() => parsePath(input));
  }
});

test("all paths of length up to seven with weights 0, 1, 2", () => {
  for (let n = 0; n <= 7; n++) {
    for (let code = 0; code < 3 ** n; code++) {
      const w = Array.from({ length: n }, (_, j) => Math.floor(code / 3 ** j) % 3);
      const { weight, vertices } = brute(w);
      assert.deepEqual(check(w, weight), vertices);
    }
  }
});

test("coursework datasets", () => {
  function load(file: string) {
    const path = new URL("../../../../../../sources/_cache/" + file, import.meta.url);
    return parsePath(readFileSync(path, "utf8"));
  }
  assert.deepEqual(check(load("SRC-012/problem16.6test.txt"), 2617), [2, 4, 7, 10]);
  assert.equal(check(load("SRC-013/problem16.6.txt"), 2955353732).length, 459);
});

test("brute-force enumeration and size limit", () => {
  assert.deepEqual(brute([3, 7, 5, 2, 6]), { weight: 14, vertices: [1, 3, 5] });
  assert.deepEqual(brute([4, 4]), { weight: 4, vertices: [1] });
  assert.throws(() => brute(Array(31).fill(1)), RangeError);
});
