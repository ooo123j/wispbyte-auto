#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试：启用 SwiftShader 软件 WebGL（--enable-unsafe-swiftshader）后 Turnstile 是否通过。"""
import json
import os
import time

from seleniumbase import SB

URL = "https://wispbyte.com/client/login"

RECT_JS = r"""
var host = document.querySelector('.auth-captcha > div');
if (!host) return JSON.stringify({missing: true});
var r = host.getBoundingClientRect();
return JSON.stringify({left: r.left, top: r.top, width: r.width, height: r.height});
"""

FP_JS = r"""
var gl = document.createElement('canvas').getContext('webgl');
var dbg = gl ? gl.getExtension('WEBGL_debug_renderer_info') : null;
return JSON.stringify({
  wd: navigator.webdriver,
  gl: gl ? (dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'ctx') : 'none',
  glv: gl ? gl.getParameter(gl.VERSION) : 'none',
  keys: Object.keys(window).filter(function(k){ return /cdc|selenium|webdriver|playwright/i.test(k); }).slice(0, 10)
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


def main():
    raw = os.environ.get("WISPBYTE_1", "")
    email, password = [x.strip() for x in raw.split("-----", 1)]
    os.makedirs("output/screenshots", exist_ok=True)
    with SB(uc=True, headless=False,
            chromium_arg="--enable-unsafe-swiftshader") as sb:
        sb.uc_open_with_reconnect(URL, reconnect_time=8)
        time.sleep(4)
        sb.wait_for_element_visible("input#login-email", timeout=15)
        print("I found form", flush=True)
        sb.type("input#login-email", email)
        time.sleep(0.5)
        sb.type("input#login-password", password)
        time.sleep(0.5)
        time.sleep(8)
        print("I fp:", sb.execute_script(FP_JS), flush=True)
        info = sb.execute_script(RECT_JS)
        print("I rect:", info, flush=True)
        rect = json.loads(info)
        sb.save_screenshot("output/screenshots/I_before.png")
        vx = rect["left"] + 19.5
        vy = rect["top"] + 32.0
        sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": vx, "y": vy, "button": "none", "buttons": 0})
        time.sleep(0.25)
        sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {"type": "mousePressed", "x": vx, "y": vy, "button": "left", "buttons": 1, "clickCount": 1})
        time.sleep(0.11)
        sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": vx, "y": vy, "button": "left", "buttons": 0, "clickCount": 1})
        print("I cdp clicked", vx, vy, flush=True)
        tok = 0
        for i in range(14):
            time.sleep(1.5)
            tok = token_len(sb)
            print("I t=%.1fs token=%s err=%s" % (1.5 * (i + 1), tok, err_shown(sb)), flush=True)
            if tok and tok > 20:
                break
        sb.save_screenshot("output/screenshots/I_after.png")
        print("I done token=", tok, flush=True)


if __name__ == "__main__":
    main()
