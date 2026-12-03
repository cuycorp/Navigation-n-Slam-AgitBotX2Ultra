#!/bin/bash
# Export docs/report/sumup_report.md to docs/report/sumup_report.pdf (3-page, two-column A4 summary).
set -e
cd "$(dirname "$0")/.."
MDIT=$(ls -d ~/.vscode/extensions/marp-team.marp-vscode-*/node_modules/markdown-it | tail -1)
CAPTIONS=1 node tools/render.js "$MDIT" sumup_report.md tools/sumup-print.css _sumup.html
for k in 1 2 3; do
  rm -f sumup_report.pdf
  timeout 120 google-chrome --headless --disable-gpu --no-pdf-header-footer --virtual-time-budget=20000 \
    --run-all-compositor-stages-before-draw --user-data-dir=/tmp/report-chrome-profile \
    --print-to-pdf=sumup_report.pdf "file://$PWD/_sumup.html" >/dev/null 2>&1 < /dev/null || true
  N=$(pdfinfo sumup_report.pdf 2>/dev/null | awk '/Pages/{print $2}'); [ "${N:-0}" -gt 0 ] && break
done
rm -f _sumup.html
echo "sumup_report.pdf: ${N:-0} pages"
