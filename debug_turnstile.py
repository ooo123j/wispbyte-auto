#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对比测试：SeleniumBase 最小参数（同 uzx-v）下点击 Turnstile 是否仍 600010。"""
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
return JSON.stringify({left: r.left, top: r.top, width: r.width, height: r.height, innerW: window.innerWidth, innerH: window.innerHeight});
"""

FP_JS = r"""
var gl = document.createElement('canvas').getContext('webgl');
var dbg = gl ? gl.getExtension('WEBGL_debug_renderer_info') : null;
return JSON.stringify({
  wd: navigator.webdriver,
  langs: navigator.languages,
  plugins: navigator.plugins.length,
  ua: navigator.userAgent,
  scr: [screen.width, screen.height],
  win: [window.innerWidth, window.innerHeight, window.outerWidth, window.outerHeight],
  gl: gl ? (dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'ctx') : 'none',
  keys: Object.keys(window).filter(function(k){ return /cdc|selenium|webdriver|playwright/i.test(k); }).slice(0, 10),
  focus: document.hasFocus()
});
"""


def token_len(sb):
    try:
        return int(sb.execute_script(
            'var el=document.querySelector(\'input[name="cf-turnstile-response"]\');'
            'return el ? el.value.length : -1;'))
    except Exception:
        return -999


def err_shown(sb):
    try:
        return bool(sb.execute_script("return (document.body.innerText||'').indexOf('human check') >= 0;"))
    except Exception:
        return True


def run(label, click_mode, **kwargs):
    print("=" * 25, label, "=" * 25, flush=True)
    raw = os.environ.get("WISPBYTE_1", "")
    email, password = [x.strip() for x in raw.split("-----", 1)]
    try:
        with SB(**kwargs) as sb:
            sb.uc_open_with_reconnect(URL, reconnect_time=8)
            time.sleep(4)
            sb.wait_for_element_visible("input#login-email", timeout=15)
            print(label, "found form", flush=True)
            sb.type("input#login-email", email)
            time.sleep(0.5)
            sb.type("input#login-password", password)
            time.sleep(0.5)
            time.sleep(8)
            print(label, "fp:", sb.execute_script(FP_JS), flush=True)
            info = sb.execute_script(RECT_JS)
            print(label, "rect:", info, flush=True)
            rect = json.loads(info)
            os.makedirs("output/screenshots", exist_ok=True)
            sb.save_screenshot("output/screenshots/%s_before.png" % label)
            if click_mode == "cdp":
                vx = rect["left"] + 19.5
                vy = rect["top"] + 32.0
                sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": vx, "y": vy, "button": "none", "buttons": 0})
                time.sleep(0.25)
                sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {"type": "mousePressed", "x": vx, "y": vy, "button": "left", "buttons": 1, "clickCount": 1})
                time.sleep(0.11)
                sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": vx, "y": vy, "button": "left", "buttons": 0, "clickCount": 1})
                print(label, "cdp clicked", vx, vy, flush=True)
            elif click_mode == "gui":
                import pyautogui
                win = sb.driver.get_window_rect()
                cx = win["x"] + rect["left"] + 19.5
                cy = win["y"] + win["height"] - rect["innerH"] + rect["top"] + 32.0
                print(label, "win:", win, "gui click:", cx, cy, flush=True)
                pyautogui.moveTo(cx, cy, 0.25)
                time.sleep(0.2)
                pyautogui.click()
                print(label, "gui clicked", flush=True)
            for i in range(10):
                time.sleep(1.5)
                tok = token_len(sb)
                print(label, "t=%.1fs token=%s err=%s" % (1.5 * (i + 1), tok, err_shown(sb)), flush=True)
                if tok and tok > 20:
                    break
            sb.save_screenshot("output/screenshots/%s_after.png" % label)
    except Exception as e:
        print(label, "OUTER ERR:", repr(e), flush=True)


def main():
    run("G_uzx_cdp", "cdp", uc=True, headless=False)
    run("H_uzx_gui", "gui", uc=True, headless=False)


if __name__ == "__main__":
    main()
