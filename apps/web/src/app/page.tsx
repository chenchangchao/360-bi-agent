"use client";
import { useEffect, useRef, useState, type ReactNode } from "react";
import dynamic from "next/dynamic";
import { QueryClient, QueryClientProvider, useQuery } from "@tanstack/react-query";
import {
  ArrowDownToLine,
  CalendarDays,
  ChartNoAxesCombined,
  CheckCircle2,
  CircleDollarSign,
  Clock3,
  Database,
  Globe2,
  Inbox,
  LayoutDashboard,
  LogIn,
  Moon,
  PackageOpen,
  RefreshCw,
  ShieldCheck,
  ShoppingBag,
  Sun,
  TriangleAlert,
  X,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { usePrefs } from "@/lib/state";
import type { Overview, Run } from "../../../../packages/contracts";
import { totals } from "../../../../packages/shared";

const Trend = dynamic(() => import("@/components/charts").then((m) => m.Trend), { ssr: false });
const Ring = dynamic(() => import("@/components/charts").then((m) => m.Ring), { ssr: false });
const DetailChart = dynamic(() => import("@/components/charts").then((m) => m.DetailChart), {
  ssr: false,
});
const fmt = (n: number) => n.toLocaleString("en-US", { maximumFractionDigits: 2 });
const usd = (n: number) => `$${fmt(n)}`;
const tr = (en: boolean) => (cn: string, english: string) => (en ? english : cn);

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`/api/${path}`, { cache: "no-store", ...options });
  if (!res.ok) throw new Error(String(res.status));
  return res.json();
}

