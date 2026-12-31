#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断 Wispbyte 登录页 Turnstile：不点击，观察 30 秒内页面状态与页面自身回调。"""
import json
import os
import tempfile
import time

from seleniumbase import SB

URL = "https://wispbyte.com/client/login"

PROBE_JS = r"""
var inp = document.querySelector('input[name="cf-turnstile-response"]');
var btn = document.querySelector('button.auth-submit');
var text = (document.body.innerText || '').replace(/\n+/g, ' | ');
var cand = document.querySelectorAll('.cf-turnstile, [class*="turnstile"], [id*="turnstile"], [class*="captcha"]');
var candInfo = Array.from(cand).slice(0, 6).map(function(e){ return e.tagName + '.' + (e.className || '') + '#' + (e.id || '') + '<' + (e.innerHTML || '').replace(/\s+/g, ' ').slice(0, 180) + '>'; });
return JSON.stringify({
  tlen: inp ? inp.value.length : -1,
  inpAttrs: inp ? {name: inp.name, id: inp.id, cls: inp.className, parent: inp.parentElement ? inp.parentElement.className : ''} : null,
  btnDisabled: btn ? btn.disabled : null,
  btnText: btn ? (btn.textContent || '').trim().slice(0, 30) : null,
  err: text.indexOf('human check') >= 0,
  text: text.slice(180, 420),
  cand: candInfo
});
"""


def main():
    raw = os.environ.get("WISPBYTE_1", "")
    if "-----" not in raw:
        print("no WISPBYTE_1 env, abort", flush=True)
        return
    email, password = raw.split("-----", 1)
    email = email.strip()
    password = password.strip()
    udd = tempfile.mkdtemp(prefix="wisp_dbgc2_")
    with SB(uc=True, headless=False, locale="en",
            user_data_dir=udd,
            chromium_arg="--disable-blink-features=AutomationControlled") as sb:
        sb.uc_open_with_reconnect(URL, reconnect_time=10)
        time.sleep(4)
        sb.wait_for_element_visible("input#login-email", timeout=15)
        print("C2 found login form", flush=True)
        sb.type("input#login-email", email)
        time.sleep(0.5)
        sb.type("input#login-password", password)
        time.sleep(0.5)
        try:
            src = sb.execute_script("return (window.__wispLoginTurnstileOnload || '').toString();")
            print("C2 onload func:", str(src)[:1500], flush=True)
            gs = sb.execute_script("return Object.keys(window).filter(function(k){return /turnstile|wisp/i.test(k);}).slice(0,20);")
            print("C2 window keys:", gs, flush=True)
        except Exception as e:
            print("C2 func dump fail:", repr(e), flush=True)
        for i in range(6):
            time.sleep(5)
            try:
                info = sb.execute_script(PROBE_JS)
                print("C2 t=%ds:" % (5 * (i + 1)), str(info)[:1100], flush=True)
            except Exception as e:
                print("C2 probe t=%ds fail:" % (5 * (i + 1)), repr(e), flush=True)
        try:
            os.makedirs("output/screenshots", exist_ok=True)
            sb.save_screenshot("output/screenshots/debug_before_click.png")
            print("C2 saved screenshot output/screenshots/debug_before_click.png", flush=True)
        except Exception as e:
            print("C2 screenshot fail:", repr(e), flush=True)
        try:
            # Try turnstile API: getResponse / getWidgetId? just print keys of window.turnstile
            api = sb.execute_script("return {keys: Object.keys(window.turnstile || {}), resp: (function(){try{return window.turnstile.getResponse ? (window.turnstile.getResponse()||'').length : -1;}catch(e){return 'ERR '+e;}})()};")
            print("C2 turnstile api:", json.dumps(api, ensure_ascii=True)[:600], flush=True)
        except Exception as e:
            print("C2 api fail:", repr(e), flush=True)


if __name__ == "__main__":
    main()
