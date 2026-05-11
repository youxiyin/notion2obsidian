# Notion → Obsidian 迁移助手

[![GitHub](https://img.shields.io/badge/GitHub-youxiyin/notion2obsidian-blue?logo=github)](https://github.com/youxiyin/notion2obsidian)
[![Python](https://img.shields.io/badge/python-3.8%2B-green)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

一键将 Notion 导出包（Markdown & CSV）转换为 Obsidian vault。

```bash
# 一键安装
curl -sL https://raw.githubusercontent.com/youxiyin/notion2obsidian/main/scripts/install.sh | bash

# 交互式引导（推荐）
notion2obsidian.py --guide

# 或直接迁移：
python3 notion2obsidian.py ~/Downloads/Notion-Export.zip -o ~/obsidian-vault

**前置条件：** Python 3.8+，零外部依赖。

```bash
# 先预览效果（不写文件）
python3 notion2obsidian.py ~/Downloads/Notion-Export.zip --dry-run
```

## 快速开始

## 功能

| 输入（Notion 导出） | 输出（Obsidian vault） |
|---|---|
| `文件名 abc123....md` | `文件名.md` + YAML frontmatter |
| `![](images/photo.png)` | `![[_assets/photo.png]]`（图片集中到 `_assets/`） |
| `[[页面 abc123...]]` | `[[页面]]`（内部链接 UUID 自动清除） |
| `<div class="notion-callout">💡...</div>` | `> [!tip]`（Obsidian callout 语法） |
| `<details><summary>...</summary>...</details>` | `> [!FAQ]-` 折叠格式 |
| `数据库 abc123....csv` | `databases/数据库名.md` + 每条记录独立笔记 |

## 文件清单

| 文件 | 用途 |
|---|---|
| `notion2obsidian.py` | 迁移工具主程序 |
| `migration-checklist.md` | 迁移前后检查清单 |
| `plugin-recommendations.md` | Obsidian 插件推荐及配置 |

## 迁移步骤

1. **从 Notion 导出数据**：Settings → Export → 格式选 "Markdown & CSV"
2. **运行迁移工具**：`python3 notion2obsidian.py Notion-Export.zip -o vault`
3. **在 Obsidian 中打开**：Open folder as vault → 选择输出目录
4. **推荐安装插件**：Dataview、Templater、Tag Wrangler（详见 `plugin-recommendations.md`）

## 已知限制

- 数据库导出为 CSV，关联/回滚/视图配置丢失
- 彩色文本/高亮降级为纯文本
- 内嵌内容（embed）取决于导出格式
- 注释/评论不包含在 Notion 导出中
- 仅处理图片文件，其他附件不下载

## 边界声明

- ✅ CLI 工具，纯 Python 标准库
- ❌ 无 GUI / Web 界面
- ❌ 非 Obsidian 插件（这是迁移脚本）
- ❌ 不接入 Notion API（只处理手动导出 ZIP）
- ❌ 不配置 WebDAV / 同步方案

## 许可

MIT
