#!/bin/bash
set -euo pipefail

: "${BUILD_DIR:?BUILD_DIR is not set}"
cd "${BUILD_DIR}"

shopt -s nullglob

# Move rendered files (html, txt) if they exist
for ext in html txt; do
  for f in templates/*."${ext}"; do
    [ -e "${f}" ] && mv -f "${f}" ./
  done
done

# HTML -> PDF via WeasyPrint (non-fatal, but show errors)
for html in ./*.html; do
  [ -e "${html}" ] || continue
  base=$(basename "${html}" .html)
  weasyprint "${html}" "${base}.pdf" || echo "warning: weasyprint failed for ${html}"
  [ -f "${base}.pdf" ] || echo "warning: no PDF produced for ${html}"
done

# Clean up, keep final outputs
find . -maxdepth 1 -type f \
  -not -name '*.pdf' \
  -not -name '*.html' \
  -not -name '*.txt' \
  -not -name '*.tex' \
  -delete 2>/dev/null || true
