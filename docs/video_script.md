# Santa's Forks: video script

Target length: about 2 minutes 55 seconds. Say the English aloud; the Chinese is for you.

## 自動版

`scripts/make_video.py` 會用錄影模式照這份腳本操作 app，錄下真實畫面，配上 `scripts/make_voiceover.py` 做的 Gemini 旁白，輸出 `video/santas_forks_demo.mp4` 和英文字幕 `.srt`。第 7 段的表格是 README 用 GitHub 排版後的畫面。需要 Playwright、Microsoft Edge、ffmpeg 和 gh；影片和音檔不進 git。改了腳本台詞，就先重做旁白，再重做影片。

## 錄影前準備

1. 在 PowerShell 執行下面兩行，打開 http://localhost:8501。第一行是錄影模式：只顯示 8 個存好的 demo，而且 Scout、Send、Dig deeper 都按不下去，不會誤觸

   ```powershell
   $env:DEMO_ONLY = "1"
   cd D:\santas-forks; .venv\Scripts\streamlit run app.py
   ```

   錄完要恢復平常模式，先執行 `Remove-Item Env:DEMO_ONLY` 再重開
2. 瀏覽器按 F11 全螢幕，用 1920×1080 錄，每一章剛好約一個畫面
3. 換章節時**點上方的章節列**（1. The wish … 7. Santa's report），畫面會直接跳到那一章，不用慢慢捲。房貸 demo 只有 6 章，因為沒有往下挖
   想錄 Santa 卡在煙囪的等待動畫，就按左邊「🔧 Tools」下的 **Preview the wait**（約 20 秒，不會呼叫 Gemini；畫面會標明是加速預覽，請保留這行）
4. 不要錄到 `.env`、終端機或 API key 的頁面
5. 先練一次計時，超過 3 分鐘就刪掉標了「可刪」的句子

## 1. The problem (0:00–0:21)

**畫面：** 第 1 章「🎅 The wish」，停在左邊「⭐ Start here」的足球紅牌（打開就是它）最上方。說到 twenty 和 nine 時，指問題卡片最後一行「20 found a link; 9 found no clear one」。

> Twenty-nine research teams got the same soccer data and the same question. Are referees more likely to give red cards to dark-skinned players? Twenty teams found a link. Nine found no clear one. Same data. So when an AI gives you one confident answer, which team did you get?

中文：29 組研究團隊拿到同一份足球資料、同一個問題：裁判是不是比較容易給深膚色球員紅牌？20 組說有關聯，9 組說看不出來。資料一樣。所以當 AI 給你一個很有自信的答案，你拿到的是哪一組的？

## 2. The first chimney and the rooftops (0:21–0:45)

**畫面：** 點第 2 章「🏠 The first chimney」，指 +0.243。說到「from the roof」時點第 3 章「🔭 Scouting the rooftops」，再指「✨ AI-proposed」標籤。

> This is Santa's Forks. Santa is the analyst, and every choice in the analysis is a chimney. The first one says yes, there's a link. A quick answer would stop here. But from the roof, Santa spots eight more choices a careful analyst could make. Two of them were the AI's own idea.

中文：這是 Santa's Forks。聖誕老公公是分析師，分析中的每個選擇是一根煙囪。第一根說：有關聯。只想快點要答案的人會停在這裡。但從屋頂上，聖誕老公公看到另外 8 個謹慎的分析師也可能做的選擇，其中 2 個是 AI 自己提議的。

## 3. Down the chimneys (0:45–1:08)

**畫面：** 點第 4 章「🎁 Down the chimneys」，馬上按 **↻ Replay**（約 7 秒）。接著依序指 Control for position、Control for physical traits、Control for league。

> So he goes down. Same answer as the first one? You get a gift. If it changes, you get a lump of coal. Compare players in the same position: still yes. Body size, the AI's idea: still yes. But compare within the same league, and the link is no longer clear. Coal.

