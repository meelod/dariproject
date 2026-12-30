import { dirname } from "node:path";
import { fileURLToPath } from "node:url";

/** @type {import('next').NextConfig} */
export default {
  output: "export",
  trailingSlash: true,
  // Set when hosting under a sub-path, e.g. /dariproject on GitHub Pages.
  basePath: process.env.SITE_BASE_PATH ?? "",
  turbopack: { root: dirname(fileURLToPath(import.meta.url)) },
};
