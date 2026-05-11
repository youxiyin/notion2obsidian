# Obsidian 核心插件推荐包

> Notion 迁移后推荐的 Obsidian 插件清单及配置说明。

## 必备插件

### 1. Dataview

**用途**: 将迁移来的 CSV 数据库笔记转化为可查询的结构化数据。

```yaml
# 安装后，可在笔记开头添加以下 frontmatter 启用查询
---
database: "任务管理"
status: "进行中"
---
```

**示例查询**：列出所有来自"任务管理"数据库、状态为"进行中"的笔记
```dataview
TABLE database, status, created
FROM "databases"
WHERE database = "任务管理" AND status = "进行中"
SORT created DESC
```

### 2. Templater

**用途**: 迁移后快速创建新笔记模板。

```yaml
# 配置建议
template folder: _templates
auto jump to cursor: true
```

**推荐模板结构**: 在 vault 根目录创建 `_templates/` 文件夹，存放以下模板：
- `note.md` — 通用笔记模板
- `project.md` — 项目笔记模板
- `meeting.md` — 会议记录模板

### 3. Tag Wrangler

**用途**: 批量管理迁移产生的标签。

**配置**：直接安装即可使用。

**迁移后操作建议**：
1. 使用 Tag Wrangler 浏览所有 Notion 迁移过来的标签
2. 合并相似标签（如 "project" 和 "projects"）
3. 建立标签层级体系

## 推荐插件

| 插件 | 配置/说明 |
|---|---|
| **Editor Syntax Highlight** | 直接安装启用，自动生效 |
| **Paste URL into selection** | 直接安装启用，快捷键 `Cmd/Ctrl + V` 粘贴链接到选中文字 |
| **Calendar** | 在 vault 根目录创建 `daily/` 文件夹存储日记 |
| **Kanban** | 用于替代 Notion 看板视图 |
| **Excalidraw** | 替代 Notion 绘图/白板功能 |

## 进阶插件

| 插件 | 适用场景 |
|---|---|
| **Obsidian Git** | 自动备份 vault 到 GitHub |
| **Reminder** | 替代 Notion 提醒功能 |
| **Quick Add** | 快速捕获灵感，替代 Notion 快速笔记 |
| **Omnisearch** | 替代 Notion 搜索（比原生搜索更快） |

## 配置建议

### 1. 核心设置

```yaml
# 文件与链接
New link format: Shortest path when possible
Use [[Wikilinks]]: true
Default location for new attachments: _assets/

# 编辑器
Show frontmatter: true
Fold heading: true
Fold indent: true
```

### 2. hotkeys（快捷键）建议

| 操作 | 快捷键 |
|---|---|
| 打开快速切换 | `Cmd+P` |
| 插入模板 | `Cmd+Shift+T` |
| 打开今日日记 | `Cmd+Shift+D` |
| 切换源码模式 | `Cmd+/` |
| 插入维基链接 | `Cmd+K` |

### 3. 外观主题

推荐与 Notion 视觉风格接近的主题：
- **Minimal** — 极简风格，接近 Notion 的干净界面
- **Blue Topaz** — 国人开发，中文字体优化好
- **AnuPpuccin** — 多彩主题，适合视觉丰富的工作区
