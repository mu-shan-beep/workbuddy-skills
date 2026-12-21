#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
语文 + 数学教材 批量下载器（按 math_chinese_manifest.json 清单）。

清单字段：id / subject / stage / version / volume / title / rel（最终相对路径）/ filename
行为：
  - 直接下载到 --out 目录下的 rel 路径（如 一年级/上册/统编版 语文 一年级上册.pdf）
  - 每批 5 本并发（--batch-size / --workers）
  - 目标已存在且 >1MB 自动跳过（断点续传）
  - 失败自动重试（download_pdf 内部 3 次 + 多 CDN 回退）
  - 完成后写入 PDF 书签

用法：
  python batch_download_subject.py --token-file smartedu_token.txt \
      --manifest scripts/math_chinese_manifest.json \
      --out "/Volumes/D/小红书原创课件/010-互动游戏/教材"
"""
import argparse
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import download_textbook as dt

_print_lock = threading.Lock()


def log(msg):
    with _print_lock:
        print(msg, flush=True)


def download_one(item, access_token, mac_key, out_root, add_bookmark):
    cid = item["id"]
    rel = item["rel"]
    dest = os.path.join(out_root, rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest) and os.path.getsize(dest) > 1_000_000:
        return (item, True, "已存在跳过")
    try:
        api_headers = dt.get_auth_headers(access_token, mac_key, for_file_download=False)
        data, cdn = dt.parse_textbook_api(cid, access_token, api_headers)
        title, pdf_urls, audio_urls = dt.extract_pdf_info(data)
        if not pdf_urls:
            return (item, False, "未找到PDF链接")
        ok = dt.download_pdf(pdf_urls, dest, access_token, "smart", mac_key=mac_key)
        if ok and add_bookmark:
            bm_title = os.path.splitext(item["filename"])[0]
            dt.add_pdf_bookmarks(dest, bm_title)
        if ok:
            # 再次确认完整性，避免只写了半截被当成完成
            if os.path.getsize(dest) > 1_000_000:
                return (item, True, f"{os.path.getsize(dest)//1024//1024}MB")
            return (item, False, "文件过小")
        return (item, False, "下载失败")
    except Exception as e:
        return (item, False, f"异常: {e}")


def main():
    ap = argparse.ArgumentParser(description="语文数学教材 批量下载")
    ap.add_argument("--token-file", default="./smartedu_token.txt")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--batch-size", type=int, default=5, help="每批册数，默认 5")
    ap.add_argument("--workers", type=int, default=5, help="批内并发数，默认 5")
    ap.add_argument("--max-batches", type=int, default=0, help="最多跑几批（0=全部）")
    ap.add_argument("--no-bookmark", action="store_true")
    args = ap.parse_args()

    token_file = os.path.abspath(os.path.expanduser(args.token_file))
    access_token, mac_key = dt.get_token_from_file(token_file)
    if not access_token:
        print("错误：token 无效，请先登录")
        return 1
    mac_key = mac_key or ""

    manifest = json.load(open(os.path.abspath(os.path.expanduser(args.manifest)), encoding="utf-8"))
    out_root = os.path.abspath(os.path.expanduser(args.out))
    os.makedirs(out_root, exist_ok=True)

    # 只保留尚未完成的条目开始（避免每批都空转跳过）
    todo = []
    skipped_pre = 0
    for it in manifest:
        dest = os.path.join(out_root, it["rel"])
        if os.path.exists(dest) and os.path.getsize(dest) > 1_000_000:
            skipped_pre += 1
        else:
            todo.append(it)

    bs = max(1, args.batch_size)
    batches = [todo[i:i + bs] for i in range(0, len(todo), bs)]
    if args.max_batches:
        batches = batches[:args.max_batches]
    print(f"[计划] 清单 {len(manifest)} 册，已有跳过 {skipped_pre} 册，待下 {len(todo)} 册，"
          f"共 {len(batches)} 批 × 每批 {bs} 册 -> {out_root}")
    print("=" * 64)

    t0 = time.time()
    all_ok = all_fail = 0
    failed = []
    for bi, batch in enumerate(batches, 1):
        tb = time.time()
        bt_ok = bt_fail = 0
        b_fail = []
        with ThreadPoolExecutor(max_workers=min(args.workers, len(batch))) as ex:
            futs = {ex.submit(download_one, it, access_token, mac_key, out_root,
                              not args.no_bookmark): it for it in batch}
            for fut in as_completed(futs):
                item, ok, info = fut.result()
                if ok:
                    bt_ok += 1
                else:
                    bt_fail += 1
                    b_fail.append((item, info))
        all_ok += bt_ok
        all_fail += bt_fail
        failed.extend(b_fail)
        status = "OK" if bt_fail == 0 else "FAIL"
        print(f"[批次 {bi}/{len(batches)}] {status} 新下 {bt_ok} / 失败 {bt_fail} "
              f"({time.time()-tb:.0f}s)", flush=True)
        for item, info in b_fail:
            print(f"    ❌ {item['rel']} -> {info}", flush=True)

    print("=" * 64)
    print(f"[汇总] 新下 {all_ok} / 失败 {all_fail}，已有跳过 {skipped_pre}，"
          f"用时 {(time.time()-t0)/60:.1f} 分钟")
    if failed:
        print("失败清单：")
        for item, info in failed:
            print(f"  ❌ {item['rel']} -> {info}")
        print("重新运行本脚本即可续传（已下载自动跳过）")
    return 0 if not failed else 2


if __name__ == "__main__":
    sys.exit(main())
