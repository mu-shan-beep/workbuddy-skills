#!/usr/bin/env python3
"""抓取对标微信文章：解析标题、正文、配图并下载配图。

用法:
  python3 fetch_weixin_article.py <文章URL> <输出配图目录>

说明:
  - 必须用桌面 Chrome UA（手机 UA 会被微信反爬拦截返回「失效验证页」）
  - 输出配图到指定目录，文件名 原文图1.jpg/png（按原扩展名）
  - 同时打印标题、正文纯文本、配图数量，供后续写文案参考
"""
import sys, os, re, html, urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

def fetch_html(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Referer": "https://mp.weixin.qq.com/",
        "Accept": "text/html,application/xhtml+xml",
    })
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", errors="ignore")

def parse(s):
    mt = re.search(r'<h1[^>]*id="activity-name"[^>]*>(.*?)</h1>', s, re.S)
    title = html.unescape(re.sub(r'<[^>]+>', '', mt.group(1))).strip() if mt else ""
    m = re.search(r'<div[^>]*id="js_content"[^>]*>(.*?)</div>\s*<script', s, re.S)
    body = m.group(1) if m else ""
    imgs = re.findall(r'data-src="(https://mmbiz[^"]+)"', body)
    imgs = [i.replace('&amp;', '&') for i in imgs]
    text = re.sub(r'<img[^>]*>', '', body)
    text = re.sub(r'<[^>]+>', '\n', text)
    text = html.unescape(text)
    text = re.sub(r'\n\s*\n+', '\n', text).strip()
    return title, body, imgs, text

def download_img(url, path):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    data = urllib.request.urlopen(req, timeout=60).read()
    with open(path, "wb") as f:
        f.write(data)

def main():
    if len(sys.argv) < 3:
        print("用法: python3 fetch_weixin_article.py <文章URL> <输出配图目录>")
        sys.exit(1)
    url, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)

    s = fetch_html(url)
    if "js_content" not in s:
        print("ERROR: 未抓到正文（可能被反爬拦截），请确认 UA")
        sys.exit(2)

    title, body, imgs, text = parse(s)
    print("TITLE:", title)
    print("IMAGES:", len(imgs))

    for i, u in enumerate(imgs, 1):
        ext = ".png" if "png" in u.split("?")[0].lower() else ".jpg"
        path = os.path.join(outdir, f"原文图{i}{ext}")
        try:
            download_img(u, path)
            print(f"  {i}: {os.path.getsize(path)} bytes -> {path}")
        except Exception as e:
            print(f"  {i}: 下载失败 {e}")

    print("\n===== 正文 =====")
    print(text[:4000])

if __name__ == "__main__":
    main()
