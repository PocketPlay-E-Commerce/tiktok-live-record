"""Ghi nhiều TikTok live cùng lúc (web UI).

Cài:  pip install -U "yt-dlp[default,curl-cffi]"   (và ffmpeg có trong PATH)
Dùng: python record.py [user1 user2 ...]
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

POLL = 60  # giây giữa 2 lần kiểm tra user chưa live
LOW_GB = 5  # cảnh báo khi ổ còn ít hơn
PORT = 8765
HERE = Path(__file__).resolve().parent
OUT = HERE / "recordings"
USERS = HERE / "users.txt"
users = {}  # user -> trạng thái
jobs = {}  # user -> (process hoặc None, tên file, thời điểm thử lại)
lock = threading.Lock()

PAGE = """<!doctype html>
<html lang="vi">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TikTok Live Recorder</title>
<style>
  :root { color-scheme: light dark }
  body { font: 16px system-ui; max-width: 720px; margin: 24px auto; padding: 0 16px }
  form { display: flex; gap: 8px }
  input { flex: 1; min-width: 0 }
  input, button { font: inherit; padding: 8px }
  table { width: 100%; border-collapse: collapse; margin: 16px 0 }
  th, td { text-align: left; padding: 8px; border-bottom: 1px solid #8884; overflow-wrap: anywhere }
  .low { color: red; font-weight: bold }
</style>
<h1>TikTok Live Recorder</h1>
<form id="form">
  <input id="text" placeholder="Username hoặc link live" aria-label="Username hoặc link live" autofocus required>
  <button>Thêm</button>
</form>
<p id="disk"></p>
<table><thead><tr><th>User<th>Trạng thái<th></thead><tbody id="list"></tbody></table>
<button id="open">Mở thư mục video</button>
<script>
const $ = id => document.getElementById(id);
const post = (path, body = "") => fetch(path, {method: "POST", headers: {"X-App": "1"}, body});
const rows = new Map();
let wasLow = false;

async function refresh() {
  let d;
  try { d = await (await fetch("/api")).json(); }
  catch { $("disk").textContent = "Mất kết nối, app đã tắt"; return; }
  // chỉ sửa dòng thay đổi, vẽ lại cả bảng sẽ mất focus bàn phím
  for (const [u, status] of Object.entries(d.users)) {
    if (!rows.has(u)) {
      const tr = $("list").insertRow();
      tr.insertCell().textContent = u;
      tr.insertCell();
      const b = document.createElement("button");
      b.textContent = "Xóa";
      b.setAttribute("aria-label", "Dừng ghi và xóa " + u);
      b.onclick = () => post("/remove", u).then(refresh);
      tr.insertCell().append(b);
      rows.set(u, tr);
    }
    rows.get(u).cells[1].textContent = status;
  }
  for (const [u, tr] of rows) if (!Object.hasOwn(d.users, u)) { tr.remove(); rows.delete(u); }
  $("disk").textContent = (d.low ? "⚠ Ổ sắp đầy, còn " : "Ổ trống: ") + d.free.toFixed(1) + " GB";
  $("disk").className = d.low ? "low" : "";
  document.title = (d.low ? "⚠ " : "") + "TikTok Live Recorder";
  if (d.low && !wasLow) setTimeout(alert, 0, "Ổ đĩa sắp đầy. Xóa bớt video cũ.");
  wasLow = d.low;
}

$("form").onsubmit = async e => {
  e.preventDefault();
  if (!(await post("/add", $("text").value)).ok) return alert("Username không hợp lệ");
  $("text").value = "";
  refresh();
};
$("open").onclick = () => post("/open");
setInterval(refresh, 1000);
refresh();
</script>
"""


def add(text):
    m = re.search(r"@([\w.]+)", text, re.ASCII)  # nhận cả link live
    u = (m[1] if m else text.strip()).lower()
    if not re.fullmatch(r"[\w.]*\w", u, re.ASCII):  # chặn path traversal
        return False
    users.setdefault(u, "Chờ...")
    return True


def save():
    USERS.write_text("\n".join(users), encoding="utf-8")


def start(u):
    stamp = f"{datetime.now():%Y%m%d_%H%M%S}"
    (OUT / u).mkdir(parents=True, exist_ok=True)
    with open(OUT / u / "log.txt", "w") as log:
        proc = subprocess.Popen([
            sys.executable, "-m", "yt_dlp",
            "--no-part",  # dừng giữa chừng vẫn còn file xem được
            "--no-progress",
            "-o", str(OUT / u / f"{stamp}.%(ext)s"),
            f"https://www.tiktok.com/@{u}/live",
        ], stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    jobs[u] = (proc, stamp, 0)


def stop(u):
    proc = jobs.pop(u, (None,))[0]
    if proc and proc.poll() is None:
        # /T tắt luôn ffmpeg con. ponytail: chỉ Windows
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)


def tick():
    # ponytail: 1 process yt-dlp mỗi user, ổn tới vài chục user; nhiều hơn thì giãn lịch để tránh bị TikTok chặn
    now = time.monotonic()
    for u in users:
        proc, stamp, retry_at = jobs.get(u, (None, "", 0))
        if proc and proc.poll() is None:
            size = sum(f.stat().st_size for f in (OUT / u).glob(stamp + ".*"))
            users[u] = f"● Đang ghi - {size / 1e6:.1f} MB" if size else "Đang kiểm tra..."
        elif proc:
            jobs[u] = (None, stamp, now + POLL)
            lines = (OUT / u / "log.txt").read_text(errors="replace").strip().splitlines()
            last = lines[-1] if lines else ""
            if "not currently live" in last:
                users[u] = "Chưa live"
            else:
                users[u] = f"Lỗi: {last}" if proc.returncode else "Đã ghi xong"
        elif now >= retry_at:
            start(u)
            users[u] = "Đang kiểm tra..."


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body="", ctype="text/plain"):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def is_local(self):  # chặn DNS rebinding
        return self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def do_GET(self):
        if not self.is_local():
            self.reply(403)
        elif self.path == "/":
            self.reply(200, PAGE, "text/html")
        elif self.path == "/api":
            free = shutil.disk_usage(HERE).free / 1e9
            with lock:
                body = json.dumps({"users": users, "free": free, "low": free < LOW_GB})
            self.reply(200, body, "application/json")
        else:
            self.reply(404)

    def do_POST(self):
        # header riêng buộc trình duyệt preflight, nên web khác không gọi lén được (CSRF)
        if not self.is_local() or self.headers.get("X-App") != "1":
            return self.reply(403)
        length = min(int(self.headers.get("Content-Length", 0)), 1000)
        value = self.rfile.read(length).decode(errors="replace")
        code = 200
        with lock:
            if self.path == "/add":
                if add(value):
                    save()
                else:
                    code = 400
            elif self.path == "/remove" and value in users:
                stop(value)
                del users[value]
                save()
            elif self.path == "/open":
                OUT.mkdir(exist_ok=True)
                os.startfile(OUT)
            else:
                code = 404
        self.reply(code)

    def log_message(self, *args):
        pass  # trang gọi mỗi giây, đỡ spam console


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # Windows cho 2 app chung port, sẽ ghi trùng


url = f"http://127.0.0.1:{PORT}"
try:
    server = Server(("127.0.0.1", PORT), Handler)  # chỉ máy này truy cập được
except OSError:
    webbrowser.open(url)
    sys.exit(f"Port {PORT} đang bận, có thể app đã chạy rồi.")

saved = USERS.read_text(encoding="utf-8").split() if USERS.exists() else []
for name in saved + sys.argv[1:]:
    add(name)
save()

threading.Thread(target=server.serve_forever, daemon=True).start()
webbrowser.open(url)
print(f"Đang chạy ở {url}. Đóng cửa sổ này để dừng ghi.")
try:
    while True:
        with lock:
            tick()
        time.sleep(1)
except KeyboardInterrupt:
    for u in list(jobs):
        stop(u)
