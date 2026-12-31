const server = process.env.FINANCIAL_API || "http://127.0.0.1:8000";
export default {
  poweredByHeader: false,
  devIndicators: false,
  async rewrites() {
    return [{ source: "/api/:path*", destination: server + "/api/:path*" }];
  },
};
