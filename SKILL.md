# Notion → Obsidian 迁移助手

将 Notion 导出包（Markdown & CSV）一键转换为 Obsidian vault。

## 快速开始

```bash
python3 notion2obsidian.py --guide
```

进入交互式引导，一步步完成迁移。

## 直接使用

```bash
# 从 ZIP 导出迁移
python3 notion2obsidian.py Notion-Export.zip -o ~/obsidian-vault

# 从已解压目录迁移
python3 notion2obsidian.py Notion-Export/ -o ~/obsidian-vault

# 先预览效果
python3 notion2obsidian.py Notion-Export.zip --dry-run
```

## 功能

| 输入 | 输出 |
|---|---|
| Notion 导出 ZIP/目录 | Obsidian vault |
| UUID 后缀文件名 | 干净文件名 |
| `![](images/x.png)` | `![[_assets/x.png]]` + 图片集中到 `_assets/` |
| `[[页面 UUID]]` | `[[页面]]`（内部链接自动清洗） |
| 数据库 CSV | 索引表格 + 逐条独立笔记 |
| Callout HTML | `> [!tip/warning/note]` 格式 |
| Toggle HTML | `> [!FAQ]-` 折叠格式 |

## 前置条件

- Python 3.8+
- 零外部依赖

## 边界

- ✅ CLI 工具
- ❌ 无 GUI / Notion API / Obsidian 插件
- ❌ 仅处理图片，其他附件不下载

## 关于交互式引导

首次用户推荐使用 `--guide` 模式：

```
python3 notion2obsidian.py --guide
```

该模式会：
1. 引导你从 Notion 导出数据
2. 询问导出文件路径（支持拖拽）
3. 询问输出目录
4. 执行迁移并显示摘要
5. 提示下一步操作（打开 Obsidian、推荐插件）
