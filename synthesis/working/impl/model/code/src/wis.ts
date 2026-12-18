export function parsePath(text: string): number[] {
  const tokens = text.trim().split(/\s+/);
  if (tokens.some(t => !/^[0-9]+$/.test(t))) {
    throw new Error("Expected nonnegative integers");
  }
  const [n, ...weights] = tokens.map(Number);
  if (weights.length !== n) {
    throw new Error("Wrong number of weights");
  }
  return weights;
}

export function solve(weights: readonly number[]) {
  const n = weights.length;
  const a = new Array<number>(n + 1);
  a[0] = 0;
  if (n > 0) a[1] = weights[0];
  for (let i = 2; i <= n; i++) {
    a[i] = Math.max(a[i - 1], a[i - 2] + weights[i - 1]);
  }

  const vertices: number[] = [];
  let i = n;
  while (i > 0) {
    if (a[i] === a[i - 1]) {
      i--;
    } else {
      vertices.push(i);
      i -= 2;
    }
  }
  vertices.reverse();
  return { weight: a[n], vertices };
}
