# Santa's Forks：怎麼搭建、怎麼運作

這份文件說明怎麼從零把專案跑起來，以及從你輸入問題到看到結果，中間每一步由哪段程式處理。內容依目前的程式碼寫成。想了解題目、數據和參賽進度，請看 [專案總覽](PROJECT_OVERVIEW.md)。

## 1. 總覽

**一句話：你問一個問題，AI 先分析一次，再把「換一種做法」的版本各自放到一個 Archil branch 上跑，最後告訴你哪些選擇會改變答案。**

```mermaid
flowchart TD
    Q["你：選資料、輸入問題"] --> UI["app.py：按 Scout the chimneys"]
    UI --> W["Gemini 寫分析程式"]
    W --> M["Archil 主 disk 執行：第一根煙囪"]
    M -->|"程式出錯，最多重寫 2 次"| W
    M --> R["規則找分岔（7 類）"]
    R --> A["Gemini 最多再提 2 個選擇"]
    A --> P["你：勾選要走的煙囪，按 Send the sleigh"]
    P --> C["在主 disk 建一個 checkpoint"]
    C --> B1["branch 1：執行"]
    C --> B2["branch 2：執行"]
    C --> B3["branch ...：執行"]
    B1 --> V{"和第一根煙囪的答案比較"}
    B2 --> V
    B3 --> V
    V -->|"相同"| G["🎁 禮物"]
    V -->|"不同"| K["🪨 煤炭"]
    G --> S["🎄 Santa's report"]
    K --> S
    K -.->|"可選：Dig deeper（禮物也可以挖）"| D["在那個 branch 上再建 checkpoint，最多分出 3 個子 branch"]
    D --> S
```

三個部分各管一件事：

| 部分 | 負責 |
|---|---|
| 你的電腦（Streamlit） | 介面、流程控制、找分岔、判定禮物或煤炭、快取 |
| Gemini | 寫和改分析程式、幫選擇排序、提議新選擇、寫結論 |
| Archil | 存資料、執行 AI 寫的程式、建立 checkpoint 和 branch |

AI 寫的程式只在 Archil 上執行，不會在你的電腦上跑。

## 2. 從零搭建

### 2.1 需要什麼

| 項目 | 說明 |
|---|---|
| Windows 和 Python 3.12 | 實際測試過的環境 |
| Archil 帳號、一個 disk、一把 API key | 要問新問題才需要 |
| Gemini API key（免費） | 要問新問題才需要 |
| WSL | **不需要** |

只想看存好的 demo，做完 2.2 就可以，不用任何 key。

**為什麼不需要 WSL？** Archil 的 CLI 要把 disk 掛載成資料夾時，需要 Linux，所以在 Windows 上得用 WSL。開發初期我們用它試過 branch。但 app 走的是 Archil 的 Python SDK，從 Windows 就能上傳檔案、執行程式和建立 branch。唯一用到 CLI 的是建立 checkpoint，那行指令是送到 Archil 上執行的。

### 2.2 安裝並打開

