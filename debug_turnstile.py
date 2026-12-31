#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断3：列出登录页加载的 JS 分块，抓取含 turnstile 的代码片段，定位登录 API。"""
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
        names = cdp_eval(sb, "JSON.stringify(performance.getEntriesByType('resource').map(function(e){return e.name;}).filter(function(n){return /\\.js(\\?|$)/.test(n);}))")
        print("JS_FILES:", names, flush=True)
        js = (
            "(async function(){var urls=JSON.parse(" + json.dumps(names) + ");var out=[];"
            "for (var i=0;i<urls.length;i++){try{var r=await fetch(urls[i]);var t=await r.text();"
            "var low=t.toLowerCase();var idx=low.indexOf('turnstile');"
            "if(idx>=0){out.push('FILE '+urls[i]+' len='+t.length);var pos=-1,n=0;while((pos=low.indexOf('turnstile',pos+1))>=0&&n<4){out.push('  ...'+t.slice(Math.max(0,pos-160),pos+200).replace(/\\s+/g,' '));n++;}"
            "var p2=t.indexOf('Logging in');"
            "if(p2>=0){out.push('  LOGGING: '+t.slice(Math.max(0,p2-900),p2+500).replace(/\\s+/g,' '));}"
            "var p3=t.indexOf('/client/login');if(p3>=0){out.push('  LOGINURL: '+t.slice(Math.max(0,p3-300),p3+300).replace(/\\s+/g,' '));}"
            "}}catch(e){out.push('ERR '+urls[i]+' '+e);}}return out.join('\\n');})()"
        )
        print("SNIPS:", (cdp_eval(sb, js, True) or "")[:14000], flush=True)


if __name__ == "__main__":
    main()
