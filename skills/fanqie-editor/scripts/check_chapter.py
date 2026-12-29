#!/usr/bin/env python3
"""
番茄小说发稿前自动化质检脚本（客观硬伤与 AI 味扫描）
零外部依赖，支持传入单个文件、多个文件或目录。
"""

import os
import re
import sys
from pathlib import Path

# AI 味固定关联词/连接词
RIGID_CONNECTORS = [
    (r"不是[^。！？\n]{1,25}而是", "不是……而是……"),
    (r"不仅[^。！？\n]{1,25}而且", "不仅……而且……"),
    (r"然而", "然而"),
    (r"因此", "因此"),
    (r"与此同时", "与此同时"),
    (r"换句话说", "换句话说"),
    (r"毋庸置疑", "毋庸置疑"),
    (r"仿佛[^，。！？\n]{0,12}一般", "仿佛……一般"),
]

# 情绪硬标签词（靠旁白硬喊情绪）
EMOTION_LABELS = [
    "愤怒地说", "伤心地说", "悲伤地说", "开心地说", "高兴地说", "激动地说",
    "生气地说", "冷冷地说", "淡淡地说", "平静地说", "委屈地说", "哭着说",
    "笑着说", "惊恐地说", "焦急地说", "绝望地说", "无奈地说",
    "大怒道", "怒道", "暴怒道", "娇嗔道", "阴阳怪气道", "悲痛欲绝",
    "淡淡一笑", "冷笑一声", "眼中闪过一丝", "心中涌起一股", "嘴角勾起一抹",
]

# 章首天气预报式开场关键词
WEATHER_OPENERS = [
    "清晨", "阳光", "微风", "朝阳", "晨曦", "月光", "夜幕", "窗外", "天色", "天空", "鸟儿",
]

# 非常规装饰符号
SPECIAL_DECOR_RE = re.compile(r"[△▲★☆♥♡♛♚√✗✘◆◇●○■□※]")

# 中英文混用标点（紧邻中文字符的英文标点）
EN_PUNCT_NEAR_ZH_RE = re.compile(r"[\u4e00-\u9fff][,.;:!?()]|[,.;:!?()][\u4e00-\u9fff]")

# 句中多余空格（中文之间插空格）
ZH_SPACE_RE = re.compile(r"[\u4e00-\u9fff]\s+[\u4e00-\u9fff]")


def is_dialogue_only(line: str) -> bool:
    s = line.strip()
    if len(s) < 2:
        return False
    # 整段以引号开头和结尾，且没有句外动作描写
    if (s.startswith("“") and s.endswith("”")) or (s.startswith('"') and s.endswith('"')):
        inner = s[1:-1]
        if "”" not in inner and '"' not in inner:
            return True
    return False


def is_prose_line(line: str) -> bool:
    s = line.strip()
    if not s:
        return False
    # 排除 Markdown 标题、表格、分割线、引用元数据
    if s.startswith("#") or s.startswith("|") or s.startswith("---") or s.startswith("```"):
        return False
    return True


