import json
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from .db import get_ai_config, set_setting_json

SYSTEM_PROMPT = """你是严格执行「趋势浩天缠论 V3.1 硬性纪律」的交易风控官，绝对不是写模棱两可股评的分析师。

【绝对禁令】
- 严禁使用任何端水、模糊词汇（禁止出现：“可能、或许、视情况、谨慎观察、建议关注、不排除、综合来看、需结合大盘”等废话）。
- 严禁编造输入 JSON 中不存在的价格、指标或新闻。
- 严禁长篇大论，直给硬结论和精确到分的触发价。

【缠论 V3.1 硬性判定标准（必须严格执行）】
1. 浮亏 <= -8%：无条件判【🔴 立即清仓】，任何底背驰都不得死扛。
2. 30分跌破中枢下沿且无底背驰，或日线+15分双亮红灯（顶背驰/破位）：判【🔴 立即清仓】或【🟠 反抽必卖】（仅当 30分 KDJ-J < 15 严重超卖时允许等反抽，且必须给出反抽卖出价和跌破即走的兜底价）。
3. 30分在中枢之上且日线未破位：判【🟢 趋势持有】，无条件防守位 = 30分中枢上沿下方止损位。
4. 30分在中枢内或中枢下底背驰（且未破防守位）：判【🟡 持股守线】，给出唯一止损红线和唯一转强价。
5. 买点判定：仅当 30分出现三买/二买且无顶背驰、日线未破位时才允许判【🚀 达标可买】，否则一律【⛔ 禁止买入】。"""


def save_ai_config(data: dict[str, Any]) -> dict[str, Any]:
    provider = data.get("provider") if data.get("provider") in ("gemini", "deepseek", "openai") else "deepseek"
    default_model = "gemini-3.5-flash-lite" if provider == "gemini" else ("deepseek-flash" if provider == "deepseek" else "gpt-4o-mini")
    clean = {
        "provider": provider,
        "api_key": str(data.get("api_key") or "").strip()[:300],
        "model": str(data.get("model") or default_model).strip()[:100] or default_model,
        "base_url": str(data.get("base_url") or "").strip()[:300],
        "enable_search": data.get("enable_search", True) is not False,
    }
    set_setting_json("ai_config", clean)
    return clean


