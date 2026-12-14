import Fastify from "fastify";
import cookie from "@fastify/cookie";
import rateLimit from "@fastify/rate-limit";
import { randomBytes, timingSafeEqual, createHash } from "node:crypto";
import { drizzle } from "drizzle-orm/postgres-js";
import { desc, eq, sql } from "drizzle-orm";
import postgres from "postgres";
import {
  overview,
  runs,
  costSummary,
  replenishment,
  anomalies,
} from "../../../packages/database/schema";
import type { Overview } from "../../../packages/contracts";

const password = process.env.BI_APP_PASSWORD;
const admin = process.env.BI_ADMIN_PASSWORD;
if (!password || !admin || admin.length < 12) throw Error("Start via make api with local credentials");
const client = postgres({
  host: "127.0.0.1",
  port: 54636,
  database: "bi360",
  username: "bi_app",
  password,
  ssl: false,
  max: 4,
  connect_timeout: 4,
});
const db = drizzle(client);
const server = Fastify({ bodyLimit: 4096 });
await server.register(cookie);
await server.register(rateLimit, { global: false });
server.addHook("onSend", async (_, reply) => {
  reply.header("Cache-Control", "no-store");
});
server.setErrorHandler((err: Error & { statusCode?: number }, _, reply) => {
  const status = err.statusCode && err.statusCode < 500 ? err.statusCode : 503;
  reply.code(status).send({ ok: false });
});
server.get("/health", async () => ({ ok: true, service: "api" }));
server.get("/ready", async () => {
  await db.select().from(overview).limit(1);
  return { ok: true, database: "connected" };
});
server.get(
  "/api/overview",
  async (): Promise<Overview> =>
    db.transaction(
      async (tx) => {
        const series = await tx.select().from(overview).orderBy(overview.hour);
        const pages = await tx.select().from(anomalies).orderBy(anomalies.page);
        const [last] = await tx
          .select({
            finished: runs.finished,
            before: sql<number>`(${runs.summary}->'audit'->'before'->>'missing')::int`,
            after: sql<number>`(${runs.summary}->'audit'->'after'->>'missing')::int`,
            gaps: sql<Record<string, number>>`${runs.summary}->'audit'->'gaps'`,
          })
          .from(runs)
          .where(eq(runs.status, "success"))
          .orderBy(desc(runs.id))
          .limit(1);
        const costs = await tx.select().from(costSummary).orderBy(costSummary.cost);
        const plans = await tx.select().from(replenishment).orderBy(replenishment.sku);
        return {
          missing: { before: last?.before ?? 0, after: last?.after ?? 0 },
          series: series.map((r) => ({
            ...r,
            amount: Number(r.amount),
            recovered: Number(r.recovered),
          })),
          gaps: pages.map((r) => ({ ...r, missing: last?.gaps?.[String(r.page)] ?? 0 })),
          costs: costs.map((r) => ({
            ...r,
            cost: Number(r.cost),
            contribution: Number(r.contribution),
          })),
          plans: plans.map((r) => ({ ...r, safety: Number(r.safety) })),
          published: last?.finished?.toISOString() ?? null,
        };
      },
      { isolationLevel: "repeatable read", accessMode: "read only" },
    ),
);

const sessions = new Map<string, number>();
const digest = (s: string) => createHash("sha256").update(s).digest();
const ttl = 3600;
server.post<{ Body: { password?: string } }>(
  "/api/session",
  { config: { rateLimit: { max: 8, timeWindow: "1 minute" } } },
  async (req, res) => {
    const candidate = req.body?.password;
    if (typeof candidate !== "string" || !timingSafeEqual(digest(candidate), digest(admin)))
      return res.code(401).send({ ok: false });
    for (const [key, end] of sessions) if (end <= Date.now()) sessions.delete(key);
    const token = randomBytes(32).toString("hex");
    sessions.set(token, Date.now() + ttl * 1000);
    res.setCookie("bi360", token, { path: "/api", httpOnly: true, sameSite: "strict", maxAge: ttl });
    return { ok: true };
  },
);
server.delete("/api/session", async (req, res) => {
  sessions.delete(req.cookies.bi360 ?? "");
  res.clearCookie("bi360", { path: "/api" });
  return { ok: true };
});
server.get("/api/runs", async (req, res) => {
  if ((sessions.get(req.cookies.bi360 ?? "") ?? 0) <= Date.now())
    return res.code(401).send({ ok: false });
  return db
    .select({
      id: runs.id,
      source: runs.source,
      attempt: runs.attempt,
      status: runs.status,
      started: runs.started,
      finished: runs.finished,
    })
    .from(runs)
    .orderBy(desc(runs.id))
    .limit(10);
});
await server.listen({ host: "127.0.0.1", port: 3611 });
