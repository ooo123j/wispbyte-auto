#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断 Turnstile 点击后报什么错：在登录页里自建一个同 sitekey 的 Widget 并捕获 error-callback 错误码。"""
import json
import os
import tempfile
import time

from seleniumbase import SB

URL = "https://wispbyte.com/client/login"

STEP1 = "return JSON.stringify({ts: typeof window.turnstile, keys: window.turnstile ? Object.keys(window.turnstile) : [], focus: document.hasFocus()});"

STEP2 = r"""
try {
  var old = document.getElementById('dbg-ts');
  if (old) old.remove();
  var d = document.createElement('div');
  d.id = 'dbg-ts';
  d.style.cssText = 'position:fixed;left:20px;top:20px;width:300px;height:70px;z-index:2147483647;background:#000;';
  document.body.appendChild(d);
  return 'appended: ' + d.getBoundingClientRect().width + 'x' + d.getBoundingClientRect().height;
} catch(e) { return 'ERR ' + e; }
"""

STEP3 = r"""
try {
  window.__tsEvents = [];
  window.__tsToken = '';
  window.__tsCb = {
    callback: function(t){ window.__tsEvents.push('callback:' + (t||'').length); window.__tsToken = t || ''; },
    'error-callback': function(code){ window.__tsEvents.push('error:' + code); return true; },
    'unsupported-callback': function(){ window.__tsEvents.push('unsupported'); },
    'timeout-callback': function(){ window.__tsEvents.push('timeout'); },
    'expired-callback': function(){ window.__tsEvents.push('expired'); },
    'before-interactive-callback': function(){ window.__tsEvents.push('before-interactive'); },
    'after-interactive-callback': function(){ window.__tsEvents.push('after-interactive'); }
  };
  window.__tsCb.sitekey = '0x4AAAAAABT6wll55Cy1WYrA';
  var id = window.turnstile.render('#dbg-ts', window.__tsCb);
  window.__tsWidget = id;
  return 'id=' + id + ' typeof=' + (typeof id) + ' html=' + document.getElementById('dbg-ts').innerHTML.slice(0, 200);
} catch(e) { return 'ERR ' + e + ' stack ' + (e && e.stack); }
"""

CHECK_JS = r"""
var host = document.querySelector('#dbg-ts > div');
var r = host ? host.getBoundingClientRect() : null;
var box = document.getElementById('dbg-ts');
var br = box ? box.getBoundingClientRect() : null;
return JSON.stringify({
  events: window.__tsEvents || [],
  tokenLen: (window.__tsToken || '').length,
  resp: (function(){ try { return (window.turnstile.getResponse(window.__tsWidget) || '').length; } catch(e){ return 'ERR ' + e; } })(),
  rect: r ? {left: r.left, top: r.top, width: r.width, height: r.height} : null,
  box: br ? {left: br.left, top: br.top, width: br.width, height: br.height} : null,
  html: box ? box.innerHTML.slice(0, 250) : null
});
"""


def main():
    raw = os.environ.get("WISPBYTE_1", "")
    udd = tempfile.mkdtemp(prefix="wisp_dbg5b_")
    email = password = ""
    if "-----" in raw:
        email, password = [x.strip() for x in raw.split("-----", 1)]
    with SB(uc=True, headless=False, locale="en",
            user_data_dir=udd,
            chromium_arg="--disable-blink-features=AutomationControlled") as sb:
        sb.uc_open_with_reconnect(URL, reconnect_time=10)
        time.sleep(4)
        sb.wait_for_element_visible("input#login-email", timeout=15)
        print("F found login form", flush=True)
        if email:
            sb.type("input#login-email", email)
            time.sleep(0.5)
            sb.type("input#login-password", password)
            time.sleep(0.5)
        time.sleep(8)
        print("F step1:", sb.execute_script(STEP1), flush=True)
        print("F step2:", sb.execute_script(STEP2), flush=True)
        print("F step3:", sb.execute_script(STEP3), flush=True)
        time.sleep(6)
        print("F before click:", sb.execute_script(CHECK_JS), flush=True)
        # 我们的 widget 固定在视口 (20,20)，300x70；复选框中心约为 (20+19.5, 20+32)
        vx, vy = 39.5, 52.0
        try:
            sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
                "type": "mouseMoved", "x": vx, "y": vy, "button": "none", "buttons": 0})
            time.sleep(0.2)
            sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
                "type": "mousePressed", "x": vx, "y": vy, "button": "left", "buttons": 1, "clickCount": 1})
            time.sleep(0.12)
            sb.driver.execute_cdp_cmd("Input.dispatchMouseEvent", {
                "type": "mouseReleased", "x": vx, "y": vy, "button": "left", "buttons": 0, "clickCount": 1})
            print("F CDP clicked at", vx, vy, flush=True)
        except Exception as e:
            print("F click fail:", repr(e), flush=True)
        for i in range(10):
            time.sleep(2)
            print("F t=%ds:" % (2 * (i + 1)), sb.execute_script(CHECK_JS)[:600], flush=True)
        try:
            os.makedirs("output/screenshots", exist_ok=True)
            sb.save_screenshot("output/screenshots/dbg5_after.png")
            print("F saved shot", flush=True)
        except Exception as e:
            print("F shot fail:", repr(e), flush=True)


if __name__ == "__main__":
    main()
