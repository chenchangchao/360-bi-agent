import type { NextConfig } from "next";
import path from "node:path";
const config: NextConfig = {
  devIndicators: false,
  outputFileTracingRoot: path.resolve(process.cwd(), "../.."),
  async rewrites() {
    return [{ source: "/api/:path*", destination: "http://127.0.0.1:3611/api/:path*" }];
  },
};
export default config;
