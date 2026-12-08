# Santa's Forks: video script

Target length: about 2 minutes 40 seconds. Say the English aloud; the Chinese is for you.

## 錄影前準備

1. 在 PowerShell 執行 `cd D:\santas-forks; .venv\Scripts\streamlit run app.py`，打開 http://localhost:8501
2. 瀏覽器按 F11 全螢幕，視窗至少 1440 像素寬，確認三個煙囪排成一列
3. 錄影時只點左邊存好的結果，**不要按 Scout 或 Send**，Gemini 塞車會卡住
   想錄 Santa 卡在煙囪的等待動畫，就在存好的結果頁按左邊的 **Preview the wait**（約 20 秒，不會呼叫 Gemini；畫面會標明是加速預覽，請保留這行）
4. 不要錄到 `.env`、終端機或 API key 的頁面
5. 先練一次計時，超過 3 分鐘就刪掉標了「可刪」的句子

## 1. The problem (0:00–0:24)

**畫面：** 停在第一個結果（足球紅牌）最上方，滑鼠不動。

> Twenty-nine research teams got the same soccer data and the same question. Are referees more likely to give red cards to dark-skinned players? Twenty teams found a link. Nine found no clear one. Same data. So when an AI gives you one confident answer, which team did you get?

中文：29 組研究團隊拿到同一份足球資料、同一個問題：裁判是不是比較容易給深膚色球員紅牌？20 組說有關聯，9 組說看不出來。資料一樣。所以當 AI 給你一個很有自信的答案，你拿到的是哪一組的？

## 2. The idea (0:24–0:48)

**畫面：** 說「This is Santa's Forks」時按 **↻ Replay**（約 7 秒）。說到 coal 時指冒煙的火爐。

> This is Santa's Forks. Santa is the analyst, and every choice in the analysis is a chimney. He goes down all of them. Same answer as the main one? You get a gift. If the answer changes, you get a lump of coal.

中文：這是 Santa's Forks。聖誕老公公是分析師，分析中的每個選擇是一個煙囪，他每個都爬。答案跟主煙囪一樣就拿到禮物，答案變了就拿到煤炭。

## 3. The red cards (0:48–1:25)

**畫面：** 往下捲到三個煙囪的數字，依序指 Main、Control for position、Control for league。

> Here's that soccer data. The main chimney says yes, there's a link. Compare players in the same position: still yes. But compare within the same league, and the link is no longer clear. Coal. One choice, and you've moved from the twenty teams to the nine. So we looked closer. Count the games each player played too, and the link comes back. The coal wasn't the answer. It told us where to look.

中文：這就是那份資料。主煙囪說有關聯。比同位置的球員，還是有。但比同一個聯賽的，關聯就不明顯了，拿到煤炭。只差一個選擇，就從 20 組那邊跑到 9 組那邊。所以我們再看仔細：把出賽場數也算進去，關聯又回來了。煤炭不是答案，它告訴我們該看哪裡。

## 4. Why Archil (1:25–1:53)

**畫面：** 往下捲到「Sleigh route」，滑鼠從 checkpoint 沿著虛線移到各個 branch。再點開「Files each branch added」。

> This is where Archil comes in. We take one checkpoint of the disk, and every extra chimney becomes its own branch. Each branch runs its own code and keeps its own results and chart. So the paths run side by side, and none of them can touch another.

中文：這就是 Archil 的用處。我們替 disk 建一個 checkpoint，其他每個煙囪各是一個 branch，各自跑程式，保留自己的結果和圖表。各條路線同時進行，互不干擾。

## 5. Does it work? (1:53–2:25)

**畫面：** 切到 GitHub README 的「Does it work?」表格，指 Batch 2 的 5 of 6 和 2 of 6。

> Does it work? We hid six traps in new test data, and froze the rules first. Santa's Forks warned about the right choice in five of six, with no false alarms. The same AI, checking its own work, warned about two. To be fair, it got three more right. It just didn't warn you that the answer hung on a choice.

中文：有用嗎？我們先定好規則，在新的考題裡藏了 6 個陷阱。Santa's Forks 有 5 個指出了正確的選擇，沒有誤報。同一個 AI 自我檢查，只警告了 2 個。公平地說，它另外 3 題也答對，只是沒警告你答案取決於某個選擇。

可刪：*and froze the rules first*

## 6. Close (2:25–2:38)

**畫面：** 回到第一個結果最上方，停在「1 lump of coal worth checking」。

> Santa's Forks won't tell you which answer is right. It tells you where to look before you trust one. Check your coal. Merry Christmas!

中文：Santa's Forks 不會告訴你哪個答案才對，它告訴你相信答案之前該看哪裡。檢查你的煤炭，聖誕快樂！

## X post

Replace the two links, then post.

> 29 research teams got the same data. 20 said yes, 9 said unclear. Which one is your AI?
>
> Santa's Forks 🎅 sends your question down every chimney, each its own @archildata branch. Same answer? 🎁 Changed? 🪨
>
> Video: LINK
> Code: LINK
> #ArchilHolidayHack
