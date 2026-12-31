#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断4：列出前端所有 /client/api/ 接口，并打印 AuthApp 中登录提交相关代码。"""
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
        js = (
            "(async function(){var files=['https://wispbyte.com/client/app/assets/AuthApp-CZRJpqZF.js','https://wispbyte.com/client/app/assets/root-CHzmbE5k.js'];var out=[];"
            "for (var f of files){var t=await (await fetch(f)).text();var re=/\\/client\\/api\\/[a-zA-Z0-9\\/_-]+/g;var m;var set={};"
            "while((m=re.exec(t))){set[m[0]]=1;}out.push('ENDPOINTS '+f.split('/').pop()+': '+Object.keys(set).join(' '));"
            "if(f.indexOf('AuthApp')>=0){var kws=['onSubmit','signIn','password:','verifyPassword','login(','/client/api/'];"
            "kws.forEach(function(kw){var i=-1,n=0;while((i=t.indexOf(kw,i+1))>=0&&n<2){out.push('--'+kw+'@'+i+': '+t.slice(Math.max(0,i-500),i+700).replace(/\\s+/g,' '));n++;}});}"
            "}return out.join('\\n');})()"
        )
        print("OUT:", (cdp_eval(sb, js, True) or "")[:16000], flush=True)
        sb.save_screenshot("output/screenshots/pre.png")
        try:
            sb.uc_open_with_reconnect("https://debug.challenges.cloudflare.com/", reconnect_time=8)
            time.sleep(8)
            print("COMPAT TEXT:", (cdp_eval(sb, "document.body.innerText") or "")[:3000].replace("\n", " | "), flush=True)
            sb.save_screenshot("output/screenshots/compat.png")
        except Exception as e:
            print("COMPAT ERR:", e, flush=True)


if __name__ == "__main__":
    main()
