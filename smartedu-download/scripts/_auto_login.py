#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UC 登录页自动登录（账号密码）—— 绕过 ORB + 自动填表 + 从响应体提取 token。

根因：headless 下 uc-sso.ykt.eduyun.cn/v1.1/sso/tokens 响应被浏览器 ORB 拦截，
导致设备指纹停在 preparing、Vue 应用初始化崩溃、登录表单不渲染。
解法：用 page.route 拦截该 SSO 请求并 fulfill 一个 mock JSONP，绕过 ORB，表单即正常渲染。
登录提交后，直接从 POST uc-gateway.../v1.1/tokens 的响应体提取 access_token + mac_key，
不依赖页面跳转（跳转会因 mock 结构差异再次崩溃）。

用法：
  python _auto_login.py --account 17633955804 --password 'XXXX' --token-file ./smartedu_token.txt
"""
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime

from playwright.sync_api import sync_playwright

UC_LOGIN_URL = (
    "https://uc.basic.smartedu.cn/"
    "?sdp-app-id=95dda6f5-3b56-45da-af90-d204993b7538"
    "#/login?re_login=true&redirect_uri=https://basic.smartedu.cn/&send_uckey=true"
)


def make_route_handler():
    def handle_route(route):
        url = route.request.url
        if "sso/tokens" in url:
            m = re.search(r"callback=([^&]+)", url)
            cb = m.group(1) if m else "cb"
            body = f'{cb}({{"code":0,"data":{{"token":"mock","deviceId":"mock"}}}})'
            route.fulfill(status=200, content_type="application/javascript", body=body)
        else:
            route.continue_()
    return handle_route


def parse_expires(s):
    """把平台 ISO 时间（带毫秒/时区）转成 %Y-%m-%d %H:%M:%S 本地时间字符串。"""
    try:
        dt = datetime.fromisoformat(s)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--account", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--token-file", default="./smartedu_token.txt")
    ap.add_argument("--timeout", type=int, default=90)
    args = ap.parse_args()

    captured = {}

    def on_response(r):
        if "uc-gateway.ykt.eduyun.cn/v1.1/tokens" in r.url and r.request.method == "POST":
            try:
                body = r.body().decode("utf-8", errors="replace")
                data = json.loads(body)
                if data.get("access_token"):
                    captured["access_token"] = data["access_token"]
                    captured["mac_key"] = data.get("mac_key", "") or ""
                    captured["expires_at"] = parse_expires(data.get("expires_at", ""))
                    print(f"[login] 捕获到 token（status={r.status}）")
            except Exception as e:
                print("[login] 解析 token 响应失败:", e)

    pw = sync_playwright().start()
    # 自动探测本机可用浏览器通道（Edge/Chrome），失败回退 Playwright 自带 chromium
    channel = None
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from token_manager import _pick_browser_channel
        channel = _pick_browser_channel()
    except Exception:
        pass
    launch_kw = dict(headless=True,
                     args=["--disable-blink-features=AutomationControlled", "--no-sandbox"])
    if channel:
        launch_kw["channel"] = channel
    try:
        browser = pw.chromium.launch(**launch_kw)
    except Exception:
        launch_kw.pop("channel", None)
        browser = pw.chromium.launch(**launch_kw)
    ctx = browser.new_context(
        user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
        viewport={"width": 1280, "height": 900},
    )
    page = ctx.new_page()
    page.route("**/*", make_route_handler())
    page.on("response", on_response)

    try:
        page.goto(UC_LOGIN_URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(5000)

        account_input = page.query_selector("input[type='text']")
        password_input = page.query_selector("input[type='password']")
        login_btn = None
        for b in page.query_selector_all("button"):
            if "登" in (b.inner_text() or "") and "录" in (b.inner_text() or ""):
                login_btn = b
                break

        if not (account_input and password_input and login_btn):
            print("[login] 登录表单未渲染完整")
            return 2

        account_input.fill(args.account)
        password_input.fill(args.password)
        page.wait_for_timeout(500)
        print(f"[login] 已填入账号 {args.account}（密码已输入，不回显）")

        login_btn.click()
        print("[login] 已点击登录，等待 token 响应……")

        deadline = time.time() + args.timeout
        while not captured.get("access_token") and time.time() < deadline:
            page.wait_for_timeout(1500)

        if captured.get("access_token"):
            at = captured["access_token"]
            mk = captured.get("mac_key", "")
            token_file = os.path.abspath(args.token_file)
            os.makedirs(os.path.dirname(token_file) or ".", exist_ok=True)
            payload = {
                "access_token": at,
                "mac_key": mk,
                "captured_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
                "expires_at": captured.get("expires_at") or
                              time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() + 7200)),
            }
            with open(token_file, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            print(f"[login] ✅ 登录成功，token 已写入 -> {token_file}")
            print(f"[login] access_token: {at[:16]}...（长度 {len(at)}）")
            print(f"[login] mac_key: {'有' if mk else '无'}")
            print(f"[login] expires_at: {payload['expires_at']}")
            return 0
        else:
            print("[login] ❌ 超时未捕获到 token")
            return 1
    finally:
        browser.close()
        pw.stop()


if __name__ == "__main__":
    sys.exit(main())