在專案資料夾的 PowerShell 裡執行：

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\pip install -r requirements.txt
```

```powershell
.venv\Scripts\streamlit run app.py
```

打開 http://localhost:8501 ，會看到足球紅牌的 demo。`.streamlit/config.toml` 設定成只有這台電腦連得到。

### 2.3 設定 Archil 和 Gemini

1. 在 Archil 網站的 console 建立一個 disk，記下它的 disk ID 和區域，再建立一把 API key。
2. 打開 `santa/archil_client.py`，把 `DISK_ID` 和 `REGION` 改成你自己的。這兩個值寫在程式裡，不在 `.env`。
3. 到 [Google AI Studio](https://aistudio.google.com/apikey) 建立一把免費的 Gemini key。
4. 複製設定檔範本，再用編輯器填入 key：

   ```powershell
   Copy-Item .env.example .env
   ```

| 變數 | 必填 | 用途 |
|---|---|---|
| `ARCHIL_API_KEY` | 是 | app 用它連到你的 disk |
| `GEMINI_API_KEY` | 是 | 寫程式、排序、提議、寫結論 |
| `GEMINI_MODEL` | 否 | 指定一個模型。留空就自動挑，而且塞車時會換下一個 |
| `ARCHIL_MOUNT_TOKEN` | 否 | 只有用 CLI 手動掛載 disk 才需要，app 不會用到 |

`.env` 已經被 `.gitignore` 排除。不要把 key 貼到程式、截圖或對話裡。

disk 上的 Python 套件不用自己裝：第一次執行時，`ensure_runtime()` 會把 pandas、matplotlib、scipy 和 statsmodels 裝到 disk 上。之後每次執行和每個 branch 都直接用同一份。

### 2.4 確認可以用

| 指令 | 檢查什麼 | 需要 |
|---|---|---|
| `.venv\Scripts\python -m unittest discover tests` | 找分岔、判定、報告的規則 | 不用 key |
| `.venv\Scripts\python scripts\smoke_test.py --offline` | 上傳、在 Archil 執行、自動修錯、快取。用寫死的假 AI，第一次故意寫錯 | Archil |
| `.venv\Scripts\python scripts\smoke_test.py` | 同上，但由 Gemini 寫程式 | Archil 和 Gemini |

smoke test 成功時，最後一行是 `SMOKE TEST PASSED`。

不開網頁也能跑完整流程。這會建立真的 branch，而且兩把 key 都需要：

```powershell
.venv\Scripts\python scripts\run_forks.py data\sample.csv "Do students who study longer get higher scores?"
```

## 3. 一次完整執行的流程

整個流程分三段，各由一個按鈕開始：

| 按鈕 | 函式 | 做什麼 |
|---|---|---|
| Scout the chimneys | `sleigh.plan()` | 第一根煙囪，加上找分岔 |
| Send the sleigh 🛷 | `sleigh.ride()` | 在各自的 branch 上跑你勾選的煙囪 |
| ⛏ Dig deeper | `sleigh.dig()` | 從一根煙囪再往下分一層 |

工作由 `santa/job.py` 的 `Job` 放到背景執行，並記錄每根煙囪進行到哪一步，畫面才能一直顯示 Santa 卡在煙囪裡的動畫。

### 3.1 Scout：第一根煙囪

1. **讀資料**（`engine.load_csv_text`）：先當 UTF-8 讀，不行再用 Big5（cp950）。上傳的檔案會存在本機的 `.cache/uploads/`。
2. **做摘要**（`engine.profile`）：列數，每個欄位的型別、缺值數、有幾種不同的值，以及前 5 列。
3. **上傳 CSV** 到主 disk 的 `data/`。檔名由內容算出來，所以同一份資料只傳一次。
4. **寫程式**（`llm.write_script`）：Gemini 依摘要和問題寫一支 Python 程式。規則要求它照資料原本的樣子分析，不刪離群值、不補缺值、不轉換欄位。
5. **執行**（`engine.run_script`）：透過 Archil 的 serverless `exec` 執行，每支程式最多 2 分鐘。程式必須寫出 `result.json`（關鍵數字、p 值、使用列數、做了哪些假設）和 `chart.png`。
6. **修錯**：程式出錯、沒寫出檔案或格式不對時，把程式和錯誤訊息交給 Gemini 重寫，最多 2 次。每次都有自己的資料夾，失敗的檔案不會混進結果。
7. **寫結論**（`llm.write_conclusion`）：數字出來之後才寫，只給 Gemini 問題和算好的數字，避免它事先編出結論。

### 3.2 Scout：找分岔

1. **規則**（`forks.detect`）看資料和第一支程式，找七類選擇：

   | 類別 | 什麼時候出現 | 換成什麼做法 |
   |---|---|---|
   | 離群值 | 有值落在四分位距 1.5 倍之外，且不超過 10% 的列 | 刪掉，或拉回邊界 |
   | 缺值 | 超過 5% | 補上中位數 |
   | 偏態 | 偏度大於 2，且數值都是正的 | 取 log |
   | 隱藏因素 | 程式沒用到的分組欄位，或和分析欄位有關聯的數值欄位 | 控制該欄位 |
   | 方法 | 有極端值，或把次數當成有/沒有來分析 | 排序檢定、穩健迴歸、Poisson 迴歸 |
   | 算法 | 有場數、里程這類「機會多寡」的欄位 | 改看比率，或改看總數 |
   | 對象 | 分組欄位至少有 3 組，或有日期欄位 | 排除最大的一組，或最舊的四分之一 |

2. **建議走哪些**（`forks.choose`）：每類風險先選一根。選擇比名額（至少 3 根）多時，由 Gemini 排序決定優先順序。「對象」類只列出來，不會自動勾選。
3. **AI 提議**（`forks.propose`）：Gemini 最多再提 2 個規則沒找到的選擇。`check_proposal` 檢查欄位是否存在、是否重複，並擋掉理由是「看看結果會不會變」的提議；接著 `second_look` 請 Gemini 再審一次，沒有明確說 YES 就不採用。通過的標上 **✨ AI-proposed**，預設不勾。

最後由你決定要勾哪些。

### 3.3 Send the sleigh：每根煙囪一個 branch

由 `sleigh.send()` 處理：

1. **建 checkpoint**：在主 disk 上建一個，把資料和套件固定在這一刻。同一趟之後再跑會沿用。
2. **建 branch**：每根煙囪各一個，都從這個 checkpoint 分出來。每個 branch 有自己的 disk ID，SDK 可以直接連上去執行，各條路線的檔案不會互相覆蓋。
3. **同時執行**：最多 4 根一起跑（`run_path`）。改法有兩種：
   - **只改資料**：離群值、缺值、log 和對象。先用一小段 `prep.py` 改好資料，再跑和第一根煙囪一模一樣的程式，所以差別只來自這個選擇。
   - **改程式**：控制變數、方法、算法和 AI 提議。請 Gemini 只改第一支程式的一個地方，出錯時最多重寫 2 次。
4. **一根失敗不影響其他**：失敗的標示 Stuck，不列入計算。再按一次 Send the sleigh，只會重跑沒完成的。

### 3.4 判定禮物或煤炭

由 `forks.compare()` 用固定規則判定，不問 AI：

| 情況 | 結果 |
|---|---|
| 方向相同，而且都顯著（p < 0.05） | 🎁 |
| 兩邊都不顯著 | 🎁 |
| 一邊顯著、一邊不顯著 | 🪨 |
| 兩邊都顯著，但方向相反 | 🪨 |
| 都沒有做檢定 | 正負方向相同、數字相差在 20% 以內是 🎁，否則是 🪨 |

### 3.5 Dig deeper：再往下一層

1. 從那根煙囪的 branch 開始，沿用它的資料和程式，再用規則找一次分岔。
2. 最多選 3 個，不含 AI 提議，也不重複原本的選擇。
3. 在那個 branch 上建 checkpoint，再分出子 branch，所以子煙囪會繼承上一層的檔案。
4. 每個結果比較兩次：和第一根煙囪比（決定禮物或煤炭），也和上一層比。

只能往下挖一層。選擇試得越多，越容易碰巧出現煤炭，所以刻意限制數量。

### 3.6 什麼資料會送到哪裡

| 對象 | 收到什麼 |
|---|---|
| Gemini | 你的問題、欄位摘要、**前 5 列資料**、分析程式、執行的錯誤訊息、算出來的數字，以及找到的選擇 |
| Archil | 完整的 CSV、程式、結果和圖表 |

Gemini 的免費方案可能會把內容用來改善 Google 的產品，所以**只用公開或去識別化的資料**。

### 3.7 快取和重試

- **快取**在本機的 `.cache/`：第一根煙囪、找到的分岔、每根完成的煙囪和整份報告都會存下來。同一份資料問同一個問題，會直接使用存好的結果。
- **Gemini 塞車**：`GEMINI_MODEL` 留空時，會列出這把 key 能用的 Flash 模型，最多記 5 個（3 個一般版、2 個 lite 版），清單保留一天。遇到忙碌、額度用完或連線失敗就換下一個。
- **Archil 連線**：連線中斷或伺服器忙碌（例如 RemoteProtocolError、逾時、5xx）時，每個 Archil 動作會自動再試，最多 4 次，中間等 2、5、10 秒。真正的錯誤（例如檔案不存在）不會重試。建立 branch 前會先找有沒有同名的，checkpoint 也會先確認，所以重試不會多做出刪不掉的東西。4 次都失敗時，畫面會顯示「Archil's connection dropped…」的提示，而不是錯誤訊息；完成的煙囪都已保存，再按一次就會接著跑。
- **建立紀錄**：每個 checkpoint 和 branch 都記在本機的 `archil_manifest.jsonl`。

## 4. 模組架構

| 檔案或資料夾 | 職責 |
|---|---|
| `app.py` | Streamlit 頁面：側欄、七個章節、New ride、按鈕 |
| `santa/archil_client.py` | 連到一個 disk 或 branch：上傳、讀取、執行、安裝套件 |
| `santa/llm.py` | 呼叫 Gemini：寫程式、改程式、寫結論、換模型 |
| `santa/engine.py` | 第一根煙囪：摘要 → 寫程式 → 執行 → 修錯 → 檢查結果 |
| `santa/forks.py` | 找分岔、挑選、檢查 AI 提議、判定禮物或煤炭 |
| `santa/sleigh.py` | 整趟流程：`plan`、`ride`、`dig`，還有 checkpoint、branch 和快取 |
| `santa/job.py` | 背景執行、進度、預覽用的排演 |
| `santa/story.py` | 章節名稱、旁白、資料來源說明（英文和中文） |
| `santa/scene.py` | 火爐動畫和等待動畫 |
| `santa/report.py` | 最後的 Santa's report |
| `data/` | 範例資料：紅牌、大學、SBA 貸款、HMDA 房貸、12 位虛構學生 |
| `demo/` | 8 個存好的 demo；標題和順序在 `demo/order.json` |
| `scripts/` | smoke test、命令列執行、重建紅牌、大學、SBA、HMDA 資料 |
| `eval/` | 答案已知的考題、評分程式、結果 |
| `tests/` | 單元測試 |
| `docs/` | 說明文件、影片腳本、截圖和動畫 |

## 5. 前端畫面

### 5.1 七個章節

上方的章節列可以直接跳到各章。沒有內容的章節會自動省略，編號照樣連續。

| 章節 | 顯示什麼 |
|---|---|
| 1. 🎅 The wish | 問題、資料名稱、列數、欄數和來源 |
| 2. 🏠 The first chimney | 第一個答案：數字、p 值、結論、圖，程式可以展開 |
| 3. 🔭 Scouting the rooftops | 找到的選擇和理由，分成有走的和沒走的 |
| 4. 🎁 Down the chimneys | 火爐動畫，以及每根煙囪的答案變了沒有 |
| 5. ⛏ Digging deeper | 往下挖的結果。沒挖過就沒有這章 |
| 6. 🛷 The sleigh route | checkpoint、branch 和子 branch 的樹狀圖，以及各自新增的檔案 |
| 7. 🎄 Santa's report | 總結：答案取決於哪個選擇、往下挖發現什麼。**⬇ Download report (.md)** 可以把整趟結果存成一個 Markdown 檔，不呼叫任何 API |

問題是中文時，章節標題、旁白和總結也用中文。旁白和總結都是固定句型加上存好的數字，不呼叫 AI。

### 5.2 左側欄

| 區塊 | 內容 |
|---|---|
| 🛷 New ride | 問新問題，會呼叫 Gemini 和 Archil |
| ⭐ Start here | 主打的紅牌 demo |
| 📚 More stories | 其他 5 個 demo，照建議的觀看順序 |
| 🕘 Your rides | 在這台電腦上另外跑過的，新的在上面 |
| 🔧 Tools | **Preview the wait**：約 20 秒的等待動畫預覽，不呼叫任何 API |

## 6. 錄影模式和存好的 demo

8 個 demo 存在 `demo/`，跟著 git 一起走，打開時不需要 key，也不會呼叫 API。

錄影時用錄影模式，執行下面兩行：

```powershell
$env:DEMO_ONLY = "1"
```

```powershell
.venv\Scripts\streamlit run app.py
```

| 錄影模式下 | |
|---|---|
| 不會顯示 | Your rides，以及你在本機對 demo 做的 Dig deeper |
| 不能按 | Scout the chimneys、⛏ Dig deeper |
| 照常可用 | 8 個 demo、章節列、Replay、Preview the wait |

側欄下方會顯示「🎬 Recording mode: saved stories only.」。要恢復平常模式，先執行下面這行再重新啟動：

```powershell
Remove-Item Env:DEMO_ONLY
```

逐段的畫面和台詞在 [影片腳本](video_script.md)。

## 7. 評估：怎麼知道它有用

`eval/` 有四批共 36 題答案已知的考題：21 題有陷阱，15 題沒有。第四批 8 題全部是真實、已發表的資料（來源見 `eval/v4/SOURCES.md`）。對手是同一個 Gemini 模型，被要求自己檢查答案。考題和評分規則在開跑前就存進 git。

| 想做什麼 | 指令 | 需要 |
|---|---|---|
| 重新計算雙方成績 | `.venv\Scripts\python eval\compare.py` | 不用 key |
| 重新計算 Santa's Forks 第四批成績 | `.venv\Scripts\python eval\run_eval.py v4 --score` | 不用 key |
| 跑 Santa's Forks 還沒有結果的考題 | `.venv\Scripts\python eval\run_eval.py v4` | 兩把 key |
| 跑對手還沒有結果的考題 | `.venv\Scripts\python eval\self_check.py v4` | 兩把 key |

把 `v4` 換成 `v1`、`v2` 或 `v3` 就是其他批次。已經有結果的考題不會重跑，這是為了避免跑很多次再挑最好的。

| 結果 | 位置 |
|---|---|
| 雙方比較 | [eval/comparison.md](../eval/comparison.md) |
| 每根煙囪的細節 | [第一批](../eval/results.md)、[第二批](../eval/v2/results.md)、[第三批](../eval/v3/results.md)、[第四批](../eval/v4/results.md) |
| 原始輸出 | 各批的 `runs/`（Santa's Forks）和 `self_check/`（對手） |

目前的版本考了第三、四批。第四批是真實資料：Santa's Forks 指出 4 題陷阱中的 4 題，對手 3 題；第三批是 5 比 4。雙方都沒有誤報。每批都只差一題，可能是運氣。36 題中有 27 題是我們自己造的資料；第四批的資料很有名，Gemini 可能看過，這對對手比較有利。

## 8. 已知限制

- **答案一致不代表正確**，煤炭也不代表錯誤。它只是指出答案取決於哪個選擇。
- **Archil 偶爾斷線**：第三批測試時連續斷線過一陣子，原因不明。現在短暫斷線會自動重試；斷太久才會出現提示，完成的部分會保留，再按一次就好。錄影請用存好的 demo。
- **Gemini 有時會換掉數字的種類**：請它控制變數時，相關係數偶爾會變成斜率，存好的 127 根煙囪中有 7 根是這樣。現在每支程式都要在 `result.json` 寫明 `metric_kind`，種類不對會請 Gemini 重寫一次；還是不對就保留結果，畫面標示「A different measure」，也不比較數字大小。禮物和煤炭只看方向和顯著性，不受影響。
- **沒辦法用 Archil 的 CLI 刪除 branch 和 checkpoint**：每次新的執行都會留下一些，所以不要大量重跑。重跑同一題會沿用已有的。
- **判定規則簡單**：p = 0.049 和 0.051 會被當成不同的答案。
- **AI 寫的程式可能有錯**：每根煙囪都能展開看完整程式。

**費用和方案**

- 看 demo、Preview the wait、單元測試和重新計分都不會呼叫 API。
- Gemini 用免費方案，有使用額度，忙碌時一次可能要等好幾分鐘。
- 新的執行會用到 Archil 的儲存和 `exec`。費用依你的 Archil 方案而定，請看 Archil 網站。
