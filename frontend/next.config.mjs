const origin = process.env.API_ORIGIN || "http://127.0.0.1:8000";
export default {
  devIndicators: false,
  async rewrites() {
    return [{ source: "/api/:path*", destination: origin + "/api/:path*" }];
  },
};
