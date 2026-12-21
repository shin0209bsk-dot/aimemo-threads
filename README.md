# AI副業メモ Threads 自動投稿

Threads @aimemo.611 に、毎日 7:00・12:00・16:00（日本時間）の投稿を出す仕組み。Mac を閉じていても GitHub Actions が出す。

- `plans/YYYYMMDD.json`：その日の投稿。Mac の自動の仕事が前の晩に書き、50人評価で45人以上のものだけ「合格」で入れる
- `automation/post.py`：合格・評価のあと書き換えていない・時刻を過ぎて3時間以内のものを1本ずつ出す。投稿先が @aimemo.611 でなければ止まる
- 鍵（THREADS_ACCESS_TOKEN）は GitHub の Secrets にあり、ここには書かない。月2回 `token-refresh` が延長する（GH_PAT が必要）
