#!/usr/bin/env bash
# 產生所有發布檔：
#   app/index.html          ← 桌面版（Electron）用，CDN 改成本機 vendor/
#   docs/app/               ← GitHub Pages 線上版（沿用桌面版與本機函式庫）
#   dist/web/…_網頁檔離線版.zip、docs/download/BaseballRoster-X.Y-web.zip
#   dist/web/…_網站安裝版.zip（PWA）
# 唯一要手動改的原始檔是 src/index.html（線上 CDN 版）。
set -euo pipefail
cd "$(dirname "$0")/.."
VER=$(grep -o '<meta name="version" content="[0-9.]*"' src/index.html | grep -o '[0-9][0-9.]*')
NAME="棒球隊管理與報名系統"
echo "版本 V$VER"

# 1) 桌面版：CDN → vendor/
sed -e 's#https://cdn.jsdelivr.net/npm/docxtemplater@3.71.1/build/#vendor/#' \
    -e 's#https://cdn.jsdelivr.net/npm/pizzip@3.3.0/dist/#vendor/#' \
    -e 's#https://cdn.jsdelivr.net/npm/xlsx-js-style@1.2.0/dist/#vendor/#' \
    -e 's#https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/build/#vendor/#g' \
    -e 's#https://cdn.jsdelivr.net/npm/pdf-lib@1.17.1/dist/#vendor/#' \
    -e 's#https://cdn.jsdelivr.net/npm/@mediapipe/selfie_segmentation@0.1.1675465747/#vendor/mp/#' \
    -e 's#https://cdn.jsdelivr.net/npm/docx-preview@0.4.1/dist/#vendor/dp/#' \
    -e 's#https://cdn.jsdelivr.net/npm/jszip@3.10.1/dist/#vendor/dp/#' \
    src/index.html > app/index.html
if grep -q 'cdn.jsdelivr' app/index.html; then echo "⚠ app/index.html 還有 CDN 網址，請在 build.sh 補對應"; exit 1; fi

# GitHub Pages 從 docs/ 發布，線上版使用同站的函式庫。
rm -rf docs/app/vendor
mkdir -p docs/app
cp app/index.html docs/app/index.html
cp -r app/vendor docs/app/vendor

# 2) 網頁檔離線版
rm -rf dist/web && mkdir -p "dist/web/${NAME}_V$VER"
cp app/index.html "dist/web/${NAME}_V$VER/${NAME}.html"
cp -r app/vendor "dist/web/${NAME}_V$VER/"
sed "s/V[0-9]\.[0-9]/V$VER/g" scripts/offline-readme.txt > "dist/web/${NAME}_V$VER/請先讀我.txt"
(cd dist/web && zip -qr "${NAME}_V${VER}_網頁檔離線版.zip" "${NAME}_V$VER")
rm -f docs/download/BaseballRoster-*-web.zip
cp "dist/web/${NAME}_V${VER}_網頁檔離線版.zip" "docs/download/BaseballRoster-${VER}-web.zip"

# 3) 網站安裝版（PWA，放到任何 https 網站即可安裝）
rm -rf dist/pwa && mkdir -p dist/pwa && cp pwa/* dist/pwa/ && rm dist/pwa/head.html
python3 - "$VER" <<'PY'
import sys;v=sys.argv[1]
s=open('src/index.html',encoding='utf-8').read();a=f'<meta name="version" content="{v}">\n'
assert s.count(a)==1;s=s.replace(a,a+open('pwa/head.html',encoding='utf-8').read())
open('dist/pwa/index.html','w',encoding='utf-8').write(s)
PY
sed -i "s/bb-v[0-9.]*-[0-9]*/bb-v$VER-$(date +%m%d%H%M)/" dist/pwa/sw.js
(cd dist/pwa && zip -qr "../web/${NAME}_V${VER}_網站安裝版.zip" .)
ls -la dist/web/*.zip docs/download/
echo "完成。安裝檔：push 後執行 gh workflow run build.yml（見 AGENTS.md）"
