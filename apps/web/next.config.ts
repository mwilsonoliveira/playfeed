import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  transpilePackages: ["@playfeed/contracts"],
  poweredByHeader: false,
};
export default nextConfig;
