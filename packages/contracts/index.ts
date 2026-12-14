export interface Hour {
  hour: string;
  orders: number;
  amount: number;
  repaired: number;
  recovered: number;
}
export interface Overview {
  series: Hour[];
  missing: { before: number; after: number };
  gaps: { page: number; status: string; http: number | null; received: number; missing: number }[];
  costs: { cost: number; units: number; contribution: number }[];
  plans: {
    sku: string;
    method: string;
    forecast: number[];
    available: number;
    inbound: number;
    safety: number;
    coverage: number;
    suggested: number;
    risk: string | null;
  }[];
  published: string | null;
}
export interface Run {
  id: number;
  source: string;
  attempt: number;
  status: string;
  started: string;
  finished: string | null;
}
