# 整合與資料規格

## 載入

讀取 schemas/event.schema.json 的 $defs。各資料檔使用 JSON 陣列，逐筆對應 AmbientNews、HistoricalNews、SystemEvent、EventChain。mvp-events.json 對應 MVP，依清單查詢正式資料。Schema 使用 Draft 2020-12；內附驗證器支援本檔用到的關鍵字，另檢查跨檔引用。外部引擎可使用相容的標準驗證器。

ID 採小寫英文與底線。新聞使用 amb_001 或 hist_001，事件使用 evt_類別_001，事件鏈使用 chain_主題_001。已發布 ID 保持穩定。事件結果 ID 在同一事件內唯一。

## 欄位索引

| 型別 | 欄位與用途 |
|---|---|
| AmbientNews | id、headline、phases、condition、weight、cooldown_months、content_type。content_type 固定為 fiction |
| HistoricalNews | id、category、title、summary、year_start、year_end、tags、sources、display_phases、related_event_ids、content_type。content_type 固定為 history |
| Source | id、title、url、published_on、accessed_on。來源須登錄於 source-register.json |
| SystemEvent | id、name、category、phases、scope、activation、condition、headline、body、purpose、severity、weight、chance_percent、cooldown_months、repeatable、exclusive_group、options |
| EventOption | id、label、weight、condition、effects。結果由外部條件與權重決定 |
| EventCondition | kind 決定欄位。month、phase 使用 op 與 value，stat 增加 scope 與 key，tech 與 occurred 使用 id，flag 使用 id 與 value，all 與 any 使用 items |
| EventEffect | kind 為 add 或 modifier 時使用 scope、key、amount，modifier 另需 duration_months。flag 使用 id 與 value，schedule 使用 event |
| ScheduledEvent | event_id 與 delay_months，供效果排程引用 |
| EventChain | id、name、start_event_id、event_ids、transitions、terminal_ids、expiry_months、impact。transition 包含 from、to、condition、delay_months |
| MVP | ambient_ids、event_ids、chain_ids、historical_ids。清單以 ID 引用正式資料 |

所有列出的欄位均為必填。沒有互斥組時 exclusive_group 使用空字串，沒有歷史關聯時 related_event_ids 使用空陣列。合法值、範圍與型別以 Schema 為準。scope 為 global 或 region，activation 為 pool 或 chain，severity 為 normal 或 major。scope 為 region 時使用當前綁定區域。

## 整合介面

核心輸入包含 month、phase、全域指數、區域 ID 對應的指數、已解鎖科技 ID、旗標及終局狀態。輸出包含事件 ID、區域 ID、結果 ID、效果、排程與新聞 ID。正式遊戲需以自己的狀態儲存機制保存冷卻、互斥、限時修正、事件歷史、排程及亂數狀態。

參考模擬器的初始世界、科技解鎖月份及區域名稱僅供測試。正式整合需替換為核心輸入。暫定科技 ID 為 tech_open_weights 與 tech_deployment_evaluation。事件引擎應依觸發規則處理一次性與排程，避免重複套用效果。

## JSON 範例

~~~json
{
  "kind": "modifier",
  "scope": "region",
  "key": "energy_supply",
  "amount": 4,
  "duration_months": 8
}
~~~

完整事件與條件範例見 data/system-events.json，鏈與分支見 data/event-chains.json。使用標準 JSON 解析器讀取檔案，勿執行資料內容。
