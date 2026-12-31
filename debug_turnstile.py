#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断2：打印入口 JS 全文 + 拦截 XHR 观察点击登录后发出的请求。"""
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
            "(async function(){var r=await fetch(" + json.dumps(src) + ");var t=await r.text();return t;})()"
        )
        print("ENTRY_JS:", (cdp_eval(sb, js_bundle, True) or "")[:5200], flush=True)

        hook = (
            "window.__calls=[];"
            "(function(){var oo=XMLHttpRequest.prototype.open, os=XMLHttpRequest.prototype.send;"
            "XMLHttpRequest.prototype.open=function(m,u){this.__m=m;this.__u=u;return oo.apply(this,arguments);};"
            "XMLHttpRequest.prototype.send=function(b){window.__calls.push(['XREQ',this.__m,this.__u,String(b).slice(0,300)]);"
            "var x=this;x.addEventListener('load',function(){window.__calls.push(['XRESP',x.status,String(x.responseText).slice(0,400)]);});"
            "x.addEventListener('error',function(){window.__calls.push(['XERR',x.status]);});return os.apply(this,arguments);};"
            "var of=window.fetch;window.fetch=function(){var a=arguments;window.__calls.push(['FREQ',String(a[0]),a[1]&&a[1].method,a[1]&&String(a[1].body).slice(0,300)]);"
            "var p=of.apply(this,a);p.then(function(r){r.clone().text().then(function(t){window.__calls.push(['FRESP',r.status,t.slice(0,400)]);}).catch(function(e){});}).catch(function(e){window.__calls.push(['FERR',String(e)]);});return p;};"
            "})();'ok'"
        )
        print("HOOK:", cdp_eval(sb, hook), flush=True)
        sb.type("input#login-email", email)
        time.sleep(0.4)
        sb.type("input#login-password", password)
        time.sleep(0.4)
        print("N perf before:", cdp_eval(sb, "performance.getEntriesByType('resource').length"), flush=True)
        sb.click("button.auth-submit")
        time.sleep(6)
        print("CALLS:", str(cdp_eval(sb, "JSON.stringify(window.__calls)"))[:3000], flush=True)
        print("PERF AFTER:", str(cdp_eval(sb, "JSON.stringify(performance.getEntriesByType('resource').slice(-8).map(function(e){return e.name;}))"))[:1500], flush=True)
        print("BUTTON TEXT:", cdp_eval(sb, "(document.querySelector('button.auth-submit')||{}).innerText"), flush=True)
        print("MSG:", cdp_eval(sb, "(document.querySelector('.auth-error,.auth-msg,[class*=error],[role=alert]')||{}).innerText"), flush=True)
        print("URL NOW:", sb.get_current_url(), flush=True)
        sb.save_screenshot("output/screenshots/F_after.png")


if __name__ == "__main__":
    main()
