# 歷史素材研究 Prompt

先閱讀 README.md、AGENTS.md、docs/historical-news-guide.md 與現有歷史素材。選擇電腦、互聯網、AI、知識庫或科技熱潮的一個分類，每批新增五則有來源的繁體中文歷史摘要。

逐則核對年代、主張與公開來源。優先使用博物館、圖書館、大學及原始出版資料。區分內容分發服務、學術資料庫與協作百科。不同史料有差異時標記不確定性。電腦病毒史與密碼安全史不在本版研究範圍。

依 HistoricalNews Schema 填寫資料，為新來源建立穩定 ID，加入來源登錄。先檢查重複與 ID，再更新歷史資料。每批執行 python3 scripts/validate_data.py 及單元測試，更新 PROJECT_STATUS.md。若額度不足，保存已驗證批次並記下下一批。
