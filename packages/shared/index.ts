import type { Hour } from "../contracts";
export function totals(rows: Hour[]) {
  const sum = (field: keyof Omit<Hour, "hour">) =>
    rows.reduce((a, r) => a + Math.round(r[field] * 100), 0) / 100;
  const orders = sum("orders"),
    repaired = sum("repaired");
  return {
    orders,
    repaired,
    original: orders - repaired,
    amount: sum("amount"),
    recovered: sum("recovered"),
    completeness: orders ? (100 * (orders - repaired)) / orders : 0,
  };
}
