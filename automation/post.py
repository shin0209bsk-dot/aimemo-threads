"""AI副業メモ Threads 自動投稿（GitHub Actions から実行。Mac を閉じていても動く）

plans/YYYYMMDD.json（日本時間の今日）を見て、
  - status が「合格」で、評価（"46/50" の形）が45人以上
  - 評価したときの本文の指紋（fp）と今の本文が同じ（評価のあとに書き換えていない）
  - 投稿時刻（slot）を過ぎていて、3時間以上は遅れていない
  - まだ出していない（done がない）
投稿を1本だけ、Threads @aimemo.611 に出す。投稿の前に毎回、鍵のユーザーネームが aimemo.611 か確かめる。

使い方:
  python3 automation/post.py            # 本番（環境変数 THREADS_ACCESS_TOKEN）
  DRY_RUN=1 python3 automation/post.py  # 投稿せずに表示だけ
  python3 automation/post.py --fp "本文"  # 本文の指紋を出す（評価のときに使う）
"""
import datetime, hashlib, json, os, sys, time, urllib.error, urllib.parse, urllib.request

JST = datetime.timezone(datetime.timedelta(hours=9))
API = "https://graph.threads.net/v1.0"
ALLOWED = "aimemo.611"
PASS_LINE = 45
LATE = datetime.timedelta(hours=3)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fp(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def call(method, path, params):
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main():
    if "--fp" in sys.argv:
        print(fp(sys.argv[sys.argv.index("--fp") + 1])); return
    dry = os.environ.get("DRY_RUN") == "1"
    now = datetime.datetime.now(JST)
    path = os.path.join(ROOT, "plans", now.strftime("%Y%m%d") + ".json")
    if not os.path.exists(path):
        print(f"::warning::今日の予定がありません（{os.path.basename(path)}）"); return
    plan = json.load(open(path, encoding="utf-8"))
    due = []
    for p in plan.get("posts", []):
        h, m = map(int, p["slot"].split(":"))
        at = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if p.get("done") or at > now:
            continue
        problems = []
        try:
            score = int(str(p.get("eval", "")).split("/")[0])
        except ValueError:
            score = 0
        if p.get("status") != "合格" or score < PASS_LINE:
            problems.append(f"50人評価が合格していません（{p.get('eval')}）")
        if p.get("fp") != fp(p["text"]):
            problems.append("評価のあとに本文が変わっています")
        if len(p["text"]) > 500:
            problems.append("500字を超えています")
        if problems:
            print(f"{p['slot']} 出しません: " + " / ".join(problems))
            p["done"] = {"status": "見送り（" + problems[0] + "）", "at": now.strftime("%H:%M")}
            continue
        if now - at > LATE:
            p["done"] = {"status": "見送り（3時間以上の遅れ）", "at": now.strftime("%H:%M")}
            continue
        due.append(p)
    if due:
        post = due[-1]
        for older in due[:-1]:
            older["done"] = {"status": "見送り（重なり）", "at": now.strftime("%H:%M")}
        print(f"--- {post['slot']} の投稿 ---\n{post['text']}\n-----------")
        if dry:
            print("（テストなので投稿しません）")
        else:
            tok = os.environ.get("THREADS_ACCESS_TOKEN", "")
            if not tok:
                print("::warning::THREADS_ACCESS_TOKEN がまだありません"); return
            me = call("GET", "/me", {"fields": "id,username", "access_token": tok})
            if me.get("username") != ALLOWED:
                sys.exit(f"投稿先が @{me.get('username')} でした。@{ALLOWED} 以外には出さないので止めました")
            try:
                cid = call("POST", "/me/threads", {"media_type": "TEXT", "text": post["text"], "access_token": tok})["id"]
                time.sleep(5)
                pid = call("POST", "/me/threads_publish", {"creation_id": cid, "access_token": tok})["id"]
                link = call("GET", f"/{pid}", {"fields": "permalink", "access_token": tok}).get("permalink", "")
                post["done"] = {"status": "公開", "at": now.strftime("%H:%M"), "url": link}
                print("公開しました", link)
            except urllib.error.HTTPError as e:
                post["done"] = {"status": "失敗", "at": now.strftime("%H:%M"), "error": e.read().decode("utf-8", "replace")[:200]}
                json.dump(plan, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
                sys.exit("投稿に失敗しました: " + post["done"]["error"])
    else:
        print("いま出す分はありません")
    if not dry:
        json.dump(plan, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
