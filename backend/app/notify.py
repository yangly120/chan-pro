from typing import Any
import httpx


async def send_push_notification(cfg: dict[str, Any], title: str, markdown_body: str) -> tuple[bool, str]:
    channel = str(cfg.get("channel") or "wxpusher")
    token = str(cfg.get("token") or "").strip()
    webhook_url = str(cfg.get("webhook_url") or "").strip()

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            if channel == "wxpusher":
                if not token:
                    return False, "未填写 WxPusher appToken"
                uids = [x.strip() for x in webhook_url.replace("，", ",").split(",") if x.strip()]
                if not uids:
                    return False, "未填写 WxPusher UID（需先扫码关注应用）"
                res = await client.post(
                    "https://wxpusher.zjiecode.com/api/send/message",
                    json={
                        "appToken": token,
                        "content": f"### {title}\n\n{markdown_body}",
                        "summary": title[:90],
                        "contentType": 3,
                        "uids": uids,
                    },
                )
                j = res.json() if res.content else {}
                if j.get("code") == 1000:
                    items = j.get("data") if isinstance(j.get("data"), list) else []
                    bad = next((x for x in items if x.get("code") != 1000), None)
                    if bad:
                        return False, str(bad.get("status") or f"UID 发送失败 ({bad.get('code')})")
                    return True, ""
                return False, str(j.get("msg") or f"HTTP {res.status_code}")

            if channel == "pushplus":
                if not token:
                    return False, "未填写 PushPlus Token"
                res = await client.post(
                    "https://www.pushplus.plus/send",
                    json={"token": token, "title": title, "content": markdown_body, "template": "markdown"},
                )
                j = res.json() if res.content else {}
                if j.get("code") == 200:
                    return True, ""
                return False, str(j.get("msg") or f"HTTP {res.status_code}")

            if channel == "serverchan":
                if not token:
                    return False, "未填写 Server酱 SendKey"
                res = await client.post(
                    f"https://sctapi.ftqq.com/{token}.send",
                    json={"title": title, "desp": markdown_body},
                )
                j = res.json() if res.content else {}
                if j.get("code") == 0:
                    return True, ""
                return False, str(j.get("message") or f"HTTP {res.status_code}")

            if channel == "feishu":
                if not webhook_url:
                    return False, "未填写飞书 Webhook"
                res = await client.post(
                    webhook_url,
                    json={"msg_type": "text", "content": {"text": f"{title}\n\n{markdown_body}"}},
                )
                return (True, "") if res.is_success else (False, f"HTTP {res.status_code}")

            if channel == "dingtalk":
                if not webhook_url:
                    return False, "未填写钉钉 Webhook"
                res = await client.post(
                    webhook_url,
                    json={"msgtype": "markdown", "markdown": {"title": title, "text": f"### {title}\n\n{markdown_body}"}},
                )
                return (True, "") if res.is_success else (False, f"HTTP {res.status_code}")

            if channel == "bark":
                if not webhook_url:
                    return False, "未填写 Bark 地址"
                base = webhook_url.rstrip("/")
                res = await client.post(base, json={"title": title, "body": markdown_body, "group": "ChanPro"})
                return (True, "") if res.is_success else (False, f"HTTP {res.status_code}")

            if not webhook_url:
                return False, "未填写 Webhook 地址"
            res = await client.post(webhook_url, json={"title": title, "content": markdown_body})
            return (True, "") if res.is_success else (False, f"HTTP {res.status_code}")
    except Exception as exc:
        return False, str(exc)
