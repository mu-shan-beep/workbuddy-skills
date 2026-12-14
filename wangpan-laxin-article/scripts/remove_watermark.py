#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
remove_watermark.py — 网盘拉新配图去水印工具

核心能力：根据水印的特点（位置 + 背景复杂度）自动选择最合适的去除方案，
不盲目套用单一算法。三种方案按成本与可靠性排序：

  crop     裁剪    水印在边缘固定带，裁掉不伤主体。成本最低、最稳，优先用。
  fill     重盖    水印压在主体上，但所在背景为纯色，用周围背景色覆盖。
  inpaint  修复    水印压在主体上，背景复杂（有图案/渐变/文字），用算法擦除还原。

决策逻辑：
  1. 先自动检测边缘水印带（顶部优先，其次底部/左右）。
     检测到且裁掉后主体仍完整 -> crop。
  2. 若水印压在主体上（无边缘带），且用户用 --region 指定了水印区域：
     分析该区域背景方差，纯色 -> fill，复杂 -> inpaint。
  3. 若既无边缘带又没给 region -> 只做分析并提示需手动指定，不擅自处理。

用法：
  # 自动分析 + 自动选方案（单张或目录）
  python3 remove_watermark.py 图片.jpg
  python3 remove_watermark.py 配图目录/

  # 只分析不处理，查看每张图的水印特点与推荐方案
  python3 remove_watermark.py 图片.jpg --analyze

  # 水印压主体，手动指定区域，脚本按背景复杂度自动选 fill/inpaint
  python3 remove_watermark.py 图片.jpg --region 100,200,300,40

  # 强制指定方案
  python3 remove_watermark.py 图片.jpg --method crop
  python3 remove_watermark.py 图片.jpg --region 100,200,300,40 --method inpaint

  # 半透明水印叠加在复杂主体上、方差法检测不到时，直接裁掉顶部标题区（最常见实际做法）
  python3 remove_watermark.py 图片.jpg --crop-ratio 0.18

  # 指定输出目录
  python3 remove_watermark.py 图片.jpg --out 干净/

