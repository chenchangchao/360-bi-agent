import { expect, test } from "bun:test";
import { totals } from "../packages/shared";
test("weighted completeness and decimal currency", () => {
  const result = totals([
    { hour: "a", orders: 3, repaired: 1, amount: 0.1, recovered: 0.1 },
    { hour: "b", orders: 7, repaired: 0, amount: 0.2, recovered: 0 },
  ]);
  expect(result).toEqual({
    orders: 10,
    original: 9,
    repaired: 1,
    amount: 0.3,
    recovered: 0.1,
    completeness: 90,
  });
  expect(totals([]).completeness).toBe(0);
});
