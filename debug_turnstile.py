#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Camoufox 测试 v2：稳健地打开 Wispbyte 登录页，点击 Turnstile 复选框并观察 token。"""
import os
import time

from camoufox.sync_api import Camoufox

URL = "https://wispbyte.com/client/login"


def safe_eval(page, expr, default=None):
    for _ in range(3):
        try:
            return page.evaluate(expr)
        except Exception as e:
            print("C eval retry:", str(e)[:120], flush=True)
            time.sleep(1.5)
    return default


def info(page, tag):
    print("C[%s] url=%s title=%s" % (tag, page.url, safe_eval(page, "() => document.title", "")), flush=True)
    body = safe_eval(page, "() => (document.body ? document.body.innerText : '').slice(0, 300)", "")
    print("C[%s] body=%s" % (tag, (body or "").replace("\n", " | ")), flush=True)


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
        try:
            resp = page.goto(URL, wait_until="load", timeout=90000)
            print("C goto status:", resp.status if resp else None, flush=True)
        except Exception as e:
            print("C goto err:", str(e)[:200], flush=True)
        time.sleep(3)
        info(page, "landing")
        page.screenshot(path="output/screenshots/cam_landing.png")
        try:
            page.wait_for_selector("#login-email", state="attached", timeout=45000)
        except Exception as e:
            print("C no form:", str(e)[:150], flush=True)
            info(page, "nofrom")
            page.screenshot(path="output/screenshots/cam_nofom.png")
            return
        time.sleep(1)
        info(page, "form")
        print("C found form", flush=True)
        page.fill("#login-email", email)
        page.fill("#login-password", password)
        time.sleep(6)
        print("C before click token=%s err=%s" % (token_len(page), err_text(page)), flush=True)
        print("C fp:", safe_eval(page,
            "() => { var gl=document.createElement('canvas').getContext('webgl'); var d=gl?gl.getExtension('WEBGL_debug_renderer_info'):null;"
            "return JSON.stringify({ua:navigator.userAgent, wd:navigator.webdriver, gl:gl?(d?gl.getParameter(d.UNMASKED_RENDERER_WEBGL):'ctx'):'none'}); }"), flush=True)
        page.screenshot(path="output/screenshots/cam_before.png")
        rect = safe_eval(page,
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
            info(page, "after-login")
            page.screenshot(path="output/screenshots/cam_dashboard.png")
            print("C cookies:", [(c["name"], len(c["value"])) for c in page.context.cookies()], flush=True)
            try:
                st = page.evaluate("async () => { var r = await fetch('/client/api/servers/status', {headers:{'Accept':'application/json'}}); return await r.text(); }")
                print("C servers status:", str(st)[:800], flush=True)
            except Exception as e:
                print("C status err:", str(e)[:200], flush=True)
        print("C done", flush=True)


if __name__ == "__main__":
    main()
