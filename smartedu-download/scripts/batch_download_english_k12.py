#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小学到初中 全部英语教材 分批下载器。

清单来源：tch_material 全量索引 → 英语 → 排除盲校/聋校/培智 → 小学 + 初中
         → 按（学段, 版本, 册次）取最新年度一条（同版本同册多年度=重复上传，取最新）。
下载：每批 5 本（--batch-size），批内并发；输出按 学段/版本 分目录防重名覆盖；
      已下载（存在且 >1MB）自动跳过 → 重复运行即断点续传。

用法：
  python batch_download_english_k12.py --token-file smartedu_token.txt --out ~/Documents/小学初中英语教材
  python batch_download_english_k12.py --token-file smartedu_token.txt --out ... --max-batches 1   # 只跑前1批
"""
import argparse
import json
import os
import re
import sys
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smartedu_core as core
import download_textbook as dt

MANIFEST_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "k12_english_manifest.json")
_print_lock = threading.Lock()


def _tags(h):
    return [x.get("tag_name", "") if isinstance(x, dict) else str(x)
            for x in (h.get("tag_list") or [])]


def _title(h):
    return (h.get("global_title") or {}).get("zh-CN") or h.get("title") or ""


def _ver(h):
    vt = [t for t in _tags(h) if "版" in t]
    return vt[0] if vt else "(无版本)"


def _is_special(h):
    t = _title(h); ts = " ".join(_tags(h))
    return any(k in t or k in ts for k in ("盲校", "聋校", "培智"))


def _stage(h):
    tt = _title(h); ts = _tags(h)
    if "高中" in ts or "必修" in tt:
        return "高中"
    if any(g in tt for g in ("七年级", "八年级", "九年级")):
        return "初中"
    if any(g in tt for g in ("三年级", "四年级", "五年级", "六年级", "一年级")):
        return "小学"
    return "其他"


def _year(h):
    m = re.search(r"(\d{4})年度", " ".join(_tags(h)))
    return int(m.group(1)) if m else -1


def _norm_title(t):
    return (t.replace("（根据2022年版课程标准修订）", "")
             .replace("•", "·").replace(" ", "").strip())


def build_manifest():
    """拉索引 → 小学+初中英语 → 去重取最新年度 → 排序。返回 list[dict]。"""
    idx = core.fetch_tch_material_index()
    eng = core.search_tch_material("英语", index=idx)
    groups = defaultdict(list)
    for h in eng:
        if _is_special(h):
            continue
        st = _stage(h)
        if st not in ("小学", "初中"):
            continue
        key = (st, _ver(h), _norm_title(_title(h)))
        groups[key].append(h)

    items = []
    for (st, ver, norm), lst in groups.items():
        pick = max(lst, key=_year)  # 同册多年度取最新
        items.append({
            "id": pick["id"],
            "stage": st,
            "version": ver,
            "title": _title(pick),
            "year": _year(pick),
        })
    order = {"小学": 0, "初中": 1}
    items.sort(key=lambda r: (order[r["stage"]], r["version"], _norm_title(r["title"])))
    return items


def safe_name(s):
    return re.sub(r'[\\/:*?"<>|]', "_", s)


def download_one(item, access_token, mac_key, out_root, add_bookmark):
    cid = item["id"]; stage = item["stage"]; ver = item["version"]; title = item["title"]
    try:
        dest_dir = os.path.join(out_root, stage, safe_name(ver))
        os.makedirs(dest_dir, exist_ok=True)
        dest = os.path.join(dest_dir, f"{safe_name(title)}.pdf")
        if os.path.exists(dest) and os.path.getsize(dest) > 1_000_000:
            return (cid, stage, ver, title, True, "已存在跳过")
        api_headers = dt.get_auth_headers(access_token, mac_key, for_file_download=False)
        data, cdn = dt.parse_textbook_api(cid, access_token, api_headers)
        t2, pdf_urls, audio_urls = dt.extract_pdf_info(data)
        if not pdf_urls:
            return (cid, stage, ver, title, False, "未找到PDF链接")
        ok = dt.download_pdf(pdf_urls, dest, access_token, "smart", mac_key=mac_key)
        if ok and add_bookmark:
            dt.add_pdf_bookmarks(dest, title)
        return (cid, stage, ver, title, ok, dest if ok else "下载失败")
    except Exception as e:
        return (cid, stage, ver, title, False, f"异常: {e}")


def main():
    ap = argparse.ArgumentParser(description="小学到初中英语教材 分批下载")
    ap.add_argument("--token-file", default="./smartedu_token.txt")
    ap.add_argument("--out", default="~/Documents/小学初中英语教材")
    ap.add_argument("--batch-size", type=int, default=5, help="每批册数，默认 5")
    ap.add_argument("--workers", type=int, default=5, help="批内并发数，默认 5")
    ap.add_argument("--max-batches", type=int, default=0, help="最多跑几批（0=全部）")
    ap.add_argument("--no-bookmark", action="store_true")
    ap.add_argument("--rebuild", action="store_true", help="强制重建清单")
    args = ap.parse_args()

    token_file = os.path.abspath(os.path.expanduser(args.token_file))
    access_token, mac_key = dt.get_token_from_file(token_file)
    if not access_token:
        print("错误：token 无效，请先登录")
        return 1
    mac_key = mac_key or ""
    out_root = os.path.abspath(os.path.expanduser(args.out))

    # 清单：优先用已有缓存（除非 --rebuild）
    if os.path.exists(MANIFEST_PATH) and not args.rebuild:
        manifest = json.load(open(MANIFEST_PATH, encoding="utf-8"))
        print(f"[清单] 读取缓存 {len(manifest)} 册")
    else:
        print("[清单] 拉取索引并构建清单……")
        manifest = build_manifest()
        json.dump(manifest, open(MANIFEST_PATH, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        print(f"[清单] 构建完成：{len(manifest)} 册 -> {MANIFEST_PATH}")

    bs = max(1, args.batch_size)
    batches = [manifest[i:i + bs] for i in range(0, len(manifest), bs)]
    if args.max_batches:
        batches = batches[:args.max_batches]
    print(f"[计划] 共 {len(batches)} 批 × 每批 {bs} 册，输出 -> {out_root}")
    print("=" * 64)

    t0 = time.time()
    all_ok = all_fail = all_skip = 0
    failed = []
    for bi, batch in enumerate(batches, 1):
        tb = time.time()
        bt_ok = bt_fail = bt_skip = 0
        b_fail = []
        with ThreadPoolExecutor(max_workers=min(args.workers, len(batch))) as ex:
            futs = {ex.submit(download_one, it, access_token, mac_key, out_root,
                              not args.no_bookmark): it for it in batch}
            for fut in as_completed(futs):
                cid, stage, ver, title, ok, info = fut.result()
                if ok and info == "已存在跳过":
                    bt_skip += 1
                elif ok:
                    bt_ok += 1
                else:
                    bt_fail += 1
                    b_fail.append((stage, ver, title, info))
        all_ok += bt_ok; all_fail += bt_fail; all_skip += bt_skip
        failed.extend(b_fail)
        status = "OK" if bt_fail == 0 else "FAIL"
        print(f"[批次 {bi}/{len(batches)}] {status} 新下 {bt_ok} / 跳过 {bt_skip} / 失败 {bt_fail} "
              f"({time.time()-tb:.0f}s)")
        for s, v, t, i in b_fail:
            print(f"    ❌ [{s}/{v}] {t} -> {i}")

    print("=" * 64)
    print(f"[汇总] 新下 {all_ok} / 跳过 {all_skip} / 失败 {all_fail}，用时 {(time.time()-t0)/60:.1f} 分钟")
    if failed:
        print("失败清单：")
        for s, v, t, i in failed:
            print(f"  ❌ [{s}/{v}] {t} -> {i}")
        print("重新运行本脚本即可续传（已下载自动跳过）")
    return 0 if not failed else 2


if __name__ == "__main__":
    sys.exit(main())
