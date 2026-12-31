#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断：抓取前端 bundle 中与登录/turnstile 相关的代码片段，并观察提交表单时前端发出的请求。"""
import json
import os
import time

from seleniumbase import SB

URL = "https://wispbyte.com/client/login"


def cdp_eval(sb, expr, await_promise=False):
    r = sb.driver.execute_cdp_cmd("Runtime.evaluate", {
        "expression": expr, "returnByValue": True, "awaitPromise": await_promise})
    if "exceptionDetails" in r:
        return "EXC:" + str(r["exceptionDetails"])[:600]
    return r.get("result", {}).get("value")


def main():
    raw = os.environ.get("WISPBYTE_1", "")
    email, password = [x.strip() for x in raw.split("-----", 1)]
    with SB(uc=True, headless=False, chromium_arg="--enable-unsafe-swiftshader") as sb:
        sb.uc_open_with_reconnect(URL, reconnect_time=8)
        time.sleep(4)
        sb.wait_for_element_visible("input#login-email", timeout=15)
        src = "https://wispbyte.com/client/app/assets/index-C5LZAT6j.js"
        js_bundle = (
            "(async function(){var r=await fetch(" + json.dumps(src) + ");var t=await r.text();"
            "var out={len:t.length,snips:[]};var kws=['turnstile','/auth','login','fetch(','api/'];"
            "kws.forEach(function(kw){var i=-1,n=0;while((i=t.indexOf(kw,i+1))>=0 && n<8){out.snips.push(kw+' :: '+t.slice(Math.max(0,i-140), i+180));n++;}});"
            "return JSON.stringify(out);})()"
        )
        print("BUNDLE:", cdp_eval(sb, js_bundle, True)[:12000], flush=True)

        # hook fetch + XHR 后点击提交（token 为空）
        hook = (
            "window.__calls=[];window.__of=window.fetch;window.fetch=function(){var a=arguments;"
            "window.__calls.push(['REQ',String(a[0]),a[1]&&a[1].method,a[1]&&String(a[1].body).slice(0,300)]);"
            "var p=window.__of.apply(this,a);p.then(function(r){r.clone().text().then(function(t){window.__calls.push(['RESP',r.status,t.slice(0,400)]);}).catch(function(e){});}).catch(function(e){window.__calls.push(['ERR',String(e)]);});return p;};'ok'"
        )
        print("HOOK:", cdp_eval(sb, hook), flush=True)
        sb.type("input#login-email", email)
        time.sleep(0.4)
        sb.type("input#login-password", password)
        time.sleep(0.4)
        sb.click("button.auth-submit")
        time.sleep(6)
        print("CALLS:", str(cdp_eval(sb, "JSON.stringify(window.__calls)"))[:3000], flush=True)
        print("URL NOW:", sb.get_current_url(), flush=True)
        print("PAGE TEXT:", (cdp_eval(sb, "document.body.innerText") or "")[:800].replace("\n", " | "), flush=True)
        sb.save_screenshot("output/screenshots/F_after.png")


if __name__ == "__main__":
    main()
