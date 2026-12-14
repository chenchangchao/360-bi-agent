import {
  pgSchema,
  integer,
  text,
  timestamp,
  numeric,
  boolean,
  jsonb,
  date,
  bigint,
  primaryKey,
} from "drizzle-orm/pg-core";

const app = pgSchema("app");
const ods = pgSchema("ods");
const dwd = pgSchema("dwd");
const ads = pgSchema("ads");
export const runs = app.table("run", {
  id: bigint({ mode: "number" }).primaryKey().generatedAlwaysAsIdentity(),
  source: text().notNull(),
  attempt: integer().notNull(),
  started: timestamp({ withTimezone: true }).notNull().defaultNow(),
  finished: timestamp({ withTimezone: true }),
  status: text().notNull(),
  summary: jsonb().notNull().default({}),
});
export const records = ods.table(
  "record",
  {
    dataset: text().notNull(),
    businessKey: text("business_key").notNull(),
    payload: jsonb().notNull(),
    origin: text().notNull(),
    runId: bigint("run_id", { mode: "number" })
      .notNull()
      .references(() => runs.id),
  },
  (t) => [primaryKey({ columns: [t.dataset, t.businessKey] })],
);
export const orders = dwd.table(
  "orders",
  {
    channelId: integer("channel_id").notNull(),
    externalId: text("external_id").notNull(),
    orderedAt: timestamp("ordered_at", { withTimezone: true }).notNull(),
    amount: numeric({ precision: 14, scale: 2 }).notNull(),
    repaired: boolean().notNull(),
  },
  (t) => [primaryKey({ columns: [t.channelId, t.externalId] })],
);
export const costs = dwd.table("cost", {
  workId: integer("work_id").primaryKey(),
  lots: integer().array().notNull(),
  cost: numeric().notNull(),
  contribution: numeric().notNull(),
});
const planFields = () => ({
  sku: text().notNull(),
  method: text().notNull(),
  forecast: jsonb().$type<number[]>().notNull(),
  available: integer().notNull(),
  inbound: integer().notNull(),
  safety: numeric().notNull(),
  coverage: integer().notNull(),
  suggested: integer().notNull(),
  risk: date(),
});
export const plans = dwd.table("plan", { ...planFields(), sku: text().primaryKey() });
export const replenishment = ads.view("replenishment", planFields()).existing();
export const overview = ads
  .view("overview", {
    hour: timestamp({ mode: "string" }).notNull(),
    orders: integer().notNull(),
    repaired: integer().notNull(),
    amount: numeric().notNull(),
    recovered: numeric().notNull(),
  })
  .existing();
export const costSummary = ads
  .view("costs", {
    cost: numeric().notNull(),
    units: integer().notNull(),
    contribution: numeric().notNull(),
  })
  .existing();
export const anomalies = ads
  .view("page_anomaly", {
    page: integer().notNull(),
    status: text().notNull(),
    http: integer(),
    received: integer().notNull(),
  })
  .existing();
