# 课题范围

## 一句话
Notion→Obsidian 一站式迁移工具：解析Notion导出包 → 清洗Markdown → 生成Obsidian就绪的vault（含YAML frontmatter、资源路径修复、核心插件推荐配置）。

## 交付产物
- **CLI迁移脚本**（Python）：输入Notion导出zip → 输出Obsidian vault目录
- **Notion导出格式解析器**：处理CSV/Markdown混合导出、哈希文件名清理
- **迁移检查清单**（Markdown doc）：迁移前准备、迁移后验证步骤
- **核心插件推荐包**：包含迁移后建议安装的Obsidian插件列表及配置说明

## 明确边界
- 不做GUI / Web界面（纯CLI）
- 不做Obsidian插件（不做TypeScript）
- 不做同步方案配置（不做WebDAV/坚果云自动设置，仅在文档中给出推荐方案）
- 不做Notion API实时同步（只做一次性导出→迁移）
- 不做Obsidian移动端适配

## 截止日
2026-05-15（周五）

## 调用的能力/工具
- Python CLI开发
- Notion导出格式解析（CSV + Markdown + 附件）
- YAML frontmatter自动生成
- Obsidian vault目录结构（已有workspace即Obsidian vault，可直接验证）
- wave-writing-style（文档写作）

## 已知阻塞
- Notion导出包格式可能因版本不同有差异（需收集2-3个真实导出样本测试）
- 大附件/video导出处理（不在本次范围，仅处理图片+文档）
