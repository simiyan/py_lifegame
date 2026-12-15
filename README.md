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

開始前はセルをクリックして初期配置を編集できる。ランダム／ブリンカー／グライダーを選んで「配置する」を押し、開始後は住人の名前・誕生世代をセルにカーソルを置いて確認できる。世代ごとの誕生と死亡理由はログに表示する。 生きている住人をクリックすると、その個体の生存・死亡理由を追跡欄に表示する。死亡すると追跡は終わり、同じマスに生まれた別の住人へは自動で移らない。 「観察日誌」は追跡開始後の記録だけを表示し、同じ結果が続くと世代範囲で1行にまとめる。死亡後も日誌は読める。別の住人を選ぶかリセットすると空になり、ファイルへの保存はしない。「一時停止」／「再開」で自動進行を操作する。追跡中の住人には盤面に枠が付き、ウィンドウを縮めても盤面をスクロールしながら右側の日誌を読める。一時停止中に「1世代進める」を押すと、自動進行を再開せず、盤面・観察日誌・画像記録を1世代分だけ更新する。リセットで盤面を空にして初期配置をやり直せる。画像とリセット時に書き出す動画は `my_life_diary/` の実行ごとのフォルダーに保存する。

グライダーは、盤面の端に達するまでは4世代で同じ形に戻り、右下へ1マスずつ進む。動くのは模様で、住人がマスを移動するわけではない。端末で4世代分を見るには次を実行する。

```sh
python CUI/mkWorld.py --width 8 --height 6 --pattern glider --steps 4 --interval 0
```

## 構成

- `lifegame/residents.py`：住人と次状態のルール。
- `lifegame/world.py`：生きている住人のみを保持する盤面、同時世代更新、初期配置、イベント。CUIとGUIの両方が同じ `World` を使用する。
- `CUI/mkWorld.py` / `GUI/pictui_call.py`：同じ盤面を端末／Qtで表示し、それぞれの操作を受け付ける。GUI側でルールを再実装しない。

```sh
python -m unittest discover -s tests -v
```

GUI依存がない場合はGUIテストだけスキップされる。現行版では初期盤面を第0世代とする。ブリンカーは2世代で同じ形に戻るが、端の住人は別名になる。三すくみや住人ごとの物語の追加は今後の案。

## 変更の由来

元の端末版と構想は [masterの旧README](https://github.com/simiyan/py_lifegame/blob/f6cb1eae97107dd7c018278a6dfef69ff7713beb/README.md)、元のQt画面と素材は [GUIfixedの履歴](https://github.com/simiyan/py_lifegame/tree/8e4d24c86af6a6b3fc3375f21284338074edae68) にある。現行版の住人モデル・共通化・テスト・起動案内は、ユーザーの設計方針に沿って OpenAI のアシスタント「ほたる」が実装した。統合コミットのメッセージにもその旨を記載している。

## 初代ライフゲームの履歴 / Original Life Game snapshots

いずれも住人モデル導入前の保存点です。リンクはブランチ名ではなく、当時のコミットに固定しています。

| 時代 | 保存点 | 内容 |
| --- | --- | --- |
| 分離時代（CUI・GUIが別ブランチ） | [CUI](https://github.com/simiyan/py_lifegame/tree/8bc2cf6cfe30c598e0bfbf143ad5c98a88050708) / [GUI](https://github.com/simiyan/py_lifegame/tree/8e4d24c86af6a6b3fc3375f21284338074edae68) | CUIは世代更新の修正と回帰テストを含む世代交代前の版。GUIは当時の `GUIfixed`。 |
| 合成時代（住人なし） | [CUI＋GUI](https://github.com/simiyan/py_lifegame/tree/fbd16a81bdf86273377a44a3555d19430dbb39a8) | 従来のGUIを修正済みのCUIにつなぎ、世代更新を共用。[起動方法と来歴](https://github.com/simiyan/py_lifegame/blob/fbd16a81bdf86273377a44a3555d19430dbb39a8/ARCHIVE.md)。 |

初代の設計・実装は simiyan。コメント整理、回帰テスト、オーナー指示による修正、GUI接続はほたる（OpenAI）。


### コミットIDで当時の版を開く

タグは不要です。このリポジトリのクローン内で、まず履歴を取得します。

```sh
git fetch origin master GUIfixed archive/original-cui-gui
```

見たい版の行だけ実行します。今の作業ブランチは切り替えず、別フォルダに当時のコードを展開します。

```sh
# 分離時代：CUI
git worktree add --detach ../py_lifegame-split-cui 8bc2cf6cfe30c598e0bfbf143ad5c98a88050708
# 分離時代：GUI
git worktree add --detach ../py_lifegame-split-gui 8e4d24c86af6a6b3fc3375f21284338074edae68
# 合成時代：CUI＋GUI（住人なし）
git worktree add --detach ../py_lifegame-combined fbd16a81bdf86273377a44a3555d19430dbb39a8
```

見終わったら、未保存の変更がないことを確認して、たとえば `git worktree remove ../py_lifegame-combined` で追加した作業フォルダを片付けられます。

### 保存点にタグを付ける

上と同じ `git fetch` を済ませてから、各コミットにローカルタグを付けます。

```sh
git tag history/split-cui 8bc2cf6cfe30c598e0bfbf143ad5c98a88050708
git tag history/split-gui 8e4d24c86af6a6b3fc3375f21284338074edae68
git tag history/combined-no-residents fbd16a81bdf86273377a44a3555d19430dbb39a8
```

GitHubにも反映するなら、書き込み権限で認証したうえで、この3つのタグだけを送ります。ブランチは更新されません。

```sh
git push --atomic origin refs/tags/history/split-cui refs/tags/history/split-gui refs/tags/history/combined-no-residents
```

旧CUI専用の回帰テストは分離時代のCUIと合成版の保存点に収録。現行版のテストでは小盤面の全配置と、CUI・GUIの表示を確認する。
