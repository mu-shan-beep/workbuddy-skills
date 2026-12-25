#!/usr/bin/env python3
"""统一技能检索：扫描豆包 .skills/.user_skills 与 WorkBuddy ~/.workbuddy/skills。

用法:
  python3 skill_find.py "圣诞屋 建模 贴图"
  python3 skill_find.py "做个PPT" --limit 8
  python3 skill_find.py "配音" --json
  python3 skill_find.py "配音" --root /path/to/skills     # 追加额外技能根，可重复
  python3 skill_find.py --build-index          # 重新生成 references/skill-index.md

只依赖 Python 标准库（有 PyYAML 时用，没有则退回简单解析）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
USER_SKILLS = SKILL_DIR.parent


def _candidate_roots() -> list[Path]:
    """兼容本机不同环境：脚本所在根优先，其次豆包/WorkBuddy 的默认技能根。"""
    out: list[Path] = []
    env_ws = os.environ.get("DOUBAO_WORKSPACE")
    if env_ws:
        out += [Path(env_ws) / ".user_skills", Path(env_ws) / ".skills"]
    # 本脚本所在技能根优先：豆包侧是 .user_skills，WorkBuddy 侧是 ~/.workbuddy/skills
    out.append(USER_SKILLS)
    out.append(USER_SKILLS.parent / ".skills")
    # WorkBuddy 技能根
    wb_home = os.environ.get("WORKBUDDY_HOME")
    if wb_home:
        out.append(Path(wb_home) / "skills")
    out.append(Path.home() / ".workbuddy" / "skills")
    # 豆包默认工作区（含 macOS 实际路径）
    for p in (
        Path("/home/user/.doubao/agent_mode/workspace"),
        Path.home() / ".doubao" / "agent_mode" / "workspace",
        Path.home() / "Library/Application Support/Doubao/Default/.doubao/agent_mode/workspace",
    ):
        out += [p / ".user_skills", p / ".skills"]
    # 去重且只保留存在 SKILL.md 的目录
    roots, seen = [], set()
    for r in out:
        try:
            rp = r.resolve()
        except OSError:
            continue
        if rp in seen or not rp.exists():
            continue
        if any(rp.glob("*/SKILL.md")):
            roots.append(rp)
            seen.add(rp)
    return roots


ROOTS = _candidate_roots()

# 已删除/退出治理或明确废弃的技能：即便其它技能根残留守则也不召回。2026-12-25 用户裁定删除
# ppt-visual-style、interactive-courseware；废弃存根（description 以“已废弃”开头）在 load_skills 中跳过。
EXCLUDED_SKILLS = {"ppt-visual-style", "interactive-courseware"}

# 常见任务词 -> 技能里可能出现的英文/同义词，提升中文查询召回
ALIASES = {
    "模型": ["3d", "model", "建模", "blender", "mesh"],
    "建模": ["3d", "model", "blender", "mesh", "建模"],
    "场景": ["scene", "场景", "环境", "environment", "kit"],
    "材质": ["pbr", "material", "texture", "贴图", "lookdev"],
    "贴图": ["texture", "pbr", "贴图", "uv"],
    "打光": ["lighting", "light", "灯光", "lookdev"],
    "灯光": ["lighting", "light", "灯光"],
    "渲染": ["render", "rendering", "渲染"],
    "动画": ["animation", "animate", "动画"],
    "绑定": ["rig", "rigging", "骨骼"],
    "导出": ["export", "glb", "fbx", "导出"],
    "检查": ["qa", "check", "检查", "验收", "verify"],
    "验收": ["qa", "verify", "检查", "验收"],
    "像素": ["pixel", "image", "图"],
    "图片": ["image", "图片", "picture", "photo"],
    "海报": ["poster", "海报", "design"],
    "配音": ["voice", "audio", "tts", "配音", "旁白"],
    "音乐": ["music", "audio", "音乐", "bgm"],
    "视频": ["video", "剪映", "剪辑", "视频"],
    "演示": ["ppt", "slides", "演示"],
    "表格": ["sheet", "excel", "表格", "csv"],
    "文档": ["doc", "word", "文档", "飞书"],
    "网页": ["html", "web", "网页", "页面"],
    "小游戏": ["game", "游戏", "小游戏"],
    "二维码": ["qr", "qrcode", "二维码"],
    "地图": ["map", "地图", "导航"],
    "打车": ["ride", "taxi", "打车", "出行"],
    "火车": ["train", "火车", "高铁"],
    "机票": ["flight", "机票", "航班"],
    "录音": ["record", "录音", "转写"],
    "课件": ["courseware", "课件", "教学"],
    "公众号": ["article", "公众号", "写作"],
    "清理": ["uninstall", "clean", "卸载", "清理"],
    "塑料感": ["pbr", "material", "材质", "blender", "质感"],
    "廉价感": ["pbr", "material", "材质", "blender", "质感"],
    "质感": ["高级感", "廉价", "打磨", "质量", "观感"],
    "白模": ["model", "建模", "blender", "clay"],
    "拆件": ["model", "建模", "hard", "surface", "blender"],
    "布光": ["lighting", "lookdev", "布光", "灯光"],
    "剪辑": ["video", "剪映", "jianying", "剪辑"],
    "剪映": ["video", "剪映", "jianying"],
    "飞书": ["lark", "飞书", "文档"],
    "小红书": ["redapp", "minitool", "小红书", "小工具"],
    "微课": ["edulab", "微课", "讲解", "视频"],
    "星隼": ["wordplay", "star-falcon", "星隼", "战机"],
    "拆层": ["courseware", "ppt", "拆层", "课件"],
    "图层": ["courseware", "ppt", "图层", "分层"],
    "3d": ["blender", "3d", "建模", "模型"],
}


# 任务意图 → 首推技能（命中触发词时加分，避免被技术手册的具体词条淹没）
INTENT_BOOST = {
    "skill-navigator": (["技能", "skill", "用什么技能", "有没有技能", "哪些技能"], 20.0),
    "delivery-desk": (
        ["交付", "调度", "成品", "派活", "工单", "验收", "打回", "交付调度", "查重"],
        20.0,
    ),
    "visual-quality-pipeline": (
        ["质感", "塑料感", "廉价感", "廉价", "高级感", "验收", "封板", "小样", "逐帧",
         "白模", "去塑料", "质感差", "太土", "显土", "粗糙", "打磨", "流程", "质感与验收"],
        18.0,
    ),
}


def intent_bonus(name: str, query: str) -> float:
    q = query.lower()
    for skill, (triggers, bonus) in INTENT_BOOST.items():
        if name == skill and any(tr.lower() in q for tr in triggers):
            return bonus
    return 0.0


def parse_frontmatter(text: str) -> dict:
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return {}
    block = m.group(1)
    try:
        import yaml  # type: ignore

        data = yaml.safe_load(block) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        out = {}
        for line in block.splitlines():
            if ":" in line and not line.startswith((" ", "\t", "-")):
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip().strip("\"'")
        return out


def read_display_name(skill_md: Path, fm: dict) -> str:
    if fm.get("display_name"):
        return str(fm["display_name"]).strip()
    for agent_file in ("doubao.yaml", "openai.yaml"):
        p = skill_md.parent / "agents" / agent_file
        if p.exists():
            data = parse_frontmatter("---\n" + p.read_text(encoding="utf-8", errors="ignore") + "\n---")
            iface = data.get("interface") if isinstance(data.get("interface"), dict) else data
            if isinstance(iface, dict) and iface.get("display_name"):
                return str(iface["display_name"]).strip()
    return ""


def load_skills(roots=None) -> list[dict]:
    skills, seen = [], set()
    for root in roots or ROOTS:
        if not root.exists():
            continue
        for md in sorted(root.glob("*/SKILL.md")):
            name_dir = md.parent.name
            if name_dir in seen:
                continue
            try:
                text = md.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            fm = parse_frontmatter(text)
            name = str(fm.get("name") or name_dir).strip()
            desc = str(fm.get("description") or "").strip()
            if name_dir in EXCLUDED_SKILLS or name in EXCLUDED_SKILLS:
                continue
            if desc.startswith("已废弃") or desc.lower().startswith("deprecated"):
                continue
            if not desc:
                # fallback: first non-heading paragraph
                body = re.sub(r"^---.*?---", "", text, flags=re.DOTALL).strip()
                for para in body.split("\n\n"):
                    if para.strip() and not para.strip().startswith("#"):
                        desc = para.strip()
                        break
            skills.append(
                {
                    "name": name,
                    "dir": name_dir,
                    "display_name": read_display_name(md, fm),
                    "description": re.sub(r"\s+", " ", desc),
                    "path": str(md),
                    "root": root.name,
                    "root_path": str(root),
                    "has_related_meta": "related-skills:" in text,
                }
            )
            seen.add(name_dir)
    return skills


def tokens(query: str) -> list[str]:
    q = query.lower().strip()
    exp = [q]
    for k, vals in ALIASES.items():
        if k in q:
            exp.extend(vals)
    raw = re.findall(r"[a-z0-9][a-z0-9+#._-]*|[\u4e00-\u9fff]+", q)
    toks = []
    for r in raw:
        if re.fullmatch(r"[\u4e00-\u9fff]+", r):
            if len(r) <= 3:
                toks.append(r)
            for n in (2, 3):
                for i in range(max(0, len(r) - n + 1)):
                    toks.append(r[i : i + n])
        elif len(r) >= 2:
            toks.append(r)
    for e in exp:
        if e and e not in toks:
            toks.append(e)
    # 去重，长词优先
    return sorted(set(toks), key=lambda x: (-len(x), x))


def score_skill(s: dict, toks: list[str], query: str) -> float:
    q = query.lower().strip()
    name = s["name"].lower()
    disp = (s["display_name"] or "").lower()
    desc = s["description"].lower()
    score = 0.0
    if q and (q in disp or q in name):
        score += 12
    if q and q in desc:
        score += 6
    for t in toks:
        w = 1.0 + 0.35 * max(0, len(t) - 2)
        if t in name or t in disp:
            score += 3.2 * w
        if t in desc:
            score += 1.0 * w
    desc_l = s["description"].lower()
    if "已废弃" in s["description"] or "deprecated" in desc_l:
        score *= 0.05
    if score > 0:
        score += intent_bonus(s["name"], query)
    return score


def _resolve_roots(args) -> list[Path] | None:
    extra = getattr(args, "root", None) or []
    if not extra:
        return None
    roots = []
    for p in extra:
        rp = Path(p).expanduser().resolve()
        if rp.exists():
            roots.append(rp)
    return roots or None


def cmd_find(args) -> int:
    skills = load_skills(_resolve_roots(args))
    toks = tokens(args.query)
    ranked = sorted(
        ((score_skill(s, toks, args.query), s) for s in skills),
        key=lambda x: (-x[0], x[1]["name"]),
    )
    hits = [(sc, s) for sc, s in ranked if sc >= args.min_score][: args.limit]
    if args.json:
        print(json.dumps([{**s, "score": round(sc, 2)} for sc, s in hits], ensure_ascii=False, indent=2))
        return 0
    if not hits:
        print("没有匹配到技能。可尝试更短的关键词（如「建模」「PPT」「配音」），或直接用 grep 查 .user_skills/*/SKILL.md。")
        return 1
    print(f"技能命中 {len(hits)} 条（共扫描 {len(skills)} 个）：")
    for sc, s in hits:
        disp = s["display_name"] or "-"
        desc = s["description"][:150] + ("…" if len(s["description"]) > 150 else "")
        print(f"- [{disp}] {s['name']}  (score {sc:.1f})")
        print(f"  {desc}")
        print(f"  {s['path']}")
    return 0


def cmd_build_index(args) -> int:
    skills = load_skills(_resolve_roots(args))
    groups: dict[str, list[dict]] = {}
    for s in skills:
        desc_l = s["description"].lower()
        n = s["name"]
        if "已废弃" in s["description"] or "deprecated" in desc_l:
            prefix = "deprecated（已废弃，勿用）"
        elif s["root"] == ".skills":
            prefix = "内置技能 .skills"
        elif n.startswith("blender-"):
            prefix = "Blender 技术套件 blender-*"
        elif s.get("has_related_meta") or n.endswith(("-style", "-worlds", "-mood")) or n.startswith("genre-"):
            prefix = "画风 / 美术方向"
        else:
            prefix = "用户技能 · 其他"
        groups.setdefault(prefix, []).append(s)
    order_pref = ["Blender 技术套件 blender-*", "画风 / 美术方向", "用户技能 · 其他", "内置技能 .skills", "deprecated（已废弃，勿用）"]
    order = [g for g in order_pref if g in groups] + [g for g in groups if g not in order_pref]
    lines = [
        "# 本机技能索引（自动生成，勿手改）",
        "",
        f"共 {len(skills)} 个技能（统一扫描豆包 `.user_skills`/`.skills` 与 WorkBuddy `~/.workbuddy/skills`）。找技能：`python3 scripts/skill_find.py \"任务关键词\"`",
        "",
        "> 注：已删除技能（`ppt-visual-style`、`interactive-courseware`）由 `EXCLUDED_SKILLS` 统一屏蔽；description 以「已废弃 / deprecated」开头的旧存根（豆包 `.user_skills` 残留 37 个 Blender 旧名存根）同样不进入索引与检索结果。统一改用 `blender-*` 套件与 `visual-quality-pipeline`。",
        "",
    ]
    for g in order:
        lines.append(f"## {g}（{len(groups[g])}）")
        for s in sorted(groups[g], key=lambda x: x["name"]):
            disp = f"「{s['display_name']}」" if s["display_name"] else ""
            desc = s["description"][:110] + ("…" if len(s["description"]) > 110 else "")
            lines.append(f"- `{s['name']}` {disp} — {desc}")
        lines.append("")
    out = Path(args.output) if args.output else SKILL_DIR / "references" / "skill-index.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"已写入 {out}（{len(skills)} 个技能）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="搜索本机已安装技能")
    ap.add_argument("query", nargs="?", help="任务描述或关键词，空格分隔")
    ap.add_argument("--limit", type=int, default=6)
    ap.add_argument("--min-score", type=float, default=2.5)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root", action="append", default=[], help="额外技能根目录，可重复")
    ap.add_argument("--build-index", action="store_true")
    ap.add_argument("--output", help="索引输出路径")
    args = ap.parse_args()
    if args.build_index:
        return cmd_build_index(args)
    if not args.query:
        ap.print_help()
        return 1
    return cmd_find(args)


if __name__ == "__main__":
    sys.exit(main())