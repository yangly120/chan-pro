import hashlib
import hmac
import time
from collections import defaultdict
from fastapi import Request

from .config import APP_PASSWORD, SECURE_COOKIE, SESSION_SECRET

COOKIE_NAME = "chan_sess"
SESSION_MAX_AGE = 30 * 24 * 3600
MAX_LOGIN_FAILS = 10
MAX_GLOBAL_FAILS = 30
RATE_WINDOW_SEC = 900

_fail_tracker: dict[str, list[float]] = defaultdict(list)
_global_fails: list[float] = []
_alert_sent_at: dict[str, float] = {}


def verify_password(input_pwd: str) -> bool:
    a = hashlib.sha256(input_pwd.encode("utf-8")).digest()
    b = hashlib.sha256(APP_PASSWORD.encode("utf-8")).digest()
    return hmac.compare_digest(a, b)


def sign_session_token() -> str:
    exp = str(int(time.time()) + SESSION_MAX_AGE)
    sig = hmac.new(SESSION_SECRET.encode("utf-8"), f"chan-pro-v1.{exp}".encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{exp}.{sig}"


def verify_session_token(token: str | None) -> bool:
    if not token or "." not in token:
        return False
    exp_str, sig = token.split(".", 1)
    if not exp_str.isdigit():
        return False
    if int(exp_str) < int(time.time()):
        return False
    expected = hmac.new(SESSION_SECRET.encode("utf-8"), f"chan-pro-v1.{exp_str}".encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected)


def is_authenticated(request: Request) -> bool:
    return verify_session_token(request.cookies.get(COOKIE_NAME))


def check_rate_limit(ip: str) -> bool:
    now = time.time()
    recent = [ts for ts in _fail_tracker.get(ip, []) if now - ts < RATE_WINDOW_SEC]
    _fail_tracker[ip] = recent
    _global_fails[:] = [ts for ts in _global_fails if now - ts < RATE_WINDOW_SEC]
    return len(recent) >= MAX_LOGIN_FAILS or len(_global_fails) >= MAX_GLOBAL_FAILS


def record_login_fail(ip: str) -> int:
    now = time.time()
    recent = [ts for ts in _fail_tracker.get(ip, []) if now - ts < RATE_WINDOW_SEC]
    recent.append(now)
    _fail_tracker[ip] = recent
    _global_fails[:] = [ts for ts in _global_fails if now - ts < RATE_WINDOW_SEC]
    _global_fails.append(now)
    return len(recent)


def should_send_security_alert(ip: str, fails: int) -> bool:
    if fails not in (5, MAX_LOGIN_FAILS):
        return False
    now = time.time()
    key = f"{ip}:{fails}"
    if now - _alert_sent_at.get(key, 0.0) < RATE_WINDOW_SEC:
        return False
    _alert_sent_at[key] = now
    return True


def clear_login_fail(ip: str) -> None:
    _fail_tracker.pop(ip, None)


def cookie_kwargs(clear: bool = False) -> dict:
    return {
        "key": COOKIE_NAME,
        "value": "" if clear else sign_session_token(),
        "max_age": 0 if clear else SESSION_MAX_AGE,
        "httponly": True,
        "samesite": "lax",
        "secure": SECURE_COOKIE,
        "path": "/",
    }


LOCK_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover" />
<meta name="robots" content="noindex,nofollow" />
<title>私有系统 · 访问验证</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
  html,body{height:100%;background:#0f172a;color:#f8fafc;display:flex;align-items:center;justify-content:center;padding:20px}
  .card{width:100%;max-width:360px;background:#1e293b;border:1px solid #334155;border-radius:16px;padding:28px 24px;box-shadow:0 20px 50px rgba(0,0,0,.45)}
  .icon{font-size:32px;text-align:center;margin-bottom:10px}
  h1{font-size:18px;text-align:center;margin-bottom:6px;font-weight:700}
  p{font-size:12px;color:#94a3b8;text-align:center;margin-bottom:20px;line-height:1.6}
  input{width:100%;padding:12px 14px;border-radius:10px;border:1px solid #475569;background:#0f172a;color:#f8fafc;font-size:15px;outline:none;margin-bottom:12px}
  input:focus{border-color:#3b82f6}
  button{width:100%;padding:12px;border-radius:10px;border:none;background:#2563eb;color:#fff;font-size:15px;font-weight:700;cursor:pointer}
  button:disabled{opacity:.6;cursor:not-allowed}
  .err{margin-top:12px;font-size:12px;color:#fca5a5;text-align:center;min-height:18px}
</style>
</head>
<body>
<div class="card">
  <div class="icon">🔒</div>
  <h1>私有缠论看板 Pro</h1>
  <p>Python + FastAPI 私有部署版<br/>请输入访问口令解锁（30 天免重复登录）</p>
  <form id="f">
    <input id="pw" type="password" autocomplete="current-password" placeholder="请输入访问口令" required autofocus />
    <button id="btn" type="submit">解锁进入</button>
    <div class="err" id="err"></div>
  </form>
</div>
<script>
document.getElementById('f').addEventListener('submit', async (e) => {
  e.preventDefault();
  const btn = document.getElementById('btn');
  const err = document.getElementById('err');
  const password = document.getElementById('pw').value.trim();
  if (!password) return;
  btn.disabled = true; btn.textContent = '验证中...'; err.textContent = '';
  try {
    const r = await fetch('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ password })
    });
    const j = await r.json().catch(() => ({}));
    if (r.ok && j.ok) { location.reload(); }
    else { err.textContent = j.error || '口令错误'; btn.disabled = false; btn.textContent = '解锁进入'; }
  } catch (ex) {
    err.textContent = '网络异常，请重试'; btn.disabled = false; btn.textContent = '解锁进入';
  }
});
</script>
</body>
</html>"""
