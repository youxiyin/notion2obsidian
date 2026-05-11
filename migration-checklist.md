# Notion → Obsidian 迁移检查清单

> 迁移前准备 + 迁移后验证，确保一次性顺利完成。

## 一、迁移前准备

### 1.1 从 Notion 导出数据

1. 打开 Notion → **Settings & Members** → **Settings** → **Export content**
2. 导出格式选择：**Markdown & CSV**
3. 建议勾选 **Include subpages**（如需导出子页面）
4. 等待 Notion 生成并下载 ZIP 文件（大 workspace 可能需要几分钟）
5. 注意：Notion 桌面端在导出大量页面时可能卡死，建议用 Web 版本导出

### 1.2 准备目标目录

1. 创建一个空的 Obsidian vault 目录（或选择一个已有的 vault）
2. 备份已有数据（如果有）
3. 确保磁盘空间充足（Notion 导出包一般比原始数据大 20-30%）

### 1.3 已知限制（迁移前了解）

| 项目 | 处理方式 |
|---|---|
| **数据库（Database）** | 导出为 CSV，迁移工具生成索引表格 + 独立笔记 |
| **关联/回滚（Relations/Rollups）** | CSV 中仅保留原始数据值，关联关系丢失 |
| **内嵌内容（Embed）** | 取决于导出格式，部分可能丢失 |
| **注释/评论（Comments）** | Notion 导出不包含评论 |
| **彩色文本/高亮** | 降级为纯文本 |
| **复杂块类型（同步块、公式等）** | 降级为纯文本或 HTML 片段 |
| **附件/大文件** | 仅处理图片，其他附件不下载 |

## 二、运行迁移工具

```bash
# 从 ZIP 导出迁移
python3 notion2obsidian.py ~/Downloads/Notion-Export.zip -o ~/MyVault/来自Notion

# 从已解压的目录迁移
python3 notion2obsidian.py ~/Downloads/Notion-Export/ -o ~/MyVault/来自Notion

# 先预览效果（dry-run 模式）
python3 notion2obsidian.py ~/Downloads/Notion-Export.zip --dry-run
```

## 三、迁移后验证

### 3.1 基础检查

- [ ] 页面总数符合预期（与 Notion 中对比）
- [ ] 目录结构完整（子页面没有丢失）
- [ ] 中文字符正常显示（无乱码）
- [ ] 图片正常显示（`_assets/` 目录确认有图片文件）

### 3.2 内容检查

- [ ] 标题层级正确（# 一级 / ## 二级 / ### 三级）
- [ ] 加粗/斜体格式保留
- [ ] 有序列表和无序列表正确渲染
- [ ] 代码块语言标识完整
- [ ] 表格内容完整
- [ ] 内部链接可点击跳转（`[[Wiki Link]]` 格式）
- [ ] 外部链接正常
- [ ] 分割线正常显示

### 3.3 特殊元素检查

- [ ] Callout 区块以 Obsidian 格式显示（`> [!note/warning/tip/...]`）
- [ ] 折叠/切换块以折叠格式显示（`> [!FAQ]-`）
- [ ] 数据库内容生成了索引笔记
- [ ] 数据库记录生成了独立笔记
- [ ] 跨页面引用链接有效

## 四、推荐插件安装

安装以下 Obsidian 社区插件可提升使用体验：

| 插件 | 用途 | 安装方式 |
|---|---|---|
| **Dataview** | 查询/展示数据库笔记 | 社区插件市场搜索 |
| **Templater** | 笔记模板引擎 | 社区插件市场搜索 |
| **Editor Syntax Highlight** | 代码语法高亮 | 社区插件市场搜索 |
| **Paste URL into selection** | 快速粘贴链接 | 社区插件市场搜索 |
| **Tag Wrangler** | 标签管理 | 社区插件市场搜索 |

详细配置参考 `plugin-recommendations.md`。

## 五、清理

- 确认迁移无误后，可删除 Notion 导出 ZIP 和临时目录
- Notion 中的数据保持不变（迁移是复制，不是移动）
- 不需要立即删除 Notion 账号，建议保留一段过渡期

## 六、常见问题

### Q: 迁移后图片不显示？
A: 检查 `_assets/` 目录是否在 vault 根目录下。Obsidian 使用 `![[_assets/xxx.png]]` 语法引用，必须保证 `_assets/` 与笔记文件在同一个 vault 内。

### Q: 内部链接变成 `[[undefined]]`？
A: 这通常是因为 Notion 导出中页面链接使用了原始页面 ID。迁移工具已尝试清理 UUID，但如果链接指向的页面被跳过了，需要手动修复。

### Q: 数据库中的关联/回滚丢失？
A: 这是 Notion 导出格式的限制。CSV 只包含原始值，不包含关联关系。建议迁移后手工重建关键关联。
