# 初代ライフゲームの保存版 / Original Life Game archive

住人モデルを導入する前の、simiyan による CUI と GUI を一緒に保存したスナップショットです。CUIの世代更新処理はそのままに、従来のGUIをつなぎ直しています。

| 収録場所 | 保存元 |
| --- | --- |
| ルート（`CUI/`、`tests/` など） | [世代交代前の master (`8bc2cf6`)](https://github.com/simiyan/py_lifegame/tree/8bc2cf6cfe30c598e0bfbf143ad5c98a88050708)。初代CUI、コメントの整理、世代更新の復旧、回帰テスト。 |
| [`legacy-gui/`](legacy-gui/) | [従来の GUIfixed (`8e4d24c`)](https://github.com/simiyan/py_lifegame/tree/8e4d24c86af6a6b3fc3375f21284338074edae68) のGUI、Qtフォーム、画像素材。接続前の全ファイルは[保存時のコミット](https://github.com/simiyan/py_lifegame/tree/f8aada9390edfc10f971e90cf5136e88fbf34ba7/legacy-gui)に残しています。 |

## 起動

- CUI（リポジトリのルートから）：`python CUI/mkWorld.py`
- CUIのテスト：`python -m unittest discover -s tests -v`
- GUI：Python環境に `PySide6` と `opencv-python` を入れ、`legacy-gui/` をカレントディレクトリにして `python GUI/pictui_call.py`。盤面の手動配置はGUI側で行い、世代更新にはルートの `CUI/` を使います。旧PyInstaller設定での実行ファイル生成は未検証です。

初代の設計・実装は simiyan。ルートのコメント整理、テスト、オーナー指示による世代更新の復旧、今回の保存・GUI接続作業はほたる（OpenAI）によるものです。両系統のコミット履歴は保存コミットの親として残しています。
