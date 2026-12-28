#!/bin/sh
# 把 src/ 下的模块合并成一个可独立运行的 HTML
cd "$(dirname "$0")" || exit 1
OUT="红狼历险记.html"
{ cat src/head.html; cat src/0*.js; printf '\n</script>\n</body>\n</html>\n'; } > "$OUT"
cat src/0*.js > /tmp/rw_check.js && node --check /tmp/rw_check.js && echo "OK $(wc -c < "$OUT") bytes -> $OUT"
