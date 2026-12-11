#!/usr/bin/env bash
# Deploys the AdMathPro site to Netlify (site "admathpro").
# Usage: ./deploy.sh <work-dir>   (work-dir needs netlify-cli and @netlify/blobs installed with npm)
# Netlify auth comes from NETLIFY_AUTH_TOKEN, or from the cloud session's proxy.
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
WORK="${1:?give a work dir with node_modules (netlify-cli, @netlify/blobs)}"
SITE="admathpro"

rm -rf "$WORK/public" "$WORK/netlify"
mkdir -p "$WORK/public/fonts" "$WORK/netlify/functions"
cp "$SRC"/{index.html,service.html,og-calculator.png,og-service.png,favicon-32.png,apple-touch-icon.png} "$WORK/public/"
cp "$SRC"/fonts/{archivo.woff2,OFL-archivo.txt} "$WORK/public/fonts/"
cp "$SRC"/netlify/functions/*.mjs "$WORK/netlify/functions/"
cat > "$WORK/netlify.toml" <<'TOML'
[build]
  publish = "public"
  functions = "netlify/functions"
[functions]
  node_bundler = "esbuild"
[[headers]]
  for = "/fonts/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"
TOML
cd "$WORK"
NETLIFY_AUTH_TOKEN="${NETLIFY_AUTH_TOKEN:-proxy-injected}" npx netlify deploy --prod --no-build \
  --site "$SITE" --dir public --functions netlify/functions --message "${DEPLOY_MSG:-AdMathPro update}"
