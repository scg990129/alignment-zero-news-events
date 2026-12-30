# Alignment Zero：失控奇點 — 新聞與事件模組

這是全球 AI 危機策略模擬遊戲的獨立新聞與事件資料模組。遊戲共 120 個月，事件以產業、制度與社會的外部變化呈現。第一版不預設玩家身分，事件分支由世界狀態及固定種子決定。

## 內容

| 資料 | 數量 | 用途 |
|---|---:|---|
| 虛構背景新聞 | 30 | 無數值效果的跑馬燈 |
| 科技歷史素材 | 30 | 附來源的歷史專欄與回顧 |
| 系統事件 | 36 | 六類事件，含數值效果 |
| 事件鏈 | 6 | 每條四個節點，依條件選擇分支 |
| MVP | 10／12／2 | 背景新聞、系統事件、完整事件鏈的 ID 清單 |

歷史素材涵蓋電腦、互聯網、AI、知識庫與科技熱潮。BitTorrent 歸入內容分發史。電腦病毒史與密碼安全史不列入本版。史實與虛構內容分開保存，歷史素材不影響遊戲數值。

## 快速開始

需要 Python 3.9 或更新版本，驗證與模擬只使用標準函式庫。在儲存庫根目錄執行

~~~sh
python3 scripts/validate_data.py
python3 -m unittest discover -s tests -v
python3 scripts/simulate_events.py --seed 42 --months 120
python3 scripts/simulate_events.py --seed 42 --mvp
~~~

模擬輸出為 JSON，包含事件紀錄、新聞與歷史素材顯示紀錄、最終數值和未完成排程。模擬器使用示範世界狀態，可供資料驗證與平衡測試，正式遊戲應接入核心世界狀態。

## 導覽

- [系統設計](docs/event-system-design.md) 與 [觸發規則](docs/event-trigger-rules.md)
- [資料規格](schemas/event.schema.json) 與 [整合指南](docs/integration-guide.md)
- [歷史素材指南](docs/historical-news-guide.md)
- [資料庫](data/) 與 [來源登錄](research/source-register.json)
- [測試案例](tests/validation-cases.md) 與 [模擬計畫](tests/simulation-plan.md)
- [每週更新 Prompt](prompts/weekly-news-update.md)、[歷史研究 Prompt](prompts/historical-research.md)、[續作 Prompt](prompts/resume-project.md)
- [交接文件](docs/handoff.md) 與 [專案進度](PROJECT_STATUS.md)

## 使用方式

正式資料以 data 中各 JSON 陣列為準。MVP 檔案僅列出選用的 ID，載入時依 ID 從正式資料庫組合。每週研究先寫入 research/weekly，經人工審查後才更新遊戲資料。

所有數值與科技 ID 都是暫定值。核心玩法、數值模型、完整科技樹、世界地圖及正式引擎由其他模組提供。公開儲存庫未附開源授權條款，第三方來源的權利仍歸各權利人所有。
