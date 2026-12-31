#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断 Wispbyte 登录页 Turnstile：填完邮箱密码后各时间点状态。"""
import os
import tempfile
import time

from seleniumbase import SB

URL = "https://wispbyte.com/client/login"

PROBE_JS = r"""
var inp = document.querySelector('input[name="cf-turnstile-response"]');
var iframes = Array.from(document.querySelectorAll('iframe')).map(function(f){
  return {src: (f.src || '').slice(0, 110), w: f.width, h: f.height};
});
var text = (document.body.innerText || '').replace(/\n+/g, ' | ');
return JSON.stringify({
  tlen: inp ? inp.value.length : -1,
  ts: typeof window.turnstile,
  err: text.indexOf('human check') >= 0 || text.indexOf('couldn') >= 0,
  text: text.slice(0, 260),
  iframes: iframes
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
    print("C: email masked:", email[:2] + "***@" + email.split("@")[-1], flush=True)
    udd = tempfile.mkdtemp(prefix="wisp_dbgc_")
    with SB(uc=True, headless=False, locale="en",
            user_data_dir=udd,
            chromium_arg="--disable-blink-features=AutomationControlled") as sb:
        sb.uc_open_with_reconnect(URL, reconnect_time=10)
        time.sleep(4)
        sb.wait_for_element_visible("input#login-email", timeout=15)
        print("C found login form", flush=True)
        try:
            print("C before type:", sb.execute_script(PROBE_JS)[:700], flush=True)
        except Exception as e:
            print("C probe before fail:", e, flush=True)
        sb.type("input#login-email", email)
        time.sleep(0.5)
        sb.type("input#login-password", password)
        time.sleep(0.5)
        try:
            print("C right after type:", sb.execute_script(PROBE_JS)[:700], flush=True)
        except Exception as e:
            print("C probe after fail:", e, flush=True)
        for i in range(10):
            time.sleep(3)
            try:
                print("C t=%ds:" % (3 * (i + 1)), sb.execute_script(PROBE_JS)[:700], flush=True)
            except Exception as e:
                print("C probe t=%ds fail:" % (3 * (i + 1)), e, flush=True)
        # 如果 30 秒还没过，就调用一次 SeleniumBase 的点击，看之后状态
        try:
            tok = sb.execute_script('var el=document.querySelector(\'input[name="cf-turnstile-response"]\'); return el ? el.value.length : -1;')
            print("C token_len before click:", tok, flush=True)
            if not tok:
                try:
                    sb.uc_gui_click_captcha()
                    print("C uc_gui_click_captcha returned", flush=True)
                except Exception as e:
                    print("C uc_gui_click_captcha error:", repr(e), flush=True)
                for i in range(5):
                    time.sleep(3)
                    print("C after-click t=%ds:" % (3 * (i + 1)), sb.execute_script(PROBE_JS)[:700], flush=True)
        except Exception as e:
            print("C click phase fail:", repr(e), flush=True)


if __name__ == "__main__":
    main()
