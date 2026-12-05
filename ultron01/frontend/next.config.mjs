const backend = process.env.BACKEND_URL ?? "http://localhost:8000";
/** @type {import('next').NextConfig} */
export default {
  output: "standalone",
  compress: false, // keeps server-sent events unbuffered
  // Browser talks only to Next; the backend URL and any secrets stay server-side.
  async rewrites() { return [{ source: "/api/:path*", destination: `${backend}/api/:path*` }]; },
};