中文：所以他爬下去。答案跟第一根一樣就拿到禮物，變了就拿到煤炭。比同位置的球員，還是有關聯。AI 提議的體型，還是有。但比同一個聯賽的，關聯就不明顯了。煤炭。

## 4. Dig deeper (1:08–1:30)

**畫面：** 點第 5 章「⛏ Digging deeper」，按這一區的 **↻ Replay**。說到 gift 時指最右邊的禮物。

> So we dig deeper. Santa starts from the coal, and tries one more choice on top of it. Position? Still coal. Counting every card? Still coal. Count the games each player played, and the link comes back. So the coal wasn't the answer. It told us where to look.

中文：所以我們往下挖。聖誕老公公從煤炭出發，再加一個選擇。加位置？還是煤炭。算紅牌張數？還是煤炭。把出賽場數算進去，關聯又回來了。所以煤炭不是答案，它告訴我們該看哪裡。

## 5. Why Archil (1:30–1:53)

**畫面：** 點第 6 章「🛷 The sleigh route」，滑鼠從 checkpoint 沿著虛線移到各個 branch，再移到 Control for league 底下的三個分支。

> This is where Archil comes in. We take one checkpoint of the disk, and every extra chimney becomes its own branch, with its own code and results. The paths run side by side, and none can touch another. And when you dig, that branch grows branches of its own, inheriting everything above it.

中文：這就是 Archil 的用處。我們替 disk 建一個 checkpoint，其他每個煙囪各是一個 branch，有自己的程式和結果。各條路線同時進行，互不干擾。往下挖的時候，那個 branch 會再長出自己的 branch，繼承上面的一切。

可刪：*with its own code and results*

## 6. When an answer holds (1:53–2:10)

**畫面：** 點左邊「📚 More stories」的 **Mortgages: income and denials**，停在第 1 章，指最後一行「18.6% … were denied, against 4.7%」。說到 five gifts 時點第 4 章「🎁 Down the chimneys」，再指 Control for debt_to_income 的 -0.00121（第一根是 -0.00507）。

> It also shows you when an answer holds. Do mortgage applicants with higher incomes get denied less often? Five other choices, five gifts. Controlling for debt-to-income shrinks the number to about a quarter, but the direction stays.

中文：答案站得住腳的時候，它也會告訴你。收入較高的房貸申請人，比較少被拒絕嗎？另外 5 個選擇，5 個禮物。控制負債收入比之後，數字縮到約四分之一，但方向不變。

注意：不要說「收入的效果其實是負債比」，這份資料證明不了。這個 demo 只有 6 章：第 5 章是 The sleigh route，第 6 章是 Santa's report。

## 7. Does it work? (2:10–2:39)

**畫面：** 切到 GitHub README 的「Does it work?」表格，指 Batch 4、3、2 的第一欄。

> Does it work? Our last three test batches had fifteen traps, four of them in real, published data, and we froze the rules before running. Santa's Forks warned about the right choice in fourteen, with no false alarms. The same AI, checking its own work, warned about nine. To be fair, it got four more right. It just didn't warn you that the answer hung on a choice.

中文：有用嗎？最近三批測試共有 15 個陷阱，其中 4 個在真實、已發表的資料裡，而且規則在開跑前就定好了。Santa's Forks 有 14 個指出了正確的選擇，沒有誤報。同一個 AI 自我檢查，警告了 9 個。公平地說，它另外 4 題也答對，只是沒警告你答案取決於某個選擇。

可刪：*and we froze the rules before running*

注意：最新兩批都只差一題（4 比 3、5 比 4），不要說成「遠勝」。第四批資料很有名，Gemini 可能看過。

## 8. Close (2:39–2:55)

**畫面：** 回到 app，點左邊「⭐ Start here」的 **Red cards: yes or no**，再點第 7 章「🎄 Santa's report」，停在粗體的那一句總結。說到 as a report 時按 **⬇ Download report (.md)**。

> Santa's Forks won't tell you which answer is right. It tells you where to look before you trust one, and hands you the whole route as a report. Check your coal. Merry Christmas!

