# 專案進度

## 已完成

- 01 規格、README、觸發架構與驗證工具
- 02 虛構背景新聞 30 則，amb_001–amb_030
- 03–04 歷史素材 30 則，hist_001–hist_030，來源登錄完成
- 05–07 六類系統事件各六件
- 08 六條事件鏈，包含條件分支與終點
- 09 MVP、參考模擬與單元測試
- 10 週更、研究與續作 Prompt、整合及交接文件

## 驗證

執行 python3 scripts/validate_data.py 與 python3 -m unittest discover -s tests -v。執行 python3 scripts/balance_report.py --runs 100 --seed 0 檢查平衡。

## 下一步

整合核心模組時確認暫定指數、區域與科技 ID，使用核心成長模型重新平衡。每週依 prompts/weekly-news-update.md 蒐集候選，人工審查後更新資料庫。

## 中斷續作

先核對實際檔案、Git 紀錄與驗證結果。若批次未完成，依 prompts/resume-project.md 繼續。GitHub 發布狀態以遠端提交紀錄為準。
