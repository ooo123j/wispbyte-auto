#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试：CDP Input.dispatchMouseEvent 点击 Turnstile 复选框，并保存全屏截图核对坐标。"""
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
    except Exception:
        return -999


def err_text(sb):
    try:
        return str(sb.execute_script(
            "return (document.body.innerText||'').indexOf('human check') >= 0;"
        ))
    except Exception as e:
        return "ERR:" + repr(e)


def main():
    raw = os.environ.get("WISPBYTE_1", "")
    if "-----" not in raw:
        print("no WISPBYTE_1 env, abort", flush=True)
        return
    email, password = raw.split("-----", 1)
    email = email.strip()
    password = password.strip()
    udd = tempfile.mkdtemp(prefix="wisp_dbg4_")
    os.makedirs("output/screenshots", exist_ok=True)
    with SB(uc=True, headless=False, locale="en",
            user_data_dir=udd,
            chromium_arg="--disable-blink-features=AutomationControlled") as sb:
        sb.uc_open_with_reconnect(URL, reconnect_time=10)
        time.sleep(4)
        sb.wait_for_element_visible("input#login-email", timeout=15)
        print("E found login form", flush=True)
        sb.type("input#login-email", email)
        time.sleep(0.5)
        sb.type("input#login-password", password)
        time.sleep(0.5)
        print("E token after fill:", token_len(sb), flush=True)
        time.sleep(10)
        info = sb.execute_script(RECT_JS)
        print("E rect:", info, flush=True)
        rect = json.loads(info)
        win = sb.driver.get_window_rect()
        print("E window_rect:", win, flush=True)
        try:
            import pyautogui
            scr = pyautogui.screenshot()
            scr.save("output/screenshots/dbg4_screen_before.png")
            scr_size = pyautogui.size()
            print("E screen:", scr_size, "shot:", scr.size, flush=True)
            print("E mouse pos:", pyautogui.position(), flush=True)
        except Exception as e:
            print("E pyautogui shot fail:", repr(e), flush=True)
        try:
            sb.save_screenshot("output/screenshots/dbg4_viewport_before.png")
            print("E saved viewport shot", flush=True)
        except Exception as e:
            print("E viewport shot fail:", repr(e), flush=True)
        # CDP 可信鼠标点击：视口坐标 = rect 的坐标
        vx = rect["left"] + 19.5
        vy = rect["top"] + 32.0
        print("E CDP click at viewport (%.1f, %.1f)" % (vx, vy), flush=True)
        try:
            sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
                "type": "mouseMoved", "x": vx, "y": vy, "button": "none", "buttons": 0
            })
            time.sleep(0.2)
            sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
                "type": "mousePressed", "x": vx, "y": vy, "button": "left", "buttons": 1, "clickCount": 1
            })
            time.sleep(0.12)
            sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
                "type": "mouseReleased", "x": vx, "y": vy, "button": "left", "buttons": 0, "clickCount": 1
            })
            print("E CDP clicked", flush=True)
        except Exception as e:
            print("E CDP click fail:", repr(e), flush=True)
        tok = 0
        for i in range(12):
            time.sleep(1.5)
            tok = token_len(sb)
            print("E after click t=%.1fs token=%s err=%s" % (1.5 * (i + 1), tok, err_text(sb)), flush=True)
            if tok and tok > 20:
                break
        try:
            sb.save_screenshot("output/screenshots/dbg4_viewport_after.png")
        except Exception:
            pass
        if tok and tok > 20:
            print("E token obtained! submitting...", flush=True)
            try:
                sb.click("button.auth-submit")
            except Exception as e:
                print("E submit click fail:", repr(e), flush=True)
                sb.execute_script('document.querySelector("button[type=submit]").click()')
            for i in range(12):
                time.sleep(2)
                url = sb.get_current_url()
                print("E after submit t=%ds url=%s" % (2 * (i + 1), url[:90]), flush=True)
                if "/login" not in url:
                    break
            try:
                txt = sb.get_text("body")
                print("E final body:", txt[:260].replace("\n", " | "), flush=True)
                sb.save_screenshot("output/screenshots/dbg4_after_submit.png")
            except Exception as e:
                print("E final read fail:", repr(e), flush=True)
        else:
            print("E token not obtained", flush=True)


if __name__ == "__main__":
    main()
