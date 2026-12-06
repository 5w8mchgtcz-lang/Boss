import type { MetadataRoute } from "next";
import { siteUrl } from "@/lib/settings";

export default function sitemap(): MetadataRoute.Sitemap {
  const base = siteUrl();
  return ["", "/club", "/location", "/reserver", "/insta", "/cgl", "/cgv-club", "/mentions-legales", "/confidentialite"].map((path) => ({
    url: base + path,
    changeFrequency: "weekly",
    priority: path === "" ? 1 : path === "/club" || path === "/reserver" ? 0.9 : 0.5,
  }));
}
