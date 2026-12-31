#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Camoufox 诊断 v3：记录导航/文档响应，打印页面 HTML 片段，看 Camoufox 在 wispbyte 上到底看到了什么。"""
import os
import time

from camoufox.sync_api import Camoufox

URL = "https://wispbyte.com/client/login"


def main():
    raw = os.environ.get("WISPBYTE_1", "")
    with Camoufox(headless=False, humanize=True, disable_coop=True, geoip=True, i_know_what_im_doing=True) as browser:
        page = browser.new_page()
        page.on("framenavigated", lambda f: print("C NAV", f.url[:140], flush=True) if f == page.main_frame else None)
        page.on("response", lambda r: print("C DOCRESP", r.status, r.url[:120], flush=True) if r.request.resource_type == "document" else None)
        try:
            resp = page.goto(URL, wait_until="commit", timeout=60000)
            print("C goto status:", resp.status if resp else None, flush=True)
        except Exception as e:
            print("C goto err:", str(e)[:200], flush=True)
        for i in range(8):
            time.sleep(2)
            try:
                html = page.content()
                print("C t=%d url=%s len=%d head=%s" % (2 * (i + 1), page.url, len(html), html[:300].replace("\n", " ")), flush=True)
            except Exception as e:
                print("C t=%d err=%s" % (2 * (i + 1), str(e)[:120]), flush=True)
        try:
            print("C FINAL HTML:", page.content()[:3000].replace("\n", " "), flush=True)
        except Exception as e:
            print("C final err:", str(e)[:120], flush=True)
        try:
            page.screenshot(path="output/screenshots/cam_v3.png", timeout=10000)
            print("C screenshot ok", flush=True)
        except Exception as e:
            print("C screenshot err:", str(e)[:120], flush=True)


if __name__ == "__main__":
    main()