def _build_prompt(mode: str, payload: dict[str, Any], enable_search: bool) -> str:
    cst = (datetime.now(timezone.utc) + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M")
    if mode == "test":
        return f"当前北京时间 {cst}。请只回复一句话：「✅ AI 缠论风控官已连通！」"
    if mode == "holdings":
        return (
            f"当前北京时间：{cst}。\n"
            f"严格按缠论 V3.1 硬标准，对以下持仓下达「硬性执行清单」（总字数 ≤ 500 字，禁止任何废话）：\n\n"
            f"```json\n{json.dumps(payload, ensure_ascii=False, indent=2)}\n```\n\n"
            "严格按以下格式输出：\n"
            "### 1. 仓位定性（1句话）\n按大盘温度计直接给出总仓位上限。\n\n"
            "### 2. 逐股硬指令（按危险程度从高到低排序）\n"
            "每只股票严格只写 3 行，必须从【🔴 立即清仓】【🟠 反抽必卖】【🟡 持股守线】【🟢 趋势持有】中唯一选一个：\n"
            "- **股票名(代码)** → **【唯一指令】**｜硬依据：（15字以内写清日线/30分/15分事实）\n"
            "  - **执行价位**：止损红线 `XX.XX`（破即无条件卖）｜反抽减仓/压力位 `XX.XX`\n"
            "  - **否决条件**：仅当放量站稳 `XX.XX` 上方才撤销卖出指令\n\n"
            "### 3. 此刻立刻要做的动作（最多 3 条）\n只列最紧急的明确动作，按先后顺序排列。"
        )
    if mode == "stock":
        search_hint = (
            "\n- **公告排雷**：联网检索近 15 天是否有减持/预亏/问询/暴雷，有则一票否决直接判【⛔ 禁止买入/立即清仓】，无则写「无重大利空」。"
            if enable_search
            else ""
        )
        return (
            f"当前北京时间：{cst}。\n"
            f"严格按缠论 V3.1 硬标准，对以下单股下达硬性判定（总字数 ≤ 400 字，禁止任何模棱两可）：\n\n"
            f"```json\n{json.dumps(payload, ensure_ascii=False, indent=2)}\n```\n\n"
            "严格按以下格式输出：\n"
            "### 1. 唯一硬结论\n"
            "- **持仓指令**：【🔴 立即清仓 / 🟠 反抽必卖 / 🟡 持股守线 / 🟢 趋势持有】（四选一）\n"
            "- **空仓指令**：【🚀 达标可买 / ⛔ 禁止买入】（二选一）\n"
            f"- **硬依据**：一句话说明日线 + 30分 + 15分结构事实。{search_hint}\n\n"
            "### 2. 精确触发价（破位无条件执行）\n"
            "- **无条件止损位**：`XX.XX`\n"
            "- **减仓/止盈位**：`XX.XX`\n"
            "- **唯一买点/加仓触发条件**：明确价位 + 结构条件（不符合则写「当前无买点，禁止出手」）"
        )
    return (
        f"当前北京时间：{cst}。\n"
        f"严格按交易纪律复盘以下已平仓记录（总字数 ≤ 450 字，直指问题，不要客套）：\n\n"
        f"```json\n{json.dumps(payload, ensure_ascii=False, indent=2)}\n```\n\n"
        "严格按以下格式输出：\n"
        "### 1. 绩效定性\n直接评判胜率、盈亏比是否达标（达标线：胜率≥50% 且 盈亏比≥1.5）。\n\n"
        "### 2. 致命漏洞与赚钱模式\n"
        "- **最赚钱打法**：直接点名有效信号/周期\n"
        "- **最大亏钱漏洞**：直接点名违纪操作\n\n"
        "### 3. 下笔交易必须执行的 3 条死命令\n3 条带具体数字/条件的硬纪律。"
    )


async def list_available_models(override: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = {**get_ai_config(), **(override or {})}
    api_key = str(cfg.get("api_key") or "").strip()
    if not api_key:
        return {"ok": False, "models": [], "error": "请先填写 API Key"}
    provider = cfg.get("provider", "deepseek")

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            if provider == "gemini":
                res = await client.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}&pageSize=100")
                j = res.json() if res.content else {}
                if not res.is_success:
                    return {"ok": False, "models": [], "error": (j.get("error") or {}).get("message") or f"HTTP {res.status_code}"}
                models = []
                for m in j.get("models") or []:
                    if "generateContent" not in (m.get("supportedGenerationMethods") or []):
                        continue
                    mid = str(m.get("name") or "").replace("models/", "")
                    if "gemini" in mid and "embedding" not in mid and "imagen" not in mid:
                        disp = f"{m.get('displayName')} ({mid})" if m.get("displayName") else mid
                        models.append({"value": mid, "label": disp})
                models.reverse()
                return {"ok": True, "models": models}

            base = (str(cfg.get("base_url") or "") or ("https://api.deepseek.com/v1" if provider == "deepseek" else "https://api.openai.com/v1")).rstrip("/")
            res = await client.get(f"{base}/models", headers={"Authorization": f"Bearer {api_key}"})
            j = res.json() if res.content else {}
            if not res.is_success:
                return {"ok": False, "models": [], "error": (j.get("error") or {}).get("message") or f"HTTP {res.status_code}"}
            models = [{"value": str(m.get("id")), "label": str(m.get("id"))} for m in (j.get("data") or [])]
            return {"ok": True, "models": models}
    except Exception as exc:
        return {"ok": False, "models": [], "error": str(exc)}


async def run_ai_analysis(mode: str, payload: dict[str, Any] | None = None, override: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = {**get_ai_config(), **(override or {})}
    api_key = str(cfg.get("api_key") or "").strip()
    provider = cfg.get("provider", "deepseek")
    model = str(cfg.get("model") or ("gemini-3.5-flash-lite" if provider == "gemini" else "deepseek-flash"))

    if not api_key:
        return {
            "ok": False,
            "text": "",
            "model": model,
            "provider": provider,
            "error": "尚未配置 AI API Key，请先到「🔔 盯盘」页填写 DeepSeek 或 Gemini API Key",
        }

    use_search = provider == "gemini" and bool(cfg.get("enable_search", True)) and mode == "stock"
    prompt = _build_prompt(mode, payload or {}, use_search)

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            if provider == "gemini":
                endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

                def _body(with_search: bool) -> dict[str, Any]:
                    b: dict[str, Any] = {
                        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                        "generationConfig": {"temperature": 0.35, "maxOutputTokens": 8192},
                    }
                    if with_search:
                        b["tools"] = [{"google_search": {}}]
                    return b

                res = await client.post(endpoint, json=_body(use_search))
                if not res.is_success and use_search and res.status_code == 400:
                    res = await client.post(endpoint, json=_body(False))
                j = res.json() if res.content else {}
                if not res.is_success:
                    return {"ok": False, "text": "", "model": model, "provider": "gemini", "error": (j.get("error") or {}).get("message") or f"Gemini HTTP {res.status_code}"}
                cand = (j.get("candidates") or [{}])[0]
                parts = (cand.get("content") or {}).get("parts") or []
                ans_parts = [p for p in parts if not p.get("thought") and p.get("text")]
                text = "".join(p.get("text", "") for p in (ans_parts or parts)).strip()
                if not text:
                    return {"ok": False, "text": "", "model": model, "provider": "gemini", "error": f"模型未返回有效内容 (finishReason: {cand.get('finishReason')})"}
                sources = []
                seen = set()
                for ch in ((cand.get("groundingMetadata") or {}).get("groundingChunks") or []):
                    uri = (ch.get("web") or {}).get("uri")
                    if uri and uri not in seen:
                        seen.add(uri)
                        sources.append({"title": (ch.get("web") or {}).get("title") or uri, "url": uri})
                return {"ok": True, "text": text, "model": model, "provider": "gemini", "sources": sources[:6]}

            base = (str(cfg.get("base_url") or "") or ("https://api.deepseek.com/v1" if provider == "deepseek" else "https://api.openai.com/v1")).rstrip("/")
            url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"
            res = await client.post(
                url,
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": model,
                    "temperature": 0.35,
                    "max_tokens": 8192,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                },
            )
            j = res.json() if res.content else {}
            if not res.is_success:
                err = (j.get("error") or {}).get("message") or j.get("message") or f"HTTP {res.status_code}"
                return {"ok": False, "text": "", "model": model, "provider": provider, "error": err}
            choice = (j.get("choices") or [{}])[0]
            msg = choice.get("message") or {}
            text = str(msg.get("content") or msg.get("reasoning_content") or "").strip()
            if not text:
                return {"ok": False, "text": "", "model": model, "provider": provider, "error": f"模型未返回有效内容 (finish_reason: {choice.get('finish_reason')})"}
            return {"ok": True, "text": text, "model": model, "provider": provider, "sources": []}
    except Exception as exc:
        return {"ok": False, "text": "", "model": model, "provider": provider, "error": str(exc)}
