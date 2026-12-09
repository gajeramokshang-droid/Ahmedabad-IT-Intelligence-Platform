import React from "react";

const TECH_BRANDS = {
  react: { color: "#61DAFB", abbr: "Re" },
  "next.js": { color: "#0EA5E9", abbr: "Nx" },
  angular: { color: "#DD0031", abbr: "Ng" },
  vue: { color: "#42B883", abbr: "Vu" },
  "nuxt.js": { color: "#00DC82", abbr: "Nu" },
  svelte: { color: "#FF3E00", abbr: "Sv" },
  "tailwind css": { color: "#38BDF8", abbr: "Tw" },
  bootstrap: { color: "#7952B3", abbr: "Bs" },
  jquery: { color: "#0769AD", abbr: "jQ" },
  typescript: { color: "#3178C6", abbr: "TS" },
  "node.js": { color: "#339933", abbr: "Nd" },
  express: { color: "#64748B", abbr: "Ex" },
  django: { color: "#092E20", abbr: "Dj" },
  python: { color: "#3776AB", abbr: "Py" },
  laravel: { color: "#FF2D20", abbr: "Lv" },
  php: { color: "#777BB4", abbr: "PHP" },
  "asp.net": { color: "#512BD4", abbr: ".N" },
  "ruby on rails": { color: "#CC0000", abbr: "Rb" },
  java: { color: "#ED8B00", abbr: "Jv" },
  fastapi: { color: "#009688", abbr: "FA" },
  postgresql: { color: "#4169E1", abbr: "PG" },
  mysql: { color: "#4479A1", abbr: "My" },
  mongodb: { color: "#47A248", abbr: "Mg" },
  redis: { color: "#DC382D", abbr: "Rd" },
  firebase: { color: "#FFCA28", abbr: "Fb" },
  nginx: { color: "#009639", abbr: "Nx" },
  apache: { color: "#D22128", abbr: "Ap" },
  litespeed: { color: "#2563EB", abbr: "LS" },
  "microsoft iis": { color: "#0078D4", abbr: "IIS" },
  cloudflare: { color: "#F38020", abbr: "CF" },
  aws: { color: "#FF9900", abbr: "AWS" },
  "google cloud": { color: "#4285F4", abbr: "GCP" },
  azure: { color: "#0078D4", abbr: "Az" },
  vercel: { color: "#64748B", abbr: "Vc" },
  netlify: { color: "#00C7B7", abbr: "Nf" },
  wordpress: { color: "#21759B", abbr: "WP" },
  shopify: { color: "#96BF48", abbr: "Sh" },
  webflow: { color: "#4353FF", abbr: "Wf" },
  magento: { color: "#EE672F", abbr: "Mg" },
  drupal: { color: "#0678BE", abbr: "Dr" },
  hubspot: { color: "#FF7A59", abbr: "HS" },
};

export default function TechBadge({ name }) {
  const key = (name || "").toLowerCase();
  const brand = TECH_BRANDS[key] || {
    color: "#2563EB",
    abbr: (name || "?").slice(0, 2).toUpperCase(),
  };

  return (
    <span className="tech-badge" title={name}>
      <span
        style={{
          width: 22,
          height: 22,
          borderRadius: 6,
          backgroundColor: `${brand.color}22`,
          color: brand.color,
          border: `1px solid ${brand.color}55`,
          display: "inline-flex",
          alignItems: "center",
          justifyContent: "center",
          fontSize: "0.66rem",
          fontWeight: 800,
          letterSpacing: "-0.02em",
          flexShrink: 0,
        }}
      >
        {brand.abbr}
      </span>
      <span>{name}</span>
    </span>
  );
}
