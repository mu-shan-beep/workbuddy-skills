#!/usr/bin/env python3
"""压缩超限图片，适配微信图床 1MB 限制。

用法:
  python3 compress_images.py <图片目录> [上限KB] [质量]

说明:
  - 遍历目录内图片，超过上限的用 PIL 转 RGB 存 JPEG 压缩
  - 压缩后文件名 .png -> .jpg（需同步更新 HTML 引用后缀）
  - 默认上限 1000KB（微信正文图约 1MB 限制），默认质量 85
  - 需要 PIL（WorkBuddy 自带 python3 含；系统 /usr/bin/python3 无）
"""
import sys, os
from PIL import Image

def main():
    if len(sys.argv) < 2:
        print("用法: python3 compress_images.py <图片目录> [上限KB] [质量]")
        sys.exit(1)
    d = sys.argv[1]
    limit = int(sys.argv[2]) * 1024 if len(sys.argv) > 2 else 1000 * 1024
    quality = int(sys.argv[3]) if len(sys.argv) > 3 else 85

    if not os.path.isdir(d):
        print("ERROR: 目录不存在:", d)
        sys.exit(2)

    for f in sorted(os.listdir(d)):
        p = os.path.join(d, f)
        if not os.path.isfile(p):
            continue
        if not f.lower().endswith((".png", ".jpg", ".jpeg")):
            continue
        sz = os.path.getsize(p)
        if sz <= limit:
            print(f"OK  {f}  {sz} bytes")
            continue
        try:
            im = Image.open(p).convert("RGB")
            jpg = p.rsplit(".", 1)[0] + ".jpg"
            for q in range(quality, 55, -5):
                im.save(jpg, "JPEG", quality=q, optimize=True)
                sz2 = os.path.getsize(jpg)
                if sz2 <= limit:
                    os.remove(p)
                    print(f"OK  {f} {sz} -> jpg q{q} {sz2} bytes")
                    break
            else:
                print(f"WARN {f} {sz} 压缩到最低仍超限，保留原图")
        except Exception as e:
            print(f"ERROR {f} {e}")

if __name__ == "__main__":
    main()
