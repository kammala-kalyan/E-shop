import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "E-Shop",
    short_name: "E-Shop",
    start_url: "/",
    display: "standalone",
    background_color: "#ffffff",
    theme_color: "#0b5d46",
    icons: [{ src: "/icon.svg", sizes: "any", type: "image/svg+xml" }],
  };
}
