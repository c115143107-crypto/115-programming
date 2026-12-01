# 115-programming
The Codebase for  the course 115-1 computer programming

## MediaPipe example

在 `iem_python` 環境啟動 Jupyter Notebook，並執行 `mediapipe example/handcheck.ipynb` 中的 code cell：

```text
conda activate iem_python
jupyter notebook "mediapipe example/handcheck.ipynb"
```

請確認環境已安裝 OpenCV 與 MediaPipe，並在 Notebook 使用 `iem_python` kernel。此範例沒有自動化測試；可依序執行 OpenCV 攝影機與 MediaPipe 手部追蹤的 code cell，確認攝影機畫面與最多兩隻手的 landmark 編號會顯示，按 `q` 或關閉視窗即可結束。
