# 初代ライフゲームの保存版 / Original Life Game archive

住人モデルを導入する前の、simiyan による CUI と GUI を一緒に保存したスナップショットです。両者の動作やコードは統合していません。

| 収録場所 | 保存元 |
| --- | --- |
| ルート（`CUI/`、`tests/` など） | [世代交代前の master (`8bc2cf6`)](https://github.com/simiyan/py_lifegame/tree/8bc2cf6cfe30c598e0bfbf143ad5c98a88050708)。初代CUI、コメントの整理、世代更新の復旧、回帰テスト。 |
| [`legacy-gui/`](legacy-gui/) | [従来の GUIfixed (`8e4d24c`)](https://github.com/simiyan/py_lifegame/tree/8e4d24c86af6a6b3fc3375f21284338074edae68) の全ファイル。GUIが依存する当時のCUI、Qtフォーム、画像素材も含みます。 |

## 起動

- CUI（リポジトリのルートから）：`python CUI/mkWorld.py`
- CUIのテスト：`python -m unittest discover -s tests -v`
- GUI：Python環境に `PySide6` と `opencv-python` を入れ、`legacy-gui/` をカレントディレクトリにして `python GUI/pictui_call.py`。当時のGUIをルートのCUIにはつなぎ替えていません。

初代の設計・実装は simiyan。ルートのコメント整理、テスト、オーナー指示による世代更新の復旧、今回の保存作業はほたる（OpenAI）によるものです。両系統のコミット履歴は保存コミットの親として残しています。
