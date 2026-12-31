#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试：用 Camoufox（反检测 Firefox，humanize + disable_coop）打开 Wispbyte 登录页并点击 Turnstile 复选框。"""
import json
import os
import time

from camoufox.sync_api import Camoufox

URL = "https://wispbyte.com/client/login"


def token_len(page):
    try:
        return int(page.evaluate(
            "() => { var el=document.querySelector('input[name=\"cf-turnstile-response\"]'); return el ? el.value.length : -1; }"))
    except Exception:
        return -999


def err_text(page):
    try:
        return bool(page.evaluate("() => (document.body.innerText||'').indexOf('human check') >= 0"))
    except Exception:
        return True


def main():
    raw = os.environ.get("WISPBYTE_1", "")
    email, password = [x.strip() for x in raw.split("-----", 1)]
    os.makedirs("output/screenshots", exist_ok=True)
    with Camoufox(headless=False, humanize=True, disable_coop=True, geoip=True, i_know_what_im_doing=True) as browser:
        page = browser.new_page()
        status = None
        try:
            resp = page.goto(URL, wait_until="domcontentloaded", timeout=60000)
            status = resp.status if resp else None
        except Exception as e:
            print("C goto err:", e, flush=True)
        print("C goto status:", status, flush=True)
        time.sleep(5)
        print("C landing url:", page.url, "| title:", page.title(), flush=True)
        print("C landing body:", page.evaluate("() => (document.body.innerText||'').slice(0,400)").replace("\n", " | "), flush=True)
        page.screenshot(path="output/screenshots/cam_landing.png")
        try:
            page.wait_for_selector("#login-email", timeout=25000)
        except Exception as e:
            print("C no form:", str(e)[:200], flush=True)
            print("C now url:", page.url, "| title:", page.title(), flush=True)
            print("C now body:", page.evaluate("() => (document.body.innerText||'').slice(0,500)").replace("\n", " | "), flush=True)
            page.screenshot(path="output/screenshots/cam_nofom.png")
            return
        print("C found form", flush=True)
        page.fill("#login-email", email)
        page.fill("#login-password", password)
        time.sleep(6)
        print("C before click token=%s err=%s" % (token_len(page), err_text(page)), flush=True)
        print("C fp:", page.evaluate(
            "() => { var gl=document.createElement('canvas').getContext('webgl'); var d=gl?gl.getExtension('WEBGL_debug_renderer_info'):null;"
            "return JSON.stringify({ua:navigator.userAgent, wd:navigator.webdriver, gl:gl?(d?gl.getParameter(d.UNMASKED_RENDERER_WEBGL):'ctx'):'none'}); }"), flush=True)
        page.screenshot(path="output/screenshots/cam_before.png")
        rect = page.evaluate(
            "() => { var h=document.querySelector('.auth-captcha > div'); if(!h) return null; var r=h.getBoundingClientRect(); return {x:r.left, y:r.top, w:r.width, h:r.height}; }")
        print("C rect:", rect, flush=True)
        if rect:
            vx = rect["x"] + 19.5
            vy = rect["y"] + 32.0
            page.mouse.move(vx - 120, vy + 40)
            page.mouse.move(vx - 30, vy + 5, steps=10)
            time.sleep(0.4)
            page.mouse.move(vx, vy, steps=5)
            time.sleep(0.3)
            page.mouse.click(vx, vy)
            print("C clicked", vx, vy, flush=True)
        tok = 0
        for i in range(20):
            time.sleep(1.5)
            tok = token_len(page)
            print("C t=%.1fs token=%s err=%s" % (1.5 * (i + 1), tok, err_text(page)), flush=True)
            if tok and tok > 20:
                break
        page.screenshot(path="output/screenshots/cam_after_click.png")
        if tok and tok > 20:
            print("C TOKEN SOLVED, submitting...", flush=True)
            page.click("button.auth-submit")
            for i in range(15):
                time.sleep(1)
                if "/login" not in page.url:
                    break
            print("C url now:", page.url, flush=True)
            print("C title:", page.title(), flush=True)
            print("C body:", page.evaluate("() => (document.body.innerText||'').slice(0,300)").replace("\n", " | "), flush=True)
            page.screenshot(path="output/screenshots/cam_dashboard.png")
            print("C cookies:", [(c["name"], len(c["value"])) for c in page.context.cookies()], flush=True)
            try:
                st = page.evaluate("async () => { var r = await fetch('/client/api/servers/status', {headers:{'Accept':'application/json'}}); return await r.text(); }")
                print("C servers status:", str(st)[:800], flush=True)
            except Exception as e:
                print("C status err:", e, flush=True)
        print("C done", flush=True)


if __name__ == "__main__":
    main()
