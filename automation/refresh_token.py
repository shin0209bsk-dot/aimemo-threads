"""Threads のアクセストークンを更新する（GitHub Actions から月2回実行）

Threads の長期トークンは60日で切れるため、期限が切れる前に更新する。
GH_PAT（GitHub の個人アクセストークン）が Secrets にあれば、更新したトークンを
GitHub の Secrets（THREADS_ACCESS_TOKEN）に自動で保存し直す。
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

token = os.environ.get("THREADS_ACCESS_TOKEN", "")
if not token:
    # 鍵がまだない間は準備中として正常終了する（失敗にすると GitHub から毎回メールが届くため）
    print("::warning::THREADS_ACCESS_TOKEN がまだ設定されていません（準備中のため何もしません）")
    sys.exit(0)

url = "https://graph.threads.net/refresh_access_token?" + urllib.parse.urlencode(
    {"grant_type": "th_refresh_token", "access_token": token})
try:
    with urllib.request.urlopen(url, timeout=60) as r:
        data = json.load(r)
except urllib.error.HTTPError as e:
    print(f"トークンの更新に失敗しました（{e.code}）: {e.read().decode('utf-8', 'replace')[:300]}")
    print("トークンの期限が切れている可能性があります。手順書の「トークンを作り直す」を見てください。")
    sys.exit(1)

new = data.get("access_token", "")
days = int(data.get("expires_in", 0)) // 86400
if not new:
    print("更新後のトークンを受け取れませんでした")
    sys.exit(1)
print(f"::add-mask::{new}")
print(f"トークンを更新しました（あと約{days}日有効）")

if new == token:
    print("トークンの文字列は同じなので、Secrets の保存し直しは不要です")
    sys.exit(0)

if not os.environ.get("GH_TOKEN"):
    print("GH_PAT が設定されていないため、新しいトークンを Secrets に保存できませんでした。")
    print("手順書の「GH_PAT を設定する」を行うか、トークンを手動で入れ直してください。")
    sys.exit(1)

repo = os.environ.get("GITHUB_REPOSITORY", "")
res = subprocess.run(["gh", "secret", "set", "THREADS_ACCESS_TOKEN", "--repo", repo],
                     input=new, text=True, capture_output=True)
if res.returncode != 0:
    print("Secrets への保存に失敗しました: " + res.stderr[:300])
    sys.exit(1)
print("新しいトークンを Secrets に保存しました")
