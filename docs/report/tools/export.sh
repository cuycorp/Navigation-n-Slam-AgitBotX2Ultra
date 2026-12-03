#!/bin/bash
# Export docs/report/report.md to docs/report/report.pdf: flowing A4 document (markdown-it + headless Chrome).
# Usage: bash docs/report/tools/export.sh
set -e
cd "$(dirname "$0")/.."
MDIT=$(ls -d ~/.vscode/extensions/marp-team.marp-vscode-*/node_modules/markdown-it | tail -1)
node tools/render.js "$MDIT" report.md tools/report-print.css _print.html
for k in 1 2 3; do
  rm -f report.pdf
  timeout 120 google-chrome --headless --disable-gpu --no-pdf-header-footer --virtual-time-budget=20000 \
    --run-all-compositor-stages-before-draw --user-data-dir=/tmp/report-chrome-profile \
    --print-to-pdf=report.pdf "file://$PWD/_print.html" >/dev/null 2>&1 < /dev/null || true
  N=$(pdfinfo report.pdf 2>/dev/null | awk '/Pages/{print $2}'); [ "${N:-0}" -gt 2 ] && break
done
rm -f _print.html
echo "report.pdf: ${N:-0} pages"
