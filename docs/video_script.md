# Santa's Forks: video script

Target length: about 2 minutes 35 seconds. Say the English aloud; the Chinese is for you.

## 錄影前準備

1. 在 PowerShell 執行 `cd D:\santas-forks; .venv\Scripts\streamlit run app.py`，打開 http://localhost:8501
2. 瀏覽器按 F11 全螢幕，視窗至少 1440 像素寬，確認四個煙囪排成一列
3. 錄影時只點左邊存好的結果，**不要按 Scout 或 Send**，Gemini 塞車會卡住
   想錄 Santa 卡在煙囪的等待動畫，就在存好的結果頁按左邊的 **Preview the wait**（約 20 秒，不會呼叫 Gemini；畫面會標明是加速預覽，請保留這行）
4. 不要錄到 `.env`、終端機或 API key 的頁面
5. 先練一次計時，超過 3 分鐘就刪掉標了「可刪」的句子

## 1. The problem (0:00–0:22)

**畫面：** 先停在「Do graduates of private nonprofit colleges…」頁面的最上方，滑鼠不動。

> Ask an AI to analyze your data, and it gives you one confident answer. What it doesn't show you are the choices it made on the way. Drop the outliers? Fill in missing values? Compare only similar things? One of those choices can change the answer, and you'd never know.

中文：請 AI 分析資料，它會給你一個很有自信的答案，卻不會告訴你中間做了哪些選擇。離群值要不要刪？缺值要不要補？要不要只拿條件相近的來比？其中一個選擇就可能改變答案，而你不會知道。

## 2. The idea (0:22–0:45)

**畫面：** 說「This is Santa's Forks」時按 **↻ Replay**，讓雪橇飛過、禮物和煤炭從火爐出來（約 7 秒）。說到 coal 時指冒煙的火爐。

> This is Santa's Forks. Santa is the analyst, and every choice is a chimney. He goes down all of them. If a chimney gives the same answer as the main one, you get a gift. If the answer changes, you get a lump of coal. And coal is what you should check.

中文：這是 Santa's Forks。聖誕老公公是分析師，每個選擇是一個煙囪，他每個都爬。答案跟主煙囪一樣，你會拿到禮物；答案變了，就拿到一塊煤炭。該檢查的就是煤炭。

## 3. A steady answer (0:45–1:08)

**畫面：** 點左邊的「Do graduates of more expensive colleges earn more?」，動畫會自動播放，說到 four gifts 時四個火爐都會有禮物。

> Here are over seventeen hundred US colleges, from the Department of Education. Do graduates of more expensive colleges earn more? Four chimneys, four gifts. They all say yes. That's a link, not proof that cost causes earnings. But at least it survived every choice we tried.

中文：這是美國教育部的資料，超過一千七百所大學。學費較貴的大學，畢業生賺得比較多嗎？四個煙囪、四份禮物，全都說是。這是關聯，不能證明學費造成高收入，但至少試過的每種選擇都沒有推翻它。

## 4. The coal (1:08–1:48)

**畫面：** 點左邊的「Do graduates of private nonprofit colleges…」。換頁時動畫會自動播放。說到 coal 時指冒煙的火爐，說到 chart 時往下捲到它下面的散布圖。

> So we kept exploring, and tried another question. Do private nonprofit graduates earn more than public ones? Compared directly, there's no clear difference. But here's the coal. Compare colleges at the same cost, and private graduates earn about seventeen thousand six hundred dollars less a year. You can see it in the chart: at the same price, the blue public colleges tend to sit higher. Same data, same question, a different answer.

中文：所以我們繼續探索，試了另一題：私立非營利大學的畢業生，賺得比公立多嗎？直接比，看不出明顯差別。但煤炭在這裡：拿花費相同的大學來比，私立畢業生一年大約少賺一萬七千六百美元。圖上看得出來，同樣的價格，藍色的公立大學多半比較高。同一份資料、同一個問題，答案卻不同。

## 5. Why Archil (1:48–2:20)

**畫面：** 往下捲到「Sleigh route」，滑鼠從 checkpoint 沿著虛線移到各個 branch。再點開「Files each branch added」。

> This is where Archil comes in. The rules find the risky choices, and Gemini picks the ones that matter most. We take one checkpoint of the disk, and every chimney becomes its own branch. Each branch runs its own code and keeps its own data, results, and chart. So the paths run side by side, and none of them can touch another.

中文：這就是 Archil 的用處。規則先找出有風險的選擇，Gemini 再挑最重要的幾個。我們替 disk 建一個 checkpoint，每個煙囪變成獨立的 branch，各自跑程式，保留自己的資料、結果和圖表。所以各條路線能同時進行，又互不干擾。

可刪：*So the paths run side by side, and none of them can touch another.*

## 6. Close (2:20–2:35)

**畫面：** 捲回最上方，停在「1 lump of coal worth checking」。

> Santa's Forks won't tell you which answer is right. It tells you where to look before you trust one. Check your coal. Merry Christmas!

中文：Santa's Forks 不會告訴你哪個答案才對，它告訴你相信答案之前該看哪裡。檢查你的煤炭，聖誕快樂！

## X post

Replace the two links, then post.

> Your AI's answer may hinge on a choice it never showed you.
>
> Santa's Forks 🎅 sends your question down every chimney, each one its own @archildata branch. Same answer? 🎁 Changed? 🪨
>
> Video: LINK
> Code: LINK
> #ArchilHolidayHack