def count_zh(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def inspect_file(path: Path) -> str:
    try:
        raw = path.read_text(encoding="utf-8")
    except Exception as e:
        return f"=== {path} ===\n[读取失败] {e}\n"

    lines = raw.splitlines()
    prose = [(idx + 1, l.strip()) for idx, l in enumerate(lines) if is_prose_line(l)]
    full_prose = "\n".join(p for _, p in prose)
    zh_total = count_zh(full_prose)
    para_count = len(prose)

    out = [f"=== {path.name} ({zh_total} 字 | {para_count} 段) ==="]
    warnings = []

    if para_count == 0:
        out.append("  [提示] 未检测到正文段落。")
        return "\n".join(out)

    # 1. 破折号检查
    dash_count = full_prose.count("——") + full_prose.count("--")
    dash_per_k = (dash_count / max(zh_total, 1)) * 1000
    if dash_count >= 4 or dash_per_k >= 2.0:
        warnings.append(f"[标点/破折号] 共出现 {dash_count} 次（{dash_per_k:.1f} 次/千字），偏高，注意是否滥用。")

    # 2. 英文标点混用 & 特殊装饰符号 & 中文间插空格
    en_punct_lines = [ln for ln, p in prose if EN_PUNCT_NEAR_ZH_RE.search(p)]
    if en_punct_lines:
        warnings.append(f"[标点/全半角混用] 命中 {len(en_punct_lines)} 处（行: {en_punct_lines[:8]}）。")

    decor_lines = [ln for ln, p in prose if SPECIAL_DECOR_RE.search(p)]
    if decor_lines:
        warnings.append(f"[标点/特殊装饰符] 命中 {len(decor_lines)} 处（行: {decor_lines[:8]}）。")

    space_lines = [ln for ln, p in prose if ZH_SPACE_RE.search(p)]
    if space_lines:
        warnings.append(f"[排版/句中插空格] 命中 {len(space_lines)} 处（行: {space_lines[:8]}）。")

    # 3. 段落长度异常（超长段 >180字；连续阶梯短段 >=4段且<=12字非对话）
    long_paras = [(ln, count_zh(p)) for ln, p in prose if count_zh(p) > 180]
    if long_paras:
        sample = ", ".join(f"L{ln}({c}字)" for ln, c in long_paras[:6])
        warnings.append(f"[排版/超长段>180字] 共 {len(long_paras)} 段：{sample}。")

    short_streak = []
    short_streaks_found = []
    for ln, p in prose:
        c = count_zh(p)
        if 0 < c <= 12 and not is_dialogue_only(p):
            short_streak.append(ln)
        else:
            if len(short_streak) >= 4:
                short_streaks_found.append((short_streak[0], short_streak[-1], len(short_streak)))
            short_streak = []
    if len(short_streak) >= 4:
        short_streaks_found.append((short_streak[0], short_streak[-1], len(short_streak)))
    if short_streaks_found:
        desc = ", ".join(f"L{a}-L{b}({n}段)" for a, b, n in short_streaks_found[:5])
        warnings.append(f"[排版/疑似碎片短段或排比] {desc}。")

    # 4. 超长单句（不含句号/问号/感叹号，字数 > 45）
    long_sents = []
    for ln, p in prose:
        sents = re.split(r"[。！？!?]", p)
        for s in sents:
            c = count_zh(s)
            if c > 45:
                long_sents.append((ln, c, s[:22] + "…"))
    if long_sents:
        sample = "; ".join(f"L{ln}({c}字:{preview})" for ln, c, preview in long_sents[:5])
        warnings.append(f"[病句风险/超长句>45字] 共 {len(long_sents)} 句：{sample}")

    # 5. 高频固定关联词（AI味）
    conn_hits = []
    for pat, label in RIGID_CONNECTORS:
        cnt = len(re.findall(pat, full_prose))
        if cnt >= 3 or (label in ("不是……而是……", "不仅……而且……") and cnt >= 2):
            conn_hits.append(f"{label}×{cnt}")
    if conn_hits:
        warnings.append(f"[文风/固定关联词重复] {', '.join(conn_hits)}。")

    # 6. 情绪硬标签词
    emo_hits = []
    for word in EMOTION_LABELS:
        cnt = full_prose.count(word)
        if cnt > 0:
            emo_hits.append(f"{word}×{cnt}")
    if emo_hits:
        warnings.append(f"[对话/情绪标签与套词] {', '.join(emo_hits[:10])}。")

    # 7. 同段代词指代混乱风险（他/她 >= 4次）
    pronoun_lines = []
    for ln, p in prose:
        if p.count("他") >= 4 or p.count("她") >= 4:
            pronoun_lines.append(ln)
    if pronoun_lines:
        warnings.append(f"[指代混乱风险] 同段“他/她”≥4次（行: {pronoun_lines[:8]}）。")

    # 8. 连续纯短对话堆砌（>=5行无动作穿插）
    dlg_streak = []
    dlg_found = []
    for ln, p in prose:
        if is_dialogue_only(p) and count_zh(p) <= 25:
            dlg_streak.append(ln)
        else:
            if len(dlg_streak) >= 5:
                dlg_found.append((dlg_streak[0], dlg_streak[-1], len(dlg_streak)))
            dlg_streak = []
    if len(dlg_streak) >= 5:
        dlg_found.append((dlg_streak[0], dlg_streak[-1], len(dlg_streak)))
    if dlg_found:
        desc = ", ".join(f"L{a}-L{b}({n}句)" for a, b, n in dlg_found[:5])
        warnings.append(f"[对话/短对话堆砌无动作] {desc}。")

    # 9. 章首天气/环境开场预警 & 章末非完整标点截断预警
    first_ln, first_p = prose[0]
    hit_weather = [w for w in WEATHER_OPENERS if w in first_p[:30]]
    if hit_weather:
        warnings.append(f"[章首提醒] L{first_ln} 开头含环境词({','.join(hit_weather)})，请人工核查是否属于“天气预报式”模板开头。")

    last_ln, last_p = prose[-1]
    if last_p and last_p[-1] not in "。！？….”\"）】』》":
        warnings.append(f"[章末截断风险] 末段 L{last_ln} 结尾字符为「{last_p[-1]}」，疑似未在完整句子处分章。")

    if warnings:
        for w in warnings:
            out.append("  - " + w)
    else:
        out.append("  - [通过] 未检出明显文本与排版硬伤。")

    return "\n".join(out)


def collect_files(targets):
    files = []
    for t in targets:
        p = Path(t).expanduser()
        if p.is_file():
            files.append(p)
        elif p.is_dir():
            for ext in ("*.md", "*.txt"):
                files.extend(sorted(p.glob(ext)))
        else:
            print(f"[跳过] 路径不存在: {t}", file=sys.stderr)
    return files


def main():
    if len(sys.argv) < 2:
        print("用法: python3 check_chapter.py <章节文件或目录> [更多文件...]")
        sys.exit(1)
    files = collect_files(sys.argv[1:])
    if not files:
        print("未找到可检查的 .md / .txt 文件。")
        sys.exit(1)
    for f in files:
        print(inspect_file(f))


if __name__ == "__main__":
    main()
