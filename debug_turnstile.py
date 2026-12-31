#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""macOS runner 测试：真实 GPU 的 Chrome 下 Turnstile 是否能通过（CDP 坐标点击复选框）。"""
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
  ua: navigator.userAgent,
  plat: navigator.platform,
  gl: gl ? (dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'ctx') : 'none',
  glv: gl ? gl.getParameter(gl.VERSION) : 'none',
  plugins: navigator.plugins ? navigator.plugins.length : -1,
  langs: navigator.languages
});
"""


def cdp_token(sb):
    r = sb.driver.execute_cdp_cmd("Runtime.evaluate", {
        "expression": "JSON.stringify({t:(document.querySelector('input[name=\"cf-turnstile-response\"]')||{}).value ? document.querySelector('input[name=\"cf-turnstile-response\"]').value.length : 0, e:(document.body.innerText||'').indexOf('human check')>=0})",
        "returnByValue": True})
    try:
        return json.loads(r.get("result", {}).get("value", "{}"))
    except Exception:
        return {"t": -1, "e": True}


def main():
    raw = os.environ.get("WISPBYTE_1", "")
    email, password = [x.strip() for x in raw.split("-----", 1)]
    os.makedirs("output/screenshots", exist_ok=True)
    with SB(uc=True, headless=False) as sb:
        sb.uc_open_with_reconnect(URL, reconnect_time=8)
        time.sleep(4)
        sb.wait_for_element_visible("input#login-email", timeout=20)
        print("M found form", flush=True)
        sb.type("input#login-email", email)
        time.sleep(0.5)
        sb.type("input#login-password", password)
        time.sleep(0.5)
        time.sleep(10)
        print("M fp:", sb.execute_script(FP_JS), flush=True)
        info = sb.execute_script(RECT_JS)
        print("M rect:", info, flush=True)
        sb.save_screenshot("output/screenshots/M_before.png")
        rect = json.loads(info)
        st = cdp_token(sb)
        print("M before click state:", st, flush=True)
        if st.get("t", 0) < 20 and "left" in rect:
            vx = rect["left"] + 19.5
            vy = rect["top"] + 32.0
            sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": vx - 60, "y": vy + 20, "button": "none", "buttons": 0})
            time.sleep(0.2)
            sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": vx, "y": vy, "button": "none", "buttons": 0})
            time.sleep(0.2)
            sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {"type": "mousePressed", "x": vx, "y": vy, "button": "left", "buttons": 1, "clickCount": 1})
            time.sleep(0.1)
            sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": vx, "y": vy, "button": "left", "buttons": 0, "clickCount": 1})
            print("M cdp clicked", vx, vy, flush=True)
        tok = 0
        for i in range(16):
            time.sleep(1.5)
            st = cdp_token(sb)
            tok = st.get("t", 0)
            print("M t=%.1fs token=%s err=%s" % (1.5 * (i + 1), tok, st.get("e")), flush=True)
            if tok and tok > 20:
                break
        sb.save_screenshot("output/screenshots/M_after.png")
        if tok and tok > 20:
            print("M TOKEN SOLVED", flush=True)
            try:
                sb.click("button.auth-submit")
            except Exception:
                sb.execute_script('document.querySelector("button[type=submit]").click()')
            for i in range(12):
                time.sleep(1)
                if "/login" not in sb.get_current_url():
                    break
            print("M url now:", sb.get_current_url(), flush=True)
            sb.save_screenshot("output/screenshots/M_dashboard.png")
        print("M done", flush=True)


if __name__ == "__main__":
    main()
