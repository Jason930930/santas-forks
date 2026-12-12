# Santa's Forks: video script

Target length: about 2 minutes 50 seconds. Say the English aloud; the Chinese is for you.

## 錄影前準備

1. 在 PowerShell 執行下面兩行，打開 http://localhost:8501。第一行是錄影模式：只顯示 8 個存好的 demo，而且 Scout、Send、Dig deeper 都按不下去，不會誤觸

   ```powershell
   $env:DEMO_ONLY = "1"
   cd D:\santas-forks; .venv\Scripts\streamlit run app.py
   ```

   錄完要恢復平常模式，先執行 `Remove-Item Env:DEMO_ONLY` 再重開
2. 瀏覽器按 F11 全螢幕，用 1920×1080 錄，每一章剛好約一個畫面
3. 換章節時**點上方的章節列**（1. The wish … 7. Santa's report），畫面會直接跳到那一章，不用慢慢捲
   想錄 Santa 卡在煙囪的等待動畫，就按左邊「🔧 Tools」下的 **Preview the wait**（約 20 秒，不會呼叫 Gemini；畫面會標明是加速預覽，請保留這行）
4. 不要錄到 `.env`、終端機或 API key 的頁面
5. 先練一次計時，超過 3 分鐘就刪掉標了「可刪」的句子

## 1. The problem (0:00–0:24)

**畫面：** 第 1 章「🎅 The wish」，停在左邊「⭐ Start here」的足球紅牌（打開就是它）最上方。說到 twenty 和 nine 時，指問題卡片最後一行「20 found a link; 9 found no clear one」。

> Twenty-nine research teams got the same soccer data and the same question. Are referees more likely to give red cards to dark-skinned players? Twenty teams found a link. Nine found no clear one. Same data. So when an AI gives you one confident answer, which team did you get?

中文：29 組研究團隊拿到同一份足球資料、同一個問題：裁判是不是比較容易給深膚色球員紅牌？20 組說有關聯，9 組說看不出來。資料一樣。所以當 AI 給你一個很有自信的答案，你拿到的是哪一組的？

## 2. The first chimney and the rooftops (0:24–0:48)

**畫面：** 點第 2 章「🏠 The first chimney」，指 +0.243。說到「from the roof」時點第 3 章「🔭 Scouting the rooftops」，再指「✨ AI-proposed」標籤。

> This is Santa's Forks. Santa is the analyst, and every choice in the analysis is a chimney. The first one says yes, there's a link. A quick answer would stop here. But from the roof, Santa spots eight more choices a careful analyst could make. Two of them were the AI's own idea.

中文：這是 Santa's Forks。聖誕老公公是分析師，分析中的每個選擇是一根煙囪。第一根說：有關聯。只想快點要答案的人會停在這裡。但從屋頂上，聖誕老公公看到另外 8 個謹慎的分析師也可能做的選擇，其中 2 個是 AI 自己提議的。

## 3. Down the chimneys (0:48–1:10)

**畫面：** 點第 4 章「🎁 Down the chimneys」，馬上按 **↻ Replay**（約 7 秒）。接著依序指 Control for position、Control for physical traits、Control for league。

> So he goes down. Same answer as the first one? You get a gift. If it changes, you get a lump of coal. Compare players in the same position: still yes. Body size, the AI's idea: still yes. But compare within the same league, and the link is no longer clear. Coal.

中文：所以他爬下去。答案跟第一根一樣就拿到禮物，變了就拿到煤炭。比同位置的球員，還是有關聯。AI 提議的體型，還是有。但比同一個聯賽的，關聯就不明顯了。煤炭。

## 4. Dig deeper (1:10–1:34)

**畫面：** 點第 5 章「⛏ Digging deeper」，按這一區的 **↻ Replay**。說到 gift 時指最右邊的禮物。

> So we dig deeper. Santa starts from the coal, and tries one more choice on top of it. Position? Still coal. Counting every card? Still coal. Count the games each player played, and the link comes back. So the coal wasn't the answer. It told us where to look.

中文：所以我們往下挖。聖誕老公公從煤炭出發，再加一個選擇。加位置？還是煤炭。算紅牌張數？還是煤炭。把出賽場數算進去，關聯又回來了。所以煤炭不是答案，它告訴我們該看哪裡。

## 5. Why Archil (1:34–2:02)

**畫面：** 點第 6 章「🛷 The sleigh route」，滑鼠從 checkpoint 沿著虛線移到各個 branch，再移到 Control for league 底下的三個分支。

> This is where Archil comes in. We take one checkpoint of the disk, and every extra chimney becomes its own branch, with its own code and results. The paths run side by side, and none can touch another. And when you dig, that branch grows branches of its own, inheriting everything above it.

中文：這就是 Archil 的用處。我們替 disk 建一個 checkpoint，其他每個煙囪各是一個 branch，有自己的程式和結果。各條路線同時進行，互不干擾。往下挖的時候，那個 branch 會再長出自己的 branch，繼承上面的一切。

可刪：*with its own code and results*

## 6. Does it work? (2:02–2:36)

**畫面：** 切到 GitHub README 的「Does it work?」表格，指 Batch 4、3、2 的第一欄。

> Does it work? In our last three test batches, we hid fifteen traps, four of them in real, published data, and froze the rules first. Santa's Forks warned about the right choice in fourteen, with no false alarms. The same AI, checking its own work, warned about nine. To be fair, it got four more right. It just didn't warn you that the answer hung on a choice.

中文：有用嗎？最近三批測試，我們先定好規則，藏了 15 個陷阱，其中 4 個在真實、已發表的資料裡。Santa's Forks 有 14 個指出了正確的選擇，沒有誤報。同一個 AI 自我檢查，警告了 9 個。公平地說，它另外 4 題也答對，只是沒警告你答案取決於某個選擇。

可刪：*and froze the rules first*

注意：最新兩批都只差一題（4 比 3、5 比 4），不要說成「遠勝」。第四批資料很有名，Gemini 可能看過。

## 7. Close (2:36–2:50)

**畫面：** 回到 app，點第 7 章「🎄 Santa's report」，停在粗體的那一句總結。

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
