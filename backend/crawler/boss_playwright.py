"""BOSS直聘 半手动爬虫（Playwright CDP）—— 定向抓「AI 应用/Agent/大模型」岗位。

工作方式：
  1. 你在自己的终端启动「调试模式」Chrome，并手动登录 BOSS直聘（扫码）。
  2. 本脚本通过 CDP 附加到这个真实 Chrome，自动搜索下面 6 个岗位标题，
     收集职位链接，逐个打开详情页抽取 JD 全文，汇总去重后存 JSON。

因为浏览器是你手动登录的真实 Chrome，BOSS 的反爬检测不会把脚本当机器人。

使用步骤：
  终端 A（启动调试 Chrome）：
      & "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir=D:\chrome-cdp
    在这个 Chrome 里：登录 BOSS直聘 → 保持开着。

  终端 B（跑脚本）：
      cd D:\SkillRadar_project
      .\.venv\Scripts\python.exe backend\crawler\boss_playwright.py
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

from playwright.sync_api import Browser, Page, sync_playwright

CDP_URL = "http://127.0.0.1:9222"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUT_PATH = Path(__file__).resolve().parents[1] / "data" / "boss_jobs.json"
RAW_HTML = OUT_PATH.parent / "boss_last.html"

# 只抓这 6 个岗位
TITLES = ["AI全栈开发", "AI应用开发", "AI agent开发", "Agent开发", "大模型应用开发", "FDE工程师"]
CITY = "100010000"  # 全国
SEARCH_URL = "https://www.zhipin.com/web/geek/job?query={q}&city=" + CITY
MAX_PER_TITLE = 10  # 每个岗位最多抓几个（控制风险）
DETAIL_WAIT = 2.5   # 打开详情页后等待毫秒级渲染


def _text(el) -> str:
    try:
        return el.inner_text().strip()
    except Exception:  # noqa: BLE001
        return ""


def find_boss_page(browser: Browser) -> Page | None:
    for ctx in browser.contexts:
        for pg in ctx.pages:
            try:
                if "zhipin.com" in pg.url:
                    return pg
            except Exception:  # noqa: BLE001
                continue
    return None


def collect_links(page: Page) -> list[dict[str, str]]:
    """从搜索结果页收集职位卡片（标题/公司/薪资/地区/详情链接）。"""
    cards = page.query_selector_all("li.job-card-wrapper")
    out: list[dict[str, str]] = []
    for card in cards:
        title = _text(card.query_selector(".job-name, .job-title"))
        company = _text(card.query_selector(".company-name, .boss-name"))
        salary = _text(card.query_selector(".salary"))
        area = _text(card.query_selector(".job-area"))
        href = ""
        a = card.query_selector("a[href*='job_detail']")
        if a:
            href = a.get_attribute("href") or ""
        if href:
            if href.startswith("/"):
                href = "https://www.zhipin.com" + href
            out.append({"title": title, "company": company, "salary": salary, "area": area, "url": href})
    return out


def extract_jd(page: Page) -> str:
    """从 BOSS 详情页抽取 JD 正文（尽量多试几个选择器）。"""
    parts: list[str] = []
    for sel in [".job-sec-text", ".job-detail-section", ".job-detail", ".job-sec"]:
        els = page.query_selector_all(sel)
        for el in els:
            t = _text(el)
            if t and t not in parts:
                parts.append(t)
        if parts:
            break
    jd = "\n".join(parts).strip()
    # 兜底：整页正文里截取常见 JD 关键词区间（可能不太准，仅供排查）
    return jd


def main() -> None:
    # 临时目录指到 D 盘：本机 C:\...\Temp 有权限问题（mkdtemp EPERM）
    _tmp = Path(__file__).resolve().parents[2] / ".tmp"
    _tmp.mkdir(exist_ok=True)
    os.environ["TMP"] = str(_tmp)
    os.environ["TEMP"] = str(_tmp)
    tempfile.tempdir = str(_tmp)

    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp(CDP_URL)
        except Exception:  # noqa: BLE001
            print("=" * 60)
            print("没有连上调试模式的 Chrome。请先在一个终端运行：")
            print(f'  & "{CHROME_PATH}" --remote-debugging-port=9222 --user-data-dir=D:\\chrome-cdp')
            print("并在该 Chrome 里登录 BOSS直聘，保持开着，然后再运行本脚本。")
            sys.exit(1)

        page = find_boss_page(browser)
        if page is None:
            page = browser.contexts[0].new_page()
            page.goto("https://www.zhipin.com/", wait_until="domcontentloaded")
            time.sleep(2)

        print("=" * 60)
        print("请确认（在这台电脑的调试 Chrome 里）：")
        print("  1) 已登录 BOSS直聘；")
        print("  2) 没有卡在验证码/登录页。")
        input("准备就绪后按回车，我开始自动搜索并抓取...\n")

        seen: dict[str, dict] = {}
        for idx, title in enumerate(TITLES, 1):
            q = urllib.parse.quote(title)
            url = SEARCH_URL.format(q=q)
            print(f"\n=== [{idx}/{len(TITLES)}] 搜索：{title} ===")
            try:
                page.goto(url, wait_until="domcontentloaded")
                time.sleep(3)
            except Exception as e:  # noqa: BLE001
                print(f"  打开搜索页失败：{type(e).__name__}: {e}")
                continue

            if "login" in page.url or "verify" in page.url:
                print("  ⚠️ 页面跳到了登录/验证页，请手动处理后在这里重新运行脚本。")
                continue

            cards = collect_links(page)
            print(f"  列表里发现 {len(cards)} 个职位链接")
            for c in cards[:MAX_PER_TITLE]:
                key = c["url"]
                if key in seen:
                    continue
                # 打开详情页抽 JD
                try:
                    page.goto(c["url"], wait_until="domcontentloaded")
                    time.sleep(DETAIL_WAIT)
                    jd = extract_jd(page)
                except Exception as e:  # noqa: BLE001
                    print(f"    详情失败 {c['salary']} {c['title']}：{type(e).__name__}")
                    continue
                c["jd_text"] = jd
                seen[key] = c
                print(f"    ✓ {c['title']} | {c['company']} | JD {len(jd)} 字")

            time.sleep(1.5)

        jobs = list(seen.values())
        OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        OUT_PATH.write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            if page is not None:
                RAW_HTML.write_text(page.content(), encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass

        ok = sum(1 for j in jobs if j.get("jd_text"))
        print("\n" + "=" * 60)
        print(f"共收集 {len(jobs)} 个职位，其中 {ok} 个有 JD 正文")
        print(f"已保存到 {OUT_PATH}")


if __name__ == "__main__":
    main()
