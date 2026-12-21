#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
人教版英语教材 批量下载（小学PEP + 初中 + 高中）

一条命令批量下载，支持并发、断点续传、失败重试、汇总报告。
复用 download_textbook.py 的解析/下载/书签逻辑，不重复造轮子。

用法：
  python batch_download_english.py --token-file smartedu_token.txt --out ./英语课本
  python batch_download_english.py --token-file smartedu_token.txt --out ./英语课本 --workers 4
"""
import argparse
import os
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import download_textbook as dt

# 人教版英语教材清单（content_id -> 册次说明），用户确认范围：
# 小学 PEP（吴欣，主流）3册 + 初中 4册 + 高中 7册 = 14册
BOOKS = [
    # 小学 PEP（吴欣主编，主流教材）
    ("dd6173ba-579a-356e-900c-cb53e152229c", "小学", "PEP 三年级上册"),
    ("9eb54ff2-1c7b-4441-abff-c44b714a2302", "小学", "PEP 三年级下册"),
    ("be6e00c8-0068-8453-927f-646f6f753a5a", "小学", "PEP 四年级上册"),
    # 初中（人教版，现有4册）
    ("68d46462-868d-ccd5-9ea0-c385214b76e6", "初中", "七年级上册"),
    ("5f12c902-f141-4ae2-9dcb-e2c504a7783b", "初中", "七年级下册"),
    ("5700edda-c4c1-11ea-29c4-8fe2c1ca7beb", "初中", "八年级上册"),
    ("7055a895-2dbd-8b3d-4988-6c357fe5dae1", "初中", "九年级上册"),
    # 高中（人教版，7册完整）
    ("8e62f140-1990-411e-8831-59a69bb53c1d", "高中", "必修 第一册"),
    ("144425f4-87a0-4a3a-82b7-ea7be112856c", "高中", "必修 第二册"),
    ("bf54b36f-4c75-4c91-8b9c-53ce15e4f903", "高中", "必修 第三册"),
    ("ec1adf40-7bf0-48a4-9902-89162f59277d", "高中", "选择性必修 第一册"),
    ("0d537335-d02c-4774-85e2-7554c86fea7e", "高中", "选择性必修 第二册"),
    ("671e59b0-608f-49c6-8f23-e076decf27e2", "高中", "选择性必修 第三册"),
    ("5f0829b2-fc05-479b-a51e-47f871598eba", "高中", "选择性必修 第四册"),
]

_print_lock = threading.Lock()


def safe_name(s):
    return re.sub(r'[\\/:*?"<>|]', "_", s)


def download_one(content_id, stage, label, access_token, mac_key, out_dir, add_bookmark):
    """下载单本，返回 (content_id, label, ok, path_or_err)。"""
    try:
        api_headers = dt.get_auth_headers(access_token, mac_key, for_file_download=False)
        data, cdn = dt.parse_textbook_api(content_id, access_token, api_headers)
        title, pdf_urls, audio_urls = dt.extract_pdf_info(data)
        if not pdf_urls:
            return (content_id, label, False, "未找到PDF链接")

        dest = os.path.join(out_dir, f"{safe_name(title)}.pdf")
        ok = dt.download_pdf(pdf_urls, dest, access_token, "smart", mac_key=mac_key)
        if ok and add_bookmark:
            dt.add_pdf_bookmarks(dest, title)
        return (content_id, label, ok, dest if ok else "下载失败")
    except Exception as e:
        return (content_id, label, False, f"异常: {e}")


def main():
    ap = argparse.ArgumentParser(description="人教版英语教材批量下载")
    ap.add_argument("--token-file", default="./smartedu_token.txt")
    ap.add_argument("--out", default="./英语课本")
    ap.add_argument("--workers", type=int, default=4, help="并发下载数，默认4")
    ap.add_argument("--no-bookmark", action="store_true", help="不添加PDF书签")
    args = ap.parse_args()

    token_file = os.path.abspath(args.token_file)
    access_token, mac_key = dt.get_token_from_file(token_file)
    if not access_token:
        print("错误：未找到有效 token，请先登录（python _auto_login.py --account ... --password ...）")
        return 1
    mac_key = mac_key or ""

    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)

    print(f"[批量] 共 {len(BOOKS)} 册，并发 {args.workers}，输出 -> {out_dir}")
    print("=" * 60)

    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = {
            ex.submit(download_one, cid, stage, label, access_token, mac_key, out_dir, not args.no_bookmark): (cid, stage, label)
            for cid, stage, label in BOOKS
        }
        for fut in as_completed(futures):
            cid, stage, label = futures[fut]
            try:
                r_cid, r_label, ok, info = fut.result()
            except Exception as e:
                r_cid, r_label, ok, info = cid, label, False, f"任务异常: {e}"
            with _print_lock:
                tag = "✅" if ok else "❌"
                print(f"  {tag} [{r_stage_label(stage, r_label)}] {info}")
            results.append((stage, r_label, ok, info))

    print("=" * 60)
    ok_cnt = sum(1 for _, _, ok, _ in results if ok)
    fail = [(s, l, i) for s, l, ok, i in results if not ok]
    print(f"[汇总] 成功 {ok_cnt} / 失败 {len(fail)} / 共 {len(results)}")
    if fail:
        print("失败清单：")
        for s, l, i in fail:
            print(f"  ❌ {s} {l} -> {i}")
    return 0 if not fail else 2


def r_stage_label(stage, label):
    return f"{stage}/{label}"


if __name__ == "__main__":
    sys.exit(main())
