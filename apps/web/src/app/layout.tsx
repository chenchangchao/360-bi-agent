import "./globals.css";
export const metadata = { title: "360 BI Agent", description: "Operations intelligence • 运营总览" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
