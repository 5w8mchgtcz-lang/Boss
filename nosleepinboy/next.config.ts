import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  serverExternalPackages: ["@libsql/client", "libsql"],
  poweredByHeader: false,
  // Les photos des posts du club sont compressées dans le navigateur (≈ 300 Ko), on garde de la marge.
  experimental: { serverActions: { bodySizeLimit: "3mb" } },
};

export default nextConfig;