依赖：WorkBuddy 自带 python3（含 cv2 / numpy / PIL）。
"""

import argparse
import os
import sys

import cv2
import numpy as np


# ---------------------------------------------------------------------------
# 读取：兼容 cv2 读不到的格式（如部分 PNG），回退 PIL
# ---------------------------------------------------------------------------
def load_image(path):
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is not None:
        return img
    try:
        from PIL import Image
        im = Image.open(path).convert("RGB")
        return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
    except Exception as e:
        raise RuntimeError("无法读取图片: %s (%s)" % (path, e))


# ---------------------------------------------------------------------------
# 水印特点分析
# ---------------------------------------------------------------------------
def detect_edge_band(gray, side="top", max_ratio=0.40, min_ratio=0.04):
    """检测边缘水印带。

    思路：水印带多为半透明文字，整体对比度低、行方差明显低于紧邻的主体。
    从边缘向内扫描，找到方差从“低（水印带）”突增为“高（主体）”的边界，
    该边界之前的部分即水印带。

    返回 (start, end) 像素坐标区间（对顶部/底部是行区间，对左右是列区间），
    未检测到返回 None。
    """
    h, w = gray.shape
    if side in ("top", "bottom"):
        axis = 0
        n = h
    else:
        axis = 1
        n = w

    # 主体方差参考值：取中段 50% 的均值
    mid_lo, mid_hi = int(n * 0.25), int(n * 0.75)
    body_var = float(np.mean(gray.var(axis=1 if axis == 0 else 0)[mid_lo:mid_hi])) \
        if axis == 0 else float(np.mean(gray[:, :].var(axis=0)[mid_lo:mid_hi]))
    if body_var <= 0:
        return None

    # 每行/列方差
    line_var = gray.var(axis=1) if axis == 0 else gray.var(axis=0)
    # 水印带阈值：明显低于主体
    threshold = max(body_var * 0.45, 1.0)

    order = range(n) if side == "top" else range(n - 1, -1, -1)
    low_run = []
    boundary = None
    for i in order:
        v = line_var[i]
        if v < threshold:
            low_run.append(i)
        else:
            boundary = i
            break

    if not low_run or boundary is None:
        return None

    band_size = len(low_run)
    # 带太小（可能只是留白）或太大（裁掉会伤主体）都不作为水印带
    if band_size < min_ratio * n or band_size > max_ratio * n:
        return None

    if side == "top":
        return (0, boundary)
    if side == "bottom":
        return (boundary, n)
    if side == "left":
        return (0, boundary)
    if side == "right":
        return (boundary, n)
    return None


def background_complexity(img, region):
    """分析 region 周围背景复杂度，返回方差值。

    取 region 外扩一圈的像素计算方差：方差小=纯色背景，方差大=复杂背景。
    """
    x, y, w, h = region
    h_img, w_img = img.shape[:2]
    # 外扩一圈作为采样
    sx0 = max(0, x - 12)
    sy0 = max(0, y - 12)
    sx1 = min(w_img, x + w + 12)
    sy1 = min(h_img, y + h + 12)
    if sx1 - sx0 < 2 or sy1 - sy0 < 2:
        patch = img[y:y + h, x:x + w]
    else:
        patch = img[sy0:sy1, sx0:sx1]
    return float(patch.std())


def analyze(img, region=None):
    """分析一张图的水印特点，返回推荐方案与依据。"""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape

    # 1. 先尝试检测边缘水印带（顶部 -> 底部 -> 左右）
    for side in ("top", "bottom", "left", "right"):
        band = detect_edge_band(gray, side=side)
        if band is not None:
            # 确认裁掉后主体仍完整（保留至少 45% 高度/宽度）
            if side in ("top", "bottom"):
                keep = h - (band[1] - band[0])
                ok = keep >= h * 0.45
            else:
                keep = w - (band[1] - band[0])
                ok = keep >= w * 0.45
            if ok:
                return {
                    "method": "crop",
                    "side": side,
                    "band": band,
                    "reason": "检测到%s侧边缘水印带，裁掉不伤主体，成本最低" % side,
                }
            # 边缘带但裁掉会伤主体，继续找其它边

    # 2. 无边缘带：若有手动 region，按背景复杂度选 fill / inpaint
    if region is not None:
        x, y, w_r, h_r = region
        if w_r <= 0 or h_r <= 0 or x < 0 or y < 0:
            return {"method": None, "reason": "region 坐标非法，请检查"}
        std = background_complexity(img, region)
        if std < 25:  # 纯色背景阈值
            return {
                "method": "fill",
                "region": region,
                "reason": "水印压主体但背景为纯色(std=%.1f)，用背景色覆盖" % std,
            }
        return {
            "method": "inpaint",
            "region": region,
            "reason": "水印压主体且背景复杂(std=%.1f)，用 inpaint 算法擦除还原" % std,
        }

    # 3. 既无边缘带又无 region：无法自动判断
    return {
        "method": None,
        "reason": "未检测到边缘水印带，也未指定 --region。请放大确认水印位置："
                  "在边缘则用 --method crop；压主体则用 --region x,y,w,h 指定，"
                  "脚本会按背景自动选 fill/inpaint。",
    }


# ---------------------------------------------------------------------------
# 三种去水印方案执行
# ---------------------------------------------------------------------------
def do_crop(img, side, band):
    h, w = img.shape[:2]
    if side in ("top", "bottom"):
        s, e = band
        return img[e:, :] if side == "top" else img[:s, :]
    s, e = band
    return img[:, e:] if side == "left" else img[:, :s]


def do_fill(img, region):
    x, y, w, h = region
    h_img, w_img = img.shape[:2]
    # 取 region 外扩一圈的平均色作为填充色
    sx0 = max(0, x - 12)
    sy0 = max(0, y - 12)
    sx1 = min(w_img, x + w + 12)
    sy1 = min(h_img, y + h + 12)
    if sx1 - sx0 < 2 or sy1 - sy0 < 2:
        fill_color = img[y, x].copy()
    else:
        patch = img[sy0:sy1, sx0:sx1]
        # 排除 region 本身，用周围像素均值
        mask = np.ones(patch.shape[:2], dtype=bool)
        mask[y - sy0:y - sy0 + h, x - sx0:x - sx0 + w] = False
        if mask.any():
            fill_color = patch[mask].mean(axis=0).astype(np.uint8)
        else:
            fill_color = img[y, x].copy()
    result = img.copy()
    result[y:y + h, x:x + w] = fill_color
    return result


def do_inpaint(img, region):
    x, y, w, h = region
    h_img, w_img = img.shape[:2]
    mask = np.zeros((h_img, w_img), dtype=np.uint8)
    mask[y:y + h, x:x + w] = 255
    return cv2.inpaint(img, mask, inpaintRadius=5, flags=cv2.INPAINT_TELEA)


def apply_method(img, method, region=None, side=None, band=None):
    if method == "crop":
        return do_crop(img, side or "top", band or (0, img.shape[0]))
    if method == "fill":
        if region is None:
            raise ValueError("fill 方案需要 --region x,y,w,h")
        return do_fill(img, region)
    if method == "inpaint":
        if region is None:
            raise ValueError("inpaint 方案需要 --region x,y,w,h")
        return do_inpaint(img, region)
    raise ValueError("未知方案: %s" % method)


def parse_region(s):
    parts = [int(v.strip()) for v in s.split(",")]
    if len(parts) != 4:
        raise ValueError("--region 需为 x,y,w,h 四个整数，如 100,200,300,40")
    return tuple(parts)


def collect_images(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            for f in sorted(os.listdir(p)):
                if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".webp")):
                    files.append(os.path.join(p, f))
        elif os.path.isfile(p):
            files.append(p)
    return files


def main():
    ap = argparse.ArgumentParser(description="网盘拉新配图去水印：根据水印特点自动选方案")
    ap.add_argument("paths", nargs="+", help="图片文件或目录（可多个）")
    ap.add_argument("--analyze", action="store_true", help="只分析不处理，打印推荐方案")
    ap.add_argument("--region", help="手动指定水印区域 x,y,w,h（水印压主体时用）")
    ap.add_argument("--method", choices=["crop", "fill", "inpaint"],
                    help="强制指定方案，跳过自动选择")
    ap.add_argument("--crop-ratio", type=float,
                    help="直接裁掉顶部该比例（如 0.18=裁顶部18%）。"
                         "适用于半透明水印叠加在复杂主体、方差法检测不到的场景")
    ap.add_argument("--out", default=None, help="输出目录（默认与原图同目录的 干净/ 子目录）")
    args = ap.parse_args()

    region = parse_region(args.region) if args.region else None
    files = collect_images(args.paths)
    if not files:
        print("未找到图片文件")
        sys.exit(1)

    total = len(files)
    for idx, path in enumerate(files, 1):
        img = load_image(path)
        info = analyze(img, region=region)

        print("[%d/%d] %s" % (idx, total, path))
        print("      水印特点分析：%s" % info["reason"])

        # 只分析
        if args.analyze:
            if args.crop_ratio:
                print("      推荐方案：裁剪（--crop-ratio %.2f，裁顶部 %.1f%%）"
                      % (args.crop_ratio, args.crop_ratio * 100))
            else:
                print("      推荐方案：%s" % (info["method"] or "需手动指定（见上）"))
            continue

        # 确定最终方案
        # 1) 显式 --crop-ratio：直接裁顶部，跳过自动分析
        #    （半透明水印叠加在复杂主体、方差法检测不到时最实用）
        crop_side = crop_band = None
        if args.crop_ratio:
            ratio = args.crop_ratio
            if ratio <= 0 or ratio >= 1:
                print("      ⚠ --crop-ratio 需在 0~1 之间，已跳过。")
                continue
            method = "crop"
            cut = int(img.shape[0] * ratio)
            crop_side, crop_band = "top", (0, cut)
            print("      方案：裁剪（裁掉顶部 %.1f%% = %d 行）" % (ratio * 100, cut))
        elif args.method:
            method = args.method
        else:
            method = info["method"]
        if method is None:
            print("      ⚠ 无法自动确定方案，已跳过。请按提示用 --method / --crop-ratio / --region 指定。")
            continue

        if method == "crop":
            side = crop_side or info.get("side", "top")
            band = crop_band or info.get("band")
            result = apply_method(img, "crop", side=side, band=band)
        else:
            if region is None:
                print("      ⚠ %s 方案需指定 --region，已跳过。" % method)
                continue
            result = apply_method(img, method, region=region)

        # 输出路径
        out_dir = args.out or os.path.join(os.path.dirname(path), "干净")
        os.makedirs(out_dir, exist_ok=True)
        base = os.path.splitext(os.path.basename(path))[0]
        out_path = os.path.join(out_dir, "%s.jpg" % base)
        # 若原图本就是 jpg 且无透明，直接覆盖后缀为 jpg 保持兼容
        cv2.imwrite(out_path, result, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
        print("      ✓ 已用【%s】处理，输出：%s" % (method, out_path))

    print("\n完成。处理后请逐张放大目检：确认无水印残留、无主体损伤。")


if __name__ == "__main__":
    main()
