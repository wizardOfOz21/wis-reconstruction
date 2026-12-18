export function brute(weights: readonly number[]) {
  const n = weights.length;
  if (n > 30) throw new RangeError("Brute force: n <= 30");
  const limit = 2 ** n;
  let weight = 0;
  let best = 0;
  for (let mask = 0; mask < limit; mask++) {
    if (mask & (mask >> 1)) continue;
    let sum = 0;
    for (let i = 0; i < n; i++) {
      if (mask & (1 << i)) sum += weights[i];
    }
    if (sum > weight) {
      weight = sum;
      best = mask;
    }
  }
  const vertices: number[] = [];
  for (let i = 0; i < n; i++) {
    if (best & (1 << i)) vertices.push(i + 1);
  }
  return { weight, vertices };
}
