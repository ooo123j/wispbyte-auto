#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试：用 pyautogui 按坐标点击 Wispbyte 登录页的 Turnstile 复选框。"""
import json
import os
import tempfile
import time

from seleniumbase import SB

URL = "https://wispbyte.com/client/login"

RECT_JS = r"""
var host = document.querySelector('.auth-captcha > div');
if (!host) return JSON.stringify({missing: true});
var r = host.getBoundingClientRect();
return JSON.stringify({
  left: r.left, top: r.top, width: r.width, height: r.height,
  innerW: window.innerWidth, innerH: window.innerHeight,
  scrollY: window.pageYOffset || 0, dpr: window.devicePixelRatio || 1
});
"""


def token_len(sb):
    try:
        return int(sb.execute_script(
            'var el=document.querySelector(\'input[name="cf-turnstile-response"]\');'
            'return el ? el.value.length : -1;'
        ))
    except Exception as e:
        return -999


def err_shown(sb):
    try:
        return bool(sb.execute_script(
            "return (document.body.innerText||'').indexOf('human check') >= 0;"
        ))
    except Exception:
        return True


def main():
    raw = os.environ.get("WISPBYTE_1", "")
    if "-----" not in raw:
        print("no WISPBYTE_1 env, abort", flush=True)
        return
    email, password = raw.split("-----", 1)
    email = email.strip()
    password = password.strip()
    udd = tempfile.mkdtemp(prefix="wisp_dbg3_")
    with SB(uc=True, headless=False, locale="en",
            user_data_dir=udd,
            chromium_arg="--disable-blink-features=AutomationControlled") as sb:
        sb.uc_open_with_reconnect(URL, reconnect_time=10)
        time.sleep(4)
        sb.wait_for_element_visible("input#login-email", timeout=15)
        print("D found login form", flush=True)
        sb.type("input#login-email", email)
        time.sleep(0.5)
        sb.type("input#login-password", password)
        time.sleep(0.5)
        print("D token after fill:", token_len(sb), flush=True)
        time.sleep(10)
        info = sb.execute_script(RECT_JS)
        print("D rect:", info, flush=True)
        rect = json.loads(info)
        if rect.get("missing"):
            print("D no auth-captcha host", flush=True)
            return
        win = sb.driver.get_window_rect()
        print("D window_rect:", win, flush=True)
        try:
            import pyautogui
            print("D screen size:", pyautogui.size(), flush=True)
        except Exception as e:
            print("D pyautogui import fail:", repr(e), flush=True)
            return
        cx = win["x"] + rect["left"] + 19.5
        cy = win["y"] + win["height"] - rect["innerH"] + rect["top"] - rect["scrollY"] + 32.0
        print("D computed click point: (%.1f, %.1f)" % (cx, cy), flush=True)
        try:
            os.makedirs("output/screenshots", exist_ok=True)
            sb.save_screenshot("output/screenshots/dbg3_before_click.png")
            print("D saved before-shot", flush=True)
        except Exception as e:
            print("D shot fail:", repr(e), flush=True)
        try:
            pyautogui.moveTo(cx, cy, 0.25)
            time.sleep(0.2)
            pyautogui.click()
            print("D clicked", flush=True)
        except Exception as e:
            print("D click fail:", repr(e), flush=True)
            return
        tok = 0
        for i in range(12):
            time.sleep(1.5)
            tok = token_len(sb)
            print("D after click t=%.1fs token=%s err=%s url=%s" % (
                1.5 * (i + 1), tok, err_shown(sb), sb.get_current_url()[:60]), flush=True)
            if tok and tok > 20:
                break
        try:
            sb.save_screenshot("output/screenshots/dbg3_after_click.png")
        except Exception:
            pass
        if tok and tok > 20:
            print("D token obtained! submitting login...", flush=True)
            try:
                sb.click("button.auth-submit")
            except Exception as e:
                print("D submit click fail:", repr(e), flush=True)
                sb.execute_script('document.querySelector("button[type=submit]").click()')
            for i in range(10):
                time.sleep(2)
                url = sb.get_current_url()
                print("D after submit t=%ds url=%s" % (2 * (i + 1), url[:80]), flush=True)
                if "/dashboard" in url or "/client" in url and "/login" not in url:
                    break
            try:
                txt = sb.get_text("body")
                print("D final body:", txt[:220].replace("\n", " | "), flush=True)
                sb.save_screenshot("output/screenshots/dbg3_after_submit.png")
            except Exception as e:
                print("D final read fail:", repr(e), flush=True)
        else:
            print("D token not obtained after click", flush=True)


if __name__ == "__main__":
    main()