中文：Santa's Forks 不會告訴你哪個答案才對，它告訴你相信答案之前該看哪裡，再把整趟路線整理成一份報告給你。檢查你的煤炭，聖誕快樂！

## X post

Replace the two links and @TEAMMATE, then post. It fits X's 280 characters with a handle of up to 15.

> 29 research teams got the same data. 20 found a link, 9 didn't. Which one is your AI?
>
> Santa's Forks 🎅 tries each choice on its own @archildata branch. Same answer 🎁 Changed 🪨
>
> Video: https://youtu.be/7_JWNyqUn6I
> Code: https://github.com/Jason930930/santas-forks
> @TEAMMATE #ArchilHolidayHack

## YouTube description

Paste as is. The long version is about 400 words (2,172 characters); for a 1,000-character limit use the short version below. The chapter times fit the versions with the opening animation (v2, v3).

> Santa's Forks 🎅 — check where an AI's data analysis could have gone another way.
>
> When you ask an AI to analyze a dataset, it quietly makes choices: which rows to keep, which variables to control for, how to measure the outcome. Each choice can change the answer, and you usually see only one path. Santa's Forks runs the first analysis, then lists the other reasonable choices a careful analyst could make and tries each one on its own branch. Same answer: a gift 🎁. Changed answer: a lump of coal 🪨. Coal is not the right answer; it tells you where to look before you trust one.
>
> How it works: every extra choice runs in its own copy-on-write branch of an @archildata disk, with its own code and results, so paths run side by side without touching each other. Digging deeper grows branches from a branch.
>
> The example: this is a demo of analysis methods. It draws no conclusions about referees or players. In "Many Analysts, One Data Set", 29 research teams got the same soccer data and the same question, about red cards and players' skin tone ratings. 20 found a link and 9 found no clear one. Santa's Forks shows how one analysis choice (comparing within the same league) is enough to move between those two answers, and one more brings the link back.
>
> In our tests: across 15 planted traps, four in real published data, with rules fixed before running, Santa's Forks warned about the deciding choice in 14 with no false alarms. The same AI checking its own work warned about 9.
>
> 0:00 The wish
> 0:24 The first chimney
> 0:48 Down the chimneys
> 1:11 Digging deeper
> 1:33 Why Archil
> 1:54 When an answer holds
> 2:11 Does it work?
> 2:38 Santa's report
>
> Code: https://github.com/Jason930930/santas-forks
>
> Data and source:
> Silberzahn, R., Uhlmann, E. L., Martin, D. P., et al. (2018). Many Analysts, One Data Set: Making Transparent How Variations in Analytic Choices Affect Results. Advances in Methods and Practices in Psychological Science, 1(3), 337–356. https://doi.org/10.1177/2515245917747646 (data CC0, https://osf.io/gvm2z/)
> Mortgage example: HMDA 2025 public data, CFPB.
>
> Narration: Gemini TTS. Opening and closing animation generated with Google Flow. The app screens are real recordings.
>
> #ArchilHolidayHack

### Short version (875 characters, under 1,000)

> Santa's Forks 🎅 checks where an AI's data analysis could have gone another way. It runs the first analysis, then tries each other reasonable choice on its own @archildata branch. Same answer: a gift 🎁. Changed: coal 🪨, a place to look before you trust the answer.
>
> The red-card example is a demo of analysis methods, not a claim about referees. In "Many Analysts, One Data Set", 29 teams got the same data and question; 20 found a link, 9 did not.
>
> 0:00 The wish
> 0:24 The first chimney
> 0:48 Down the chimneys
> 1:11 Digging deeper
> 1:33 Why Archil
> 1:54 When an answer holds
> 2:11 Does it work?
> 2:38 Santa's report
>
> Code: https://github.com/Jason930930/santas-forks
> Source: Silberzahn et al. (2018), Advances in Methods and Practices in Psychological Science 1(3), 337–356. https://doi.org/10.1177/2515245917747646
> Narration: Gemini TTS. Intro and outro: Google Flow. App screens are real recordings.
> #ArchilHolidayHack
