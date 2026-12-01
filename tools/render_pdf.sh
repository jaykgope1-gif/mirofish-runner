#!/usr/bin/env bash
# Render a client report: Markdown -> styled HTML (pandoc) -> A4 PDF (Playwright's Chromium).
# Usage: tools/render_pdf.sh client_audits/audit_report.md client_audits/audit_report.pdf
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
md="$1"; pdf="$2"; html="$(mktemp --suffix=.html)"
pandoc "$md" -s --css="$here/report.css" --embed-resources -o "$html"
node -e '
const { chromium } = require("playwright");
(async () => {
  const [inp, out] = process.argv.slice(1);
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto("file://" + inp);
  await p.pdf({ path: out, format: "A4", printBackground: true, preferCSSPageSize: true });
  await b.close();
})();' "$html" "$(realpath -m "$pdf")"
rm -f "$html"
pages=$(pdfinfo "$pdf" 2>/dev/null | awk '/^Pages/{print $2}')
echo "$pdf: ${pages:-?} page(s)"
