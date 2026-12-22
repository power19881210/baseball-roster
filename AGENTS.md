# AGENTS.md：給接手的 AI 編碼助理（Codex 等）

本專案：**棒球隊管理與報名系統**。這是屏東縣復興國小專輔老師張育宏為學校棒球隊做的免費工具，由他與 Claude 共同協作製作。
使用者是學校老師，不是工程師：**回覆、介面文字一律用繁體中文**，說明時要白話。

## 1. 檔案地圖

| 路徑 | 內容 |
|---|---|
| `src/index.html` | **唯一要手動修改的原始檔**。整個系統是單一 HTML，HTML、CSS、JS 都在裡面，函式庫從 jsdelivr CDN 載入 |
| `app/index.html` | 由 `scripts/build.sh` 產生的桌面版（CDN 換成 `vendor/`）。**不要手改** |
| `app/vendor/` | 離線用函式庫：docxtemplater、pizzip、xlsx-js-style、pdf.js、pdf-lib、`mp/`（MediaPipe 去背模型）、`dp/`（docx-preview、jszip） |
| `main.js`、`package.json`、`build/` | Electron 桌面程式與圖示。視窗開啟時最大化，F11 切換全螢幕 |
| `.github/workflows/build.yml` | 手動觸發，打包 Windows 安裝版 EXE 與 Mac DMG，發布到 Release `v<version>` |
| `docs/index.html` | 介紹與使用方法網頁（GitHub Pages）。內含「版本紀錄」表 |
| `docs/download/` | 網頁檔離線版 zip（由 build.sh 產生） |
| `pwa/` | 網站安裝版（PWA）素材：`head.html` 會插在 `<meta name="version">` 後面 |
| `scripts/build.sh` | 產生 app/index.html、離線版 zip、PWA zip |
| `安裝說明.txt`、`README.md` | 給使用者看的說明（含 Mac「仍要打開」步驟） |

## 2. 修改後的標準流程

```bash
# 1. 改 src/index.html
# 2. 測試（見第 6 節）
bash scripts/build.sh                      # 產生 app/index.html 與 zip
git add -A && git commit -m "V2.0 第N版：…" && git push origin main
gh workflow run build.yml -R power19881210/baseball-roster --ref main   # 打包 EXE/DMG（約 5–10 分鐘）
```

- 只推 tag 不會觸發打包。workflow 是 `workflow_dispatch`，release 會覆蓋同版號的檔案。
- 下載驗證：`gh release view v2.0.0 -R power19881210/baseball-roster`。
- **Windows 安裝檔改用 MSI（2026-12-22 起）**：打包完成後，再手動執行 Actions「打包 MSI 安裝檔」（`.github/workflows/msi.yml`，輸入 tag 例如 `v2.0.0`），會把 Setup.exe 的程式檔改包成 `BaseballRoster-Setup-X.Y.0.msi` 傳回同一個 Release。`docs/index.html` 的 Windows 下載連結指向這個 .msi。打包腳本在 `tools/msi/`。
- Mac 版**沒有**付費簽章（使用者不打算付費）。第一次開啟要到「系統設定 → 隱私權與安全性 → 仍要打開」。不要再建議付費簽章。

## 3. 版本規則（很重要）

- 版本號（V2.0）**只有使用者明確說要升版時才改**，例如「升到 2.1」。其餘都維持原版號。
- 每次發布視為同版號的「第 N 版」小改版，**要在兩個地方寫日期與時間（台灣時間）**：
  1. `src/index.html` 使用說明裡的版本紀錄 `<li><b>V2.0</b>（日期）：…`，在最後補一句改了什麼；
  2. `docs/index.html` 的 `#ver` 區：V2.0 表格最上面新增一列 `第 N 版｜YYYY-MM-DD HH:MM｜內容`，並同步更新三處「目前：第 N 版（時間）」（表格標題、頁首 `.ver`、頁尾）。
- 升版時要改的地方：`src/index.html` 的 `<meta name="version">`、`.ver` 徽章、設定「關於」、頁尾、`d.appVer`、版本紀錄；`package.json` 的 version；`docs/index.html` 的下載檔名（`BaseballRoster-Setup-X.Y.0.msi`、`BaseballRoster-X.Y.0-mac.dmg`、`BaseballRoster-X.Y-web.zip`）；`安裝說明.txt`、`README.md`、`main.js` 的 V 字樣。

## 4. 架構重點

