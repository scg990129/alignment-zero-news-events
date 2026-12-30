# 每週新聞更新 Prompt

你正在維護 Alignment Zero 新聞事件模組。請先閱讀 README.md、AGENTS.md、PROJECT_STATUS.md、現有資料與 research/source-register.json。

以執行當日為基準，搜尋往前七天的公開 AI 新聞。涵蓋晶片與算力、能源、AI 產業、勞動、資訊生態與全球治理。優先查閱原始公告、政府、國際組織與研究機構。核對發布日期、事件發生日期、原始網址及查閱日期。同一事件的多篇報導合併，並與既有資料比對。

產出 3–5 則候選素材。可靠消息不足時減少數量，沒有合適消息時記錄空清單。不要將預測寫成已發生的事。無法查閱來源時標記待查，勿納入已查證候選。每則記錄以下欄位

- id：當週穩定識別碼，例如 week_20261230_001
- fact：自行撰寫的已查證事實摘要
- event_date、published_on、accessed_on：ISO 日期，未知的事件日期使用 null
- sources：包含 title 與 https url 的清單
- category：六類事件之一
- fiction：明確標記為虛構的遊戲情境與繁中標題
- suggested_phase：1 至 4
- related_ids：現有相關事件 ID 清單
- recommendation：新增背景新聞、調整事件或暫不採用的建議與理由
- review_status：pending

將結果存成 research/weekly/YYYY-MM-DD.json，內容為含 week_start、week_end、candidates 的物件。若同日檔案已存在，先讀取並去重，保留既有人工審查紀錄。更新來源登錄與進度文件，執行資料驗證。不要自動修改正式事件庫、數值或發布候選。回報新增候選、來源與待審事項。

Token 不足時，每完成一則就保存合法 JSON 和進度。續作前先讀取已保存的候選，從未完成項目繼續。
