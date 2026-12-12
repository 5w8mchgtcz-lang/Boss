import type { MetadataRoute } from "next";
import { siteUrl } from "@/lib/settings";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: "*", allow: "/", disallow: ["/admin", "/api", "/compte", "/caution", "/facture", "/paiement-demo", "/club/"] },
    sitemap: `${siteUrl()}/sitemap.xml`,
  };
}
