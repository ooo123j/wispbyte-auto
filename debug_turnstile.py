#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断5：查看登录 API 的请求格式，并测试不带/伪造 Turnstile token 直接调用登录接口的响应。"""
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
            "(async function(){var out=[];var t=await (await fetch('https://wispbyte.com/client/app/assets/root-CHzmbE5k.js')).text();"
            "var i=t.indexOf('/client/api/auth/login');out.push('CTX: '+t.slice(Math.max(0,i-500),i+300).replace(/\\s+/g,' '));"
            "var E=" + json.dumps(email) + ",P=" + json.dumps(password) + ";"
            "async function tryPost(label,url,opts){try{var r=await fetch(url,opts);var tx=await r.text();out.push(label+' status='+r.status+' body='+tx.slice(0,500));}catch(e){out.push(label+' ERR '+e);}}"
            "var H={'content-type':'application/json'};"
            "await tryPost('JSON-empty','/client/api/auth/login',{method:'POST',headers:H,credentials:'include',body:JSON.stringify({email:E,password:P,captcha:''})});"
            "await tryPost('JSON-fake','/client/api/auth/login',{method:'POST',headers:H,credentials:'include',body:JSON.stringify({email:E,password:P,captcha:'XXXX.DUMMY.TOKEN.XXXX'})});"
            "await tryPost('FORM-empty','/client/api/auth/login',{method:'POST',credentials:'include',headers:{'content-type':'application/x-www-form-urlencoded'},body:'email='+encodeURIComponent(E)+'&password='+encodeURIComponent(P)+'&captcha='});"
            "out.push('COOKIES: '+document.cookie);return out.join('\\n');})()"
        )
        print("OUT:", (cdp_eval(sb, js, True) or "")[:6000], flush=True)
        time.sleep(2)
        print("URL NOW:", sb.get_current_url(), flush=True)
        print("PAGE TEXT:", (cdp_eval(sb, "document.body.innerText") or "")[:300].replace("\n", " | "), flush=True)


if __name__ == "__main__":
    main()
