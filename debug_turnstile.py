#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断 Wispbyte 登录页 Turnstile 在 SeleniumBase UC 模式下为何加载失败。"""
import json
import os
import tempfile
import time

from seleniumbase import SB

URL = "https://wispbyte.com/client/login"

PROBE_JS = r"""
var res = performance.getEntriesByType('resource').filter(function(r){
  return /cloudflare|turnstile|challenge/i.test(r.name);
}).map(function(r){
  return {name: r.name.slice(0, 130), size: r.transferSize, dur: Math.round(r.duration), init: r.initiatorType};
});
var iframes = Array.from(document.querySelectorAll('iframe')).map(function(f){
  return {src: (f.src || '').slice(0, 130), w: f.width, h: f.height};
});
var scripts = Array.from(document.querySelectorAll('script[src*="cloudflare"]')).map(function(s){
  return {src: s.src.slice(0, 130), defer: s.defer, async: s.async};
});
return JSON.stringify({
  url: location.href,
  text: (document.body.innerText || '').replace(/\n+/g, ' | ').slice(0, 500),
  ts: typeof window.turnstile,
  onload: typeof window.__wispLoginTurnstileOnload,
  iframes: iframes,
  scripts: scripts,
  res: res
});
"""


def probe(label, **kwargs):
    print("=" * 30, label, "=" * 30, flush=True)
    try:
        with SB(**kwargs) as sb:
            sb.uc_open_with_reconnect(URL, reconnect_time=10)
            time.sleep(5)
            try:
                sb.wait_for_element_visible("input#login-email", timeout=15)
                print(label, "found login form", flush=True)
            except Exception as e:
                print(label, "no login form:", e, flush=True)
            time.sleep(18)
            try:
                info = sb.execute_script(PROBE_JS)
                print(label, "INFO", str(info)[:2500], flush=True)
            except Exception as e:
                print(label, "INFO fail:", e, flush=True)
            try:
                st = sb.execute_async_script(r"""
                  var cb = arguments[arguments.length - 1];
                  fetch('https://challenges.cloudflare.com/turnstile/v0/api.js?probe=1', {cache: 'no-store'})
                    .then(function(r){ cb('status ' + r.status + ' len ' + r.headers.get('content-length')); })
                    .catch(function(e){ cb('ERR ' + e); });
                """)
                print(label, "PAGE_FETCH", st, flush=True)
            except Exception as e:
                print(label, "PAGE_FETCH fail:", e, flush=True)
            try:
                logs = sb.driver.get_log("browser")
                tail = [l for l in logs[-30:]]
                print(label, "CONSOLE", json.dumps(tail, ensure_ascii=True)[:1800], flush=True)
            except Exception as e:
                print(label, "CONSOLE fail:", e, flush=True)
    except Exception as e:
        print(label, "OUTER ERROR:", repr(e), flush=True)


def main():
    # 变体 A：与 main.py 当前完全一致的参数
    udd = tempfile.mkdtemp(prefix="wisp_dbg_")
    probe("A_main_style", uc=True, headless=False, locale="en",
          user_data_dir=udd,
          chromium_arg="--disable-blink-features=AutomationControlled")
    # 变体 B：uzx-v 风格，只传 uc/headless
    probe("B_uzx_style", uc=True, headless=False)


if __name__ == "__main__":
    main()
