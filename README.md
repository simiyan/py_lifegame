# py_lifegame

Conwayのライフゲームを、盤面の模様だけでなく「誰が生まれ、なぜいなくなったか」を観察する箱庭として実装する。マスは住所で、1のときだけ住人がいる。生存中は同じ住人、0になったら盤面から消え、同じ場所に次に生まれるのは別の住人。

## 起動

Python 3.10 以降。端末版は標準ライブラリだけで動く。

```sh
python CUI/mkWorld.py --width 5 --height 5 --pattern blinker --steps 2 --interval 0 --show-survivors
```

GUI：

```sh
python -m pip install -r requirements-gui.txt
python -m GUI.pictui_call
```

開始前はセルをクリックして初期配置を編集できる。「初期配置」でランダム／ブリンカーを選択し、開始後は住人の名前・誕生世代をセルにカーソルを置いて確認できる。世代ごとの誕生と死亡理由はログに表示する。停止ボタンで一時停止・再開、リセットで初期配置に戻す。画像とリセット時に書き出す動画は `my_life_diary/` の実行ごとのフォルダーに保存する。

## 構成

- `lifegame/residents.py`：住人と次状態のルール。
- `lifegame/world.py`：生きている住人のみを保持する盤面、同時世代更新、初期配置、イベント。CUIとGUIの両方が同じ `World` を使用する。
- `CUI/mkWorld.py` / `GUI/pictui_call.py`：同じ盤面を端末／Qtで表示し、それぞれの操作を受け付ける。GUI側でルールを再実装しない。

```sh
python -m unittest discover -s tests -v
```

GUI依存がない場合はGUIテストだけスキップされる。ブリンカーは2世代で同じ形に戻るが、端の住人は別名になる。三すくみや住人ごとの物語の追加は今後の案。

## 変更の由来

元の端末版と構想は [masterの旧README](https://github.com/simiyan/py_lifegame/blob/f6cb1eae97107dd7c018278a6dfef69ff7713beb/README.md)、元のQt画面と素材は [GUIfixedの履歴](https://github.com/simiyan/py_lifegame/tree/8e4d24c86af6a6b3fc3375f21284338074edae68) にある。このブランチでの住人モデル・共通化・テスト・起動案内は、ユーザーの設計方針に沿って OpenAI のアシスタント「ほたる」が実装した。統合コミットのメッセージにもその旨を記載している。
