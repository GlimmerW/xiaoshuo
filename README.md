# 番茄网文创作与审稿 AI Skills（`xiaoshuo`）

一套基于番茄小说官方「投稿前必查 / 投稿前必看」全系列标准提炼的 AI Agent Skills，采用 **作者生成（`fanqie-author`）+ 严苛责编审稿（`fanqie-editor`）** 双角色分工协作，主打高留存、去 AI 味、强推进与长篇防崩。

## 包含的 Skills

### 1. `skills/fanqie-author` — 番茄网文作者
用于开新书、写黄金三章、连载章节撰写、大纲扩写与按退修单返修正文。
- 核心指令：[SKILL.md](skills/fanqie-author/SKILL.md)
- 内置三份防吃书台账模板：
  - [设定清单模板.md](skills/fanqie-author/resources/设定清单模板.md)
  - [角色卡模板.md](skills/fanqie-author/resources/角色卡模板.md)
  - [伏笔台账模板.md](skills/fanqie-author/resources/伏笔台账模板.md)

### 2. `skills/fanqie-editor` — 番茄投稿审查编辑
扮演严苛、客观的网文责编，输出结构化退修诊断报告与局部改写示范。
- 核心指令：[SKILL.md](skills/fanqie-editor/SKILL.md)
- 自动化硬指标质检脚本：[scripts/check_chapter.py](skills/fanqie-editor/scripts/check_chapter.py)（本地零幻觉检测长难句、AI 味高频词、排版、破折号、段落长度等）
- 三套按需加载的审查清单：
  - [opening_checklist.md](skills/fanqie-editor/references/opening_checklist.md)（黄金三章 / 开篇专审）
  - [chapter_checklist.md](skills/fanqie-editor/references/chapter_checklist.md)（单章发稿快审）
  - [longform_checklist.md](skills/fanqie-editor/references/longform_checklist.md)（长篇阶段防崩体检）

## 安装使用

将 `skills/` 下的目录复制到你的 Agent Skills 目录（例如 Antigravity / Gemini CLI）：

```bash
mkdir -p ~/.gemini/config/skills
cp -r skills/fanqie-author skills/fanqie-editor ~/.gemini/config/skills/
```

直接运行本地章节自动质检脚本：

```bash
python3 ~/.gemini/config/skills/fanqie-editor/scripts/check_chapter.py <章节文件或目录>
```

## 参考教程文档（`docs/`）

- [番茄小说投稿前必读_全系列完整教程.md](docs/番茄小说投稿前必读_全系列完整教程.md)
- [番茄小说投稿前自查清单_速查表.md](docs/番茄小说投稿前自查清单_速查表.md)
