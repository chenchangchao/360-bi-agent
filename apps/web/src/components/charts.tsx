"use client";
import { useEffect, useRef } from "react";
import { init, use, type EChartsCoreOption } from "echarts/core";
import { BarChart, LineChart, PieChart } from "echarts/charts";
import { GridComponent, TooltipComponent } from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import type { Hour } from "../../../../packages/contracts";
use([CanvasRenderer, BarChart, LineChart, PieChart, GridComponent, TooltipComponent]);

function Chart({ option, label }: { option: EChartsCoreOption; label: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const chart = init(el);
    chart.setOption({ ...option, animation: false });
    const observer = new ResizeObserver(() => chart.resize());
    observer.observe(el);
    return () => {
      observer.disconnect();
      chart.dispose();
    };
  }, [option]);
  return <div ref={ref} aria-label={label} role="img" className="h-full w-full" />;
}
const blue = "#3567f7",
  orange = "#ffad45";
export function Trend({
  series,
  money,
  en,
  dark,
}: {
  series: Hour[];
  money: boolean;
  en: boolean;
  dark: boolean;
}) {
  const color = dark ? "#aab8d0" : "#728099";
  const labels = series.map((s) => s.hour.slice(11, 16));
  const bars = (missing: boolean) =>
    series.map((r) => {
      const n = money ? r.amount : r.orders,
        gap = money ? r.recovered : r.repaired;
      return {
        value: missing ? gap : n - gap,
        itemStyle: { borderRadius: missing || !gap ? [5, 5, 0, 0] : 0 },
      };
    });
  const name = money ? (en ? "Order value" : "订单金额") : en ? "Orders" : "订单量";
  return (
    <Chart
      label={name}
      option={{
        tooltip: {
          trigger: "axis",
          confine: true,
          renderMode: "richText",
          axisPointer: { type: "shadow" },
          valueFormatter: (x: number) => (money ? "$" : "") + x.toLocaleString("en-US"),
        },
        grid: { top: 15, bottom: 10, left: 3, right: 10, containLabel: true },
        xAxis: {
          type: "category",
          data: labels,
          axisLine: { show: false },
          axisTick: { show: false },
          axisLabel: { color, margin: 14, fontSize: 11, hideOverlap: true },
        },
        yAxis: {
          type: "value",
          splitNumber: 4,
          axisLabel: {
            color,
            margin: 12,
            fontSize: 11,
            formatter: (x: number) => (money ? `$${x / 1000}k` : x),
          },
          splitLine: { lineStyle: { type: "dashed", color: dark ? "#324057" : "#e5ebf5" } },
        },
        series: [
          {
            name: en ? "Original" : "原始采集",
            type: "bar",
            stack: "all",
            barMaxWidth: 32,
            data: bars(false),
            color: blue,
          },
          {
            name: en ? "Backfilled" : "补回订单",
            type: "bar",
            stack: "all",
            barMaxWidth: 32,
            data: bars(true),
            color: orange,
          },
        ],
      }}
    />
  );
}
export function Ring({ original, missing, en }: { original: number; missing: number; en: boolean }) {
  return (
    <Chart
      label={en ? "Coverage" : "采集完整率"}
      option={{
        series: [
          {
            type: "pie",
            silent: true,
            radius: ["78%", "96%"],
            label: { show: false },
            startAngle: 90,
            data: [
              { value: original, itemStyle: { color: blue } },
              { value: missing, itemStyle: { color: orange } },
            ],
          },
        ],
      }}
    />
  );
}
export function DetailChart({
  labels,
  values,
  dark,
  en,
}: {
  labels: string[];
  values: number[];
  dark: boolean;
  en: boolean;
}) {
  const color = dark ? "#aab8d0" : "#728099";
  return (
    <Chart
      label={en ? "Series" : "数据序列"}
      option={{
        grid: { top: 20, bottom: 12, left: 4, right: 20, containLabel: true },
        tooltip: { trigger: "axis", renderMode: "richText" },
        xAxis: {
          type: "category",
          data: labels,
          axisLabel: { color },
          axisLine: { show: false },
          axisTick: { show: false },
        },
        yAxis: {
          type: "value",
          axisLabel: { color },
          splitLine: { lineStyle: { color: dark ? "#324057" : "#e5ebf5", type: "dashed" } },
        },
        series: [
          {
            type: "line",
            data: values,
            symbolSize: 9,
            color: blue,
            lineStyle: { width: 3 },
            areaStyle: { opacity: 0.1 },
          },
        ],
      }}
    />
  );
}
