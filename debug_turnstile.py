#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断：检查登录表单结构与直接 fetch 提交（不带 Turnstile token）的响应。"""
import json
import os
import time

from seleniumbase import SB

URL = "https://wispbyte.com/client/login"


def cdp_eval(sb, expr, await_promise=False):
    r = sb.driver.execute_cdp_cmd("Runtime.evaluate", {
        "expression": expr, "returnByValue": True, "awaitPromise": await_promise})
    if "exceptionDetails" in r:
        return {"exception": str(r["exceptionDetails"])[:800]}
    return r.get("result", {}).get("value")


def main():
    raw = os.environ.get("WISPBYTE_1", "")
    email, password = [x.strip() for x in raw.split("-----", 1)]
    with SB(uc=True, headless=False, chromium_arg="--enable-unsafe-swiftshader") as sb:
        sb.uc_open_with_reconnect(URL, reconnect_time=8)
        time.sleep(4)
        sb.wait_for_element_visible("input#login-email", timeout=15)
        print("FOUND FORM", flush=True)
        print("FORM:", cdp_eval(sb, "JSON.stringify({action: (document.querySelector('form')||{}).action, method:(document.querySelector('form')||{}).method, html:(document.querySelector('form')||{}).outerHTML})")[:3500], flush=True)
        print("SCRIPTS:", cdp_eval(sb, "JSON.stringify(Array.from(document.scripts).map(function(s){return s.src || ('INLINE:' + (s.textContent||'').slice(0,120).replace(/\\s+/g,' '));}))")[:1500], flush=True)
        inline = cdp_eval(sb, "Array.from(document.scripts).filter(function(s){return !s.src && /fetch|login|submit|turnstile/i.test(s.textContent||'');}).map(function(s){return s.textContent;}).join('\\n/*----*/\\n')") or ""
        print("INLINE_LEN:", len(inline), flush=True)
        print("INLINE:", inline[:6000], flush=True)

        # 尝试不带 token 的直接 fetch 提交
        js = (
            "var f=document.querySelector('form');"
            "var fd=new FormData(f);"
            "var ts=document.querySelector('input[name=\"cf-turnstile-response\"]');"
            "if(ts){fd.set(ts.name,'');}"
            "f.querySelectorAll('input,textarea,select').forEach(function(el){if(el.name && !fd.has(el.name)) fd.set(el.name, el.value);});"
            "return fetch(f.action||location.href,{method:'POST',body:fd,credentials:'include',redirect:'manual'}).then(function(r){return r.text().then(function(t){return JSON.stringify({status:r.status,type:r.type,url:r.url,loc:r.headers.get('location'),ct:r.headers.get('content-type'),body:t.slice(0,600)});});}).catch(function(e){return 'ERR:'+e;});"
        )
        print("FETCH RESULT:", cdp_eval(sb, js, await_promise=True), flush=True)
        # 查看当前 cookie 与最终页面
        print("COOKIES:", cdp_eval(sb, "document.cookie")[:500], flush=True)
        time.sleep(2)
        print("URL NOW:", sb.get_current_url(), flush=True)
        sb.save_screenshot("output/screenshots/F_after.png")


if __name__ == "__main__":
    main()