function Login({ close }: { close: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [runs, setRuns] = useState<Run[] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const t = tr(usePrefs((s) => s.en));
  useEffect(() => {
    ref.current?.showModal();
    request<Run[]>("runs")
      .then(setRuns)
      .catch(() => {});
  }, []);
  return (
    <dialog ref={ref} onClose={close} aria-labelledby="login-title">
      <div className="flex items-center justify-between">
        <h2 id="login-title">
          {runs ? t("导入记录", "Import history") : t("管理员登录", "Admin sign in")}
        </h2>
        <Button size="icon" variant="ghost" aria-label={t("关闭", "Close")} onClick={close}>
          <X />
        </Button>
      </div>
      {runs ? (
        <>
          <div className="scroll my-4">
            <table>
              <thead>
                <tr>
                  {["ID", t("来源", "Source"), t("状态", "Status"), t("开始时间", "Started")].map(
                    (x) => (
                      <th key={x}>{x}</th>
                    ),
                  )}
                </tr>
              </thead>
              <tbody>
                {runs.map((r) => (
                  <tr key={r.id}>
                    <td>{r.id}</td>
                    <td>{r.source}</td>
                    <td>{r.status}</td>
                    <td>{new Date(r.started).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Button
            variant="outline"
            onClick={async () => {
              try {
                await request("session", { method: "DELETE" });
                close();
              } catch {
                setError(t("退出失败", "Logout failed"));
              }
            }}
          >
            {t("退出登录", "Sign out")}
          </Button>
        </>
      ) : (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            setBusy(true);
            setError("");
            const password = new FormData(e.currentTarget).get("password");
            try {
              await request("session", {
                method: "POST",
                body: JSON.stringify({ password }),
                headers: { "Content-Type": "application/json" },
              });
              setRuns(await request<Run[]>("runs"));
            } catch (err) {
              setError(
                (err as Error).message === "401"
                  ? t("密码错误", "Incorrect password")
                  : t("暂时无法登录，请稍后重试", "Sign in unavailable. Try later."),
              );
            } finally {
              setBusy(false);
            }
          }}
        >
          <label className="block my-5">
            {t("管理员密码", "Admin password")}
            <input type="password" required autoComplete="current-password" name="password" />
          </label>
          <Button disabled={busy} className="w-full">
            {t("登录", "Sign in")}
          </Button>
        </form>
      )}
      {error && <p role="alert">{error}</p>}
    </dialog>
  );
}

function Tiles({ items }: { items: [string, string, ReactNode, string][] }) {
  return (
    <section className="tiles">
      {items.map(([label, value, icon, note], i) => (
        <article className="panel tile" key={label}>
          <div className={`badge b${i}`}>{icon}</div>
          <div>
            <p>{label}</p>
            <strong>{value}</strong>
            <small>{note}</small>
          </div>
        </article>
      ))}
    </section>
  );
}

function Orders({ data }: { data: Overview }) {
  const { en, dark } = usePrefs();
  const t = tr(en);
  const [money, setMoney] = useState(false);
  const [after, setAfter] = useState(false);
  const stats = totals(data.series);
  const missing = after ? data.missing.after : data.missing.before;
  const captured = stats.orders - missing;
  const percent = stats.orders ? (captured / stats.orders) * 100 : 0;
  return (
    <>
      <Tiles
        items={[
          [
            t("平台订单", "Platform orders"),
            fmt(stats.orders),
            <ShoppingBag key="s" />,
            t("独立导出基准", "Export baseline"),
          ],
          [
            t("初始采集", "Initial capture"),
            fmt(stats.orders - data.missing.before),
            <Inbox key="i" />,
            t("补数前本地订单", "Original local orders"),
          ],
          [
            t("补回订单", "Recovered orders"),
            fmt(stats.repaired),
            <ArrowDownToLine key="r" />,
            t("涉及", "Across ") + data.gaps.length + t(" 个异常页", " affected pages"),
          ],
          [
            t("订单总额", "Order value"),
            usd(stats.amount),
            <CircleDollarSign key="m" />,
            `USD · ${t("含补回 ", "Recovered ")}${usd(stats.recovered)}`,
          ],
        ]}
      />
      <div className="charts">
        <section className="panel trends">
          <div className="sectionTop">
            <h2>{t("每小时订单分布", "Hourly breakdown")}</h2>
            <div className="switch">
              {[t("订单量", "Orders"), t("金额", "Value")].map((item, i) => (
                <button
                  type="button"
                  key={item}
                  aria-pressed={money === !!i}
                  onClick={() => setMoney(!!i)}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>
          <div className="legend">
            <span>
              <i />
              {t("原始采集", "Original")}
            </span>
            <span>
              <i className="orange" />
              {t("补回订单", "Backfilled")}
            </span>
          </div>
          <div className="plot">
            <Trend {...{ money, en, dark }} series={data.series} />
          </div>
        </section>
        <section className="panel coverage">
          <div className="sectionTop">
            <h2>{t("采集完整率", "Completeness")}</h2>
            <div className="switch">
              {[t("补数前", "Before"), t("补数后", "After")].map((item, i) => (
                <button
                  key={item}
                  type="button"
                  aria-pressed={after === !!i}
                  onClick={() => setAfter(!!i)}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>
          <div className="coverageDial">
            <Ring en={en} original={captured} missing={missing} />
            <div>
              <strong>
                {fmt(percent)}
                <em>%</em>
              </strong>
              <p>{after ? t("补数后", "After repair") : t("补数前", "Before repair")}</p>
            </div>
          </div>
          <div className="legend ringList">
            <span>
              <i />
              {t("已采集", "Captured")}
              <b>{fmt(captured)}</b>
            </span>
            <span>
              <i className="orange" />
              {t("缺失", "Missing")}
              <b>{fmt(missing)}</b>
            </span>
          </div>
        </section>
      </div>
      <section className="panel list">
        <div className="sectionTop">
          <h2>{t("分页异常明细", "Page exceptions")}</h2>
          <span className="success">
            <CheckCircle2 />
            {data.missing.after ? t("仍有缺失", "Incomplete") : t("已完成补数", "Backfill complete")}
          </span>
        </div>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  t("页码", "Page"),
                  t("异常原因", "Reason"),
                  "HTTP",
                  t("原始采集", "Received"),
                  t("补回订单", "Recovered"),
                  t("修复后", "After repair"),
                ].map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.gaps.map((row) => (
                <tr key={row.page}>
                  <td>#{row.page}</td>
                  <td>
                    <span className="warning">
                      <TriangleAlert />
                      {row.status === "SKIPPED"
                        ? t("末页跳过", "Skipped last page")
                        : t("响应不完整", "Partial response")}
                    </span>
                  </td>
                  <td>{row.http ?? "—"}</td>
                  <td>{fmt(row.received)}</td>
                  <td>+{fmt(row.missing)}</td>
                  <td>{fmt(row.missing + row.received)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}

function Other({ data, inventory }: { data: Overview; inventory: boolean }) {
  const { en, dark } = usePrefs();
  const t = tr(en);
  const [idx, setIdx] = useState(0);
  const plan = data.plans[idx];
  const sums = data.costs;
  const headers = inventory
    ? [
        "SKU",
        t("可用库存", "Available"),
        t("覆盖周数", "Coverage (wk)"),
        t("在途", "Inbound"),
        t("安全库存", "Safety stock"),
        t("建议量", "Suggested"),
        t("风险周", "At risk"),
      ]
    : [
        t("单位成本", "Unit cost"),
        t("工单数", "Work orders"),
        t("成品总成本", "Total cost"),
        t("订单贡献", "Contribution"),
      ];
  return (
    <>
      <section className="panel trends">
        <div className="sectionTop">
          <h2>
            {inventory
              ? t("未来 8 周需求预测", "8-week demand forecast")
              : t("各成本档订单贡献", "Contribution by unit cost")}
          </h2>
          {inventory ? (
            <select aria-label="SKU" value={idx} onChange={(e) => setIdx(Number(e.target.value))}>
              {data.plans.map((p, i) => (
                <option key={p.sku} value={i}>
                  {p.sku}
                </option>
              ))}
            </select>
          ) : (
            <b>USD</b>
          )}
        </div>
        <p className="mt-3">
          {inventory
            ? `${plan.method} · ${t("预测需求量（件）", "Demand (units)")}`
            : t("总贡献 ", "Total contribution ") + usd(sums.reduce((a, r) => a + r.contribution, 0))}
        </p>
        <div className="plot">
          <DetailChart
            labels={inventory ? plan.forecast.map((_, i) => `W${i + 1}`) : sums.map((s) => usd(s.cost))}
            values={inventory ? plan.forecast : sums.map((s) => s.contribution)}
            en={en}
            dark={dark}
          />
        </div>
      </section>
      <section className="panel list">
        <h2>
          {inventory
            ? t("按 SKU 补货", "Replenishment by SKU")
            : t("工单成本汇总", "Work order summary")}
        </h2>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {headers.map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {inventory
                ? data.plans.map((p) => (
                    <tr key={p.sku}>
                      <td>{p.sku}</td>
                      <td>{p.available}</td>
                      <td>{p.coverage}</td>
                      <td>{p.inbound}</td>
                      <td>{p.safety}</td>
                      <td>{p.suggested}</td>
                      <td>{p.risk ?? "—"}</td>
                    </tr>
                  ))
                : sums.map((s) => (
                    <tr key={s.cost}>
                      <td>{usd(s.cost)}</td>
                      <td>{s.units}</td>
                      <td>{usd(s.units * s.cost)}</td>
                      <td>{usd(s.contribution)}</td>
                    </tr>
                  ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}

function Dashboard() {
  const { en, dark, toggle } = usePrefs();
  const [tab, setTab] = useState(0);
  const [login, setLogin] = useState(false);
  const t = tr(en);
  useEffect(() => {
    usePrefs.setState({
      en: localStorage.getItem("bi-en") === "true",
      dark: localStorage.getItem("bi-dark") === "true",
    });
  }, []);
  useEffect(() => {
    document.documentElement.lang = en ? "en" : "zh-CN";
    document.documentElement.dataset.theme = dark ? "dark" : "light";
  }, [dark, en]);
  const { data, error, isFetching, refetch } = useQuery({
    queryKey: ["overview"],
    queryFn: () => request<Overview>("overview"),
    retry: 1,
  });
  const tabs = [t("运营总览", "Overview"), t("库存补货", "Inventory"), t("工单成本", "Cost analysis")];
  return (
    <>
      <header>
        <div className="wrap headerRow">
          <div className="brand">
            <span className="logo" aria-hidden="true" />
            360 BI Agent
          </div>
          <nav>
            {[LayoutDashboard, PackageOpen, ChartNoAxesCombined].map((Icon, i) => (
              <button key={tabs[i]} type="button" aria-pressed={tab === i} onClick={() => setTab(i)}>
                <Icon />
                {tabs[i]}
              </button>
            ))}
          </nav>
          <div className="actions">
            <Button variant="ghost" size="sm" aria-label="Language" onClick={() => toggle("en")}>
              <Globe2 />
              {en ? "中文" : "EN"}
            </Button>
            <Button
              variant="ghost"
              size="icon"
              aria-label={t("切换主题", "Theme")}
              onClick={() => toggle("dark")}
            >
              {dark ? <Sun /> : <Moon />}
            </Button>
            <Button variant="outline" onClick={() => setLogin(true)}>
              <LogIn />
              {t("管理员", "Admin")}
            </Button>
          </div>
        </div>
      </header>
      <main className="wrap">
        <div className="heading">
          <div>
            <div className="flex items-center gap-3">
              <h1>{tabs[tab]}</h1>
              <span className="demo">DEMO</span>
            </div>
            <p>
              {
                [
                  t("Best Buy · 订单对账", "Best Buy · Order reconciliation"),
                  t("仓库 2 · 需求预测与库存风险", "Warehouse 2 · Demand and stock risk"),
                  t("仓库 1 · 升级工单与批次成本", "Warehouse 1 · Upgrade work orders"),
                ][tab]
              }
            </p>
          </div>
          <div className="actions">
            {tab === 0 && data?.series.length ? (
              <span className="date">
                <CalendarDays />
                {data.series[0].hour.slice(0, 10)} <span>PT</span>
              </span>
            ) : null}
            <Button
              variant="outline"
              size="icon"
              disabled={isFetching}
              aria-label={t("刷新数据", "Refresh")}
              onClick={() => refetch()}
            >
              <RefreshCw className={isFetching ? "animate-spin" : ""} />
            </Button>
          </div>
        </div>
        {error ? (
          <section role="alert" className="panel empty">
            <Database />
            {t("数据暂时不可用", "Data unavailable")}
            <Button onClick={() => refetch()}>{t("重新加载", "Retry")}</Button>
          </section>
        ) : !data ? (
          <section className="panel empty">{t("正在查询…", "Loading…")}</section>
        ) : !data.published || !data.series.length ? (
          <section className="panel empty">{t("暂无已发布的数据", "No published data")}</section>
        ) : tab === 0 ? (
          <Orders data={data} />
        ) : (
          <Other data={data} inventory={tab === 1} />
        )}
        {data?.published && (
          <footer>
            <Clock3 />
            {t("数据发布时间", "Published")}{" "}
            {new Date(data.published).toLocaleString(en ? "en-US" : "zh-CN")}
            <span>
              <ShieldCheck />
              {t("只读演示", "Read-only demo")}
            </span>
          </footer>
        )}
      </main>
      {login && <Login close={() => setLogin(false)} />}
    </>
  );
}
export default function Page() {
  const [client] = useState(() => new QueryClient());
  return (
    <QueryClientProvider client={client}>
      <Dashboard />
    </QueryClientProvider>
  );
}