- 全部狀態在一個物件 `S`，存在 localStorage `fx-bb-v1`（`save()` 會記 `S.editAt`；`saveRaw()` 不重繪）。大頭照原圖存在 IndexedDB `fx-bb-img`（`IDB.get/put/del`）。
- 主要資料：`S.players`、`S.matches`（已存比賽）、`S.cur`（編輯中的比賽，`syncCur()` 會寫回 matches）、`S.hist`（歷年比賽紀錄）、`S.staff`（職員名冊）、`S.notes`、`S.events`（行事曆）、`S.att`（點名，依日期）、`S.fit`／`S.fitItems`（體能）、`S.gear`、`S.money`、`S.seal`／`S.sealOpt`（數位印章）、`S.enOpt`（在學證明選項）、`S.pRule`（投手規則）、`S.pos4`（守位只用投／捕／內／外）。
- 每場比賽 `m.games[]`：`{id,d,rnd,opp,score,st:{pid:{pa,h,so,bb,sac,rbi,r,po,a,e,fpos,cond,rate,cmt,ip,np,ph,pr,pso,pbb}},lu:[{pid,pos}],lu10}`。
- 頁面切換用 `go(view)`。左側 nav 是 `data-v`，有 `TT` 標題表和 `AREA` 對應。各頁的 render：`renderHome`、`renderPlayers`、`renderNotes`、`renderMatch`、`renderStat`、`renderHist`、`renderAtt`、`renderCal`、`renderFit`、`renderGear`、`renderSync`。比賽頁分頁用 `setMT(k)`：info、pick、staff、form、book、docs、stat。
- Word 檔是手寫 OOXML：`wp()`、`wr()`、`pic()`、`apic()`（浮動圖、可置於文字後）、`docxPack(body,imgs,sect)`。輸出一律走 `outDoc(name,blob)`，會依旗標 `PV` 決定要預覽（docx-preview）還是下載。下載用 `saveFile(name,data)`。
- 所有 JS 在**同一個 script 區塊**裡：新增 `const` 前先搜尋有沒有同名的，以前發生過 `PF` 重複宣告，讓整頁白掉。
- 介面有 RWD：手機自動切成行動版。新增畫面時記得補 `@media(max-width:700px)` 的樣式。
- 配色（V2.0）：深藍 `--grass:#1e4a8c`、棒球紅 `--clay:#d9433b`、側欄深藍漸層。

## 5. 隱私與內容規則（不可違反）

- 球員資料包含未成年學生的身分證字號、生日、地址。**絕對不要**把任何真實學生資料寫進程式、範本、測試檔或 commit。測試一律用虛構姓名。
- 資料只存在使用者電腦。不要加任何把資料上傳到外部伺服器的功能。同步只透過使用者自己的 Google 雲端硬碟資料夾（File System Access API）。
- 設計者署名只出現在「設定 → 一般 → 關於本系統」，不要加在首頁或頁尾：
  `設計：屏東縣復興國小 專輔老師 張育宏 與 Claude 共同協作`、`yuhungcareu@gmail.com`、`本程式免費使用，請勿拿來營利。`
- 秩序冊格式使用者要求不要改動，除非他明確要求。
- 線上量表類網頁才需要 noindex；本系統與介紹網站可以被搜尋引擎收錄，要改的話照使用者指示。

## 6. 測試建議

- 用 Playwright（Chromium）開 `src/index.html`，可把 CDN 換成本機 `app/vendor` 路徑以離線測試。第一次開會出現設定精靈：填 `#setSchool` 再按 `#setOk`。
- `window.__test`（S、posTxt…）和 `window.__d`（mergeData、pitchStatus、icsOf…）可以在測試時呼叫。
- Word 輸出用 LibreOffice 轉 PDF 檢查頁數與版面：`soffice --headless --convert-to pdf x.docx`、`pdfinfo`、`pdftoppm`。
- 版面要求：縣運版在學證明一頁 20 人、B 表一張 20 位、團體名冊盡量一頁。改印章、關防尺寸後要確認沒有多出空白頁。

## 7. 待辦／可能的下一步

- 刪除同步（目前在一台刪除的資料，同步後會在另一台復活）：可以考慮加「刪除標記」。
- 在 Electron 實機測試 Google 雲端硬碟資料夾同步。
- 合興盃、省躬盃的比賽月份未知（`monTxt` 顯示「月份待核」）。
