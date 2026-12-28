#!/bin/sh
# 把 v4d/src 下的模块合并成一个可独立运行的 HTML（ULTRA 版本）
cd "$(dirname "$0")" || exit 1
OUT="红狼历险记3D-ULTRA.html"
FILES=$(ls src/[0-9]*.js | sort)
{ cat src/head.html; for f in $FILES; do printf '\n'; cat "$f"; done; printf '\n</script>\n</body>\n</html>\n'; } > "$OUT"
for f in $FILES; do node --check "$f" || exit 1; done
cp "$OUT" index.html
echo "OK $(wc -c < "$OUT") bytes -> v4d/$OUT"
