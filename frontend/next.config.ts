import type { NextConfig } from "next";

const apiUrl = (process.env.API_URL || "http://127.0.0.1:8000").replace(
  /\/+$/,
  "",
);

const nextConfig: NextConfig = {
  reactCompiler: true,

  async rewrites() {
    return [
      { source: "/api/products", destination: `${apiUrl}/products` },
      {
        source: "/api/conversations/:path*",
        destination: `${apiUrl}/conversations/:path*`,
      },
      {
        source: "/api/manager/auth/:path*",
        destination: `${apiUrl}/manager/auth/:path*`,
      },
      {
        source: "/api/manager/tickets/:path*",
        destination: `${apiUrl}/manager/tickets/:path*`,
      },
      {
        source: "/api/manager/users/:path*",
        destination: `${apiUrl}/manager/users/:path*`,
      },
    ];
  },
};

export default nextConfig;
