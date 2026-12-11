# 今日新知 Today's News

每天一則國際新聞英文閱讀頁，對象是小六到國二學生。

- 小六版：CEFR A2–B1（KET–PET）
- 國二版：CEFR B1–B2（PET–FCE）
- 進階版：CEFR B2–C1（FCE–CAE）
- 每期頁面放在 `issues/YYYY-MM-DD.html`，目錄在 `issues.json`，首頁 `index.html` 會自動列出最新一期和過去各期。
- 每天早上由 Claude 排程自動產生並上傳。
- 點字翻譯：打開「中文註解」後，點任何英文字除了發音，還會跳出中文意思。字典在 `dict/`，由 [ECDICT](https://github.com/skywind3000/ECDICT)（MIT 授權）以 `tools/build_dict.py` 轉成繁體中文；人名、地名、縮寫等另外寫在 `dict/extra.json`。新一期上線前執行 `node tools/dict_missing.js issues/YYYY-MM-DD.html`，把列出的字補進 `dict/extra.json`。
