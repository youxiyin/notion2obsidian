#!/usr/bin/env python3
"""
notion2obsidian.py — Notion Markdown & CSV export → Obsidian vault migration tool.

Usage:
    python3 notion2obsidian.py <notion-export.zip> [-o <output-vault-dir>]

Features:
    • Extracts Notion export ZIP (or takes an extracted directory)
    • Strips 32‑character UUID suffixes from filenames
    • Generates YAML frontmatter (title, aliases, created date, tags)
    • Fixes relative image paths (Notion images in subfolders → vault assets/)
    • Converts callout <div> HTML → Obsidian callout blocks
    • Converts toggle <details>/<summary> HTML → Obsidian callouts
    • Converts database CSV exports to individual markdown notes
    • Fixes internal [[wiki‑links]] between migrated pages
    • Collects all images into a single _assets/ directory

Boundaries (what this tool does NOT do):
    • No GUI / web interface
    • No Notion API real-time sync
    • No Obsidian plugin (this is a CLI migration tool)
    • No sync/WebDAV/cloud configuration

Requires: Python 3.8+ (stdlib only — no external dependencies)
"""

import argparse
import csv
import io
import os
import re
import shutil
import sys
import zipfile
from datetime import datetime
from pathlib import Path

# ── Constants ──────────────────────────────────────────────────────────────

UUID_PATTERN = re.compile(r"\s[a-f0-9]{32,}")
NOTION_IMG_PATTERN = re.compile(r"!\[(.*?)\]\(([^)]+)\)")
INTERNAL_LINK_PATTERN = re.compile(r"\[\[([^\]]+)\]\]")
HTML_CALLOUT_PATTERN = re.compile(
    r'<div\s+class="notion-[^"]*callout[^"]*"[^>]*>'
    r'(.*?)'
    r'</div>',
    re.DOTALL,
)
HTML_TOGGLE_PATTERN = re.compile(
    r'<details[^>]*>(.*?)</details>',
    re.DOTALL,
)
# Notion markdown export sometimes uses pipe‑style tables but with leading/trailing pipes
HTML_TABLE_PATTERN = re.compile(r'<table[^>]*>(.*?)</table>', re.DOTALL)


class Notion2Obsidian:
    """Main migration engine."""

    def __init__(self, input_path: str, output_dir: str, dry_run: bool = False):
        self.input_path = Path(input_path)
        self.output_dir = Path(output_dir)
        self.dry_run = dry_run
        self.temp_dir = None
        self.work_dir = None  # where extracted/input files live
        self.image_counter = 0
        self.stats = {
            "pages": 0,
            "csves_processed": 0,
            "images_copied": 0,
            "links_fixed": 0,
            "callouts_converted": 0,
            "toggles_converted": 0,
            "uuids_stripped": 0,
            "errors": 0,
            "frontmatters_added": 0,
        }
        self._copied_asset_sources = set()  # track already-copied source paths for dedup

    # ── Entry point ────────────────────────────────────────────────────────

    def run(self):
        print(f"🔍 Input: {self.input_path}")
        print(f"📁 Output: {self.output_dir}")

        # Phase 1: Prepare work directory
        self._prepare_workdir()

        # Phase 2: Scan & rename files
        self._strip_uuids()

        # Phase 3: Process markdown files
        self._process_markdown_files()

        # Phase 4: Process CSV databases
        self._process_csv_files()

        # Phase 5: Collect assets
        self._collect_assets()

        # Phase 6: Clean up temp
        self._cleanup()

        self._print_summary()

    def _prepare_workdir(self):
        if self.input_path.suffix.lower() == ".zip":
            print("📦 Extracting ZIP...")
            self.temp_dir = self.output_dir.parent / f".tmp_{self.output_dir.name}"
            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir)
            with zipfile.ZipFile(str(self.input_path), "r") as zf:
                zf.extractall(str(self.temp_dir))
            # Detect single top-level directory (common ZIP structure)
            contents = [c for c in self.temp_dir.iterdir() if c.name != "__MACOSX"]
            if len(contents) == 1 and contents[0].is_dir():
                self.work_dir = contents[0]
            else:
                self.work_dir = self.temp_dir
        elif self.input_path.is_dir():
            self.work_dir = self.input_path
        else:
            print(f"❌ Input must be a .zip file or directory: {self.input_path}")
            sys.exit(1)

        # Create output vault directory
        if not self.dry_run:
            self.output_dir.mkdir(parents=True, exist_ok=True)

        print(f"   Work directory: {self.work_dir}")

    def _strip_uuids(self):
        """Rename all .md and image files by removing the 32-char UUID suffix.
        Detects and resolves filename collisions with -1, -2 suffixes.
        """
        print("🔧 Stripping UUID suffixes from filenames...")

        # Phase 1: collect all rename operations
        ops = []  # (old_path, new_path)
        for root, dirs, files in os.walk(str(self.work_dir)):
            for fname in files:
                old_path = Path(root) / fname
                stem = old_path.stem
                ext = old_path.suffix.lower()
                if ext not in (".md", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".bmp"):
                    continue
                new_stem = UUID_PATTERN.sub("", stem).strip()
                if new_stem == stem:
                    continue
                if not new_stem:
                    new_stem = "untitled"
                ops.append((old_path, Path(root) / (new_stem + ext)))

        if not ops:
            print("   No UUID suffixes found")
            return

        # Phase 2: group by target path to detect collisions
        seen = {}  # new_path -> list[old_path]
        for old_path, new_path in ops:
            seen.setdefault(new_path, []).append(old_path)

        # Phase 3: resolve collisions and execute renames
        executed = []
        for new_path, old_paths in seen.items():
            # Also check if target already exists on disk (not from our rename ops)
            existing_targets = {op[0] for op in ops}  # paths being renamed FROM
            if len(old_paths) == 1:
                # Single source: check if target path is already occupied
                old_path = old_paths[0]
                dst = new_path
                counter = 1
                while dst.exists() and dst not in existing_targets:
                    stem = new_path.stem
                    ext = new_path.suffix
                    dst = new_path.parent / f"{stem}-{counter}{ext}"
                    counter += 1
                if not self.dry_run:
                    old_path.rename(dst)
                executed.append((old_path.name, dst.name))
                self.stats["uuids_stripped"] += 1
            else:
                # Collision: multiple sources map to same target
                for i, old_path in enumerate(old_paths):
                    stem = new_path.stem
                    ext = new_path.suffix
                    dst = new_path.parent / f"{stem}-{i + 1}{ext}"
                    if not self.dry_run:
                        old_path.rename(dst)
                    executed.append((old_path.name, dst.name))
                    self.stats["uuids_stripped"] += 1

        print(f"   Renamed {len(executed)} files (UUIDs removed)")

    def _process_markdown_files(self):
        """Walk the work directory, process each .md file."""
        print("\n📝 Processing markdown files...")
        md_files = []
        for root, dirs, files in os.walk(str(self.work_dir)):
            for fname in files:
                if fname.lower().endswith(".md"):
                    md_files.append(Path(root) / fname)

        total = len(md_files)
        for i, md_path in enumerate(md_files, 1):
            rel = md_path.relative_to(self.work_dir)
            if total > 5:
                print(f"   [{i}/{total}] {rel}")
            self._process_one_markdown(md_path)

        print(f"   Processed {self.stats['pages']} markdown pages")

    def _process_one_markdown(self, md_path: Path):
        """Process a single markdown file."""
        try:
            content = md_path.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            print(f"   ⚠️  Error reading {md_path}: {e}")
            self.stats["errors"] += 1
            return

        original_content = content
        name = md_path.stem
        self.stats["pages"] += 1

        # Step 1: Extract metadata from existing frontmatter or headers
        metadata = self._extract_metadata(content, name)

        # Step 2: Convert callout HTML → Obsidian callout blocks
        content = self._convert_callouts(content)

        # Step 3: Convert toggle HTML → Obsidian callout blocks (toggle variant)
        content = self._convert_toggles(content)

        # Step 4: Strip any remaining raw HTML that Obsidian won't handle
        content = self._strip_obsolete_html(content)

        # Step 5: Fix image paths
        content = self._fix_image_paths(content, md_path)

        # Step 6: Fix internal wiki-links
        content = self._fix_internal_links(content)

        # Step 7: Add YAML frontmatter
        content = self._add_frontmatter(content, metadata)

        if self.dry_run:
            return

        # Determine output path (preserve relative directory structure)
        rel_path = md_path.relative_to(self.work_dir)
        out_path = self.output_dir / rel_path

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content, encoding="utf-8")

    def _has_yaml_frontmatter(self, content: str) -> bool:
        """Check if content already has YAML frontmatter."""
        return content.lstrip().startswith("---")

    def _extract_metadata(self, content: str, filename: str) -> dict:
        """Extract title, creation date, tags from content."""
        meta = {
            "title": filename,
            "date": None,
            "tags": [],
            "aliases": [],
            "has_frontmatter": False,
        }

        # Try existing YAML frontmatter
        if content.lstrip().startswith("---"):
            parts = content.lstrip().split("---", 2)
            if len(parts) >= 3:
                yaml_block = parts[1]
                # Extract title
                title_match = re.search(r"^title:\s*(.+)$", yaml_block, re.MULTILINE)
                if title_match:
                    meta["title"] = title_match.group(1).strip().strip('"').strip("'")
                meta["has_frontmatter"] = True

        # Extract first heading as title (fallback)
        if not meta["title"] or meta["title"] == filename:
            h1_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
            if h1_match:
                meta["title"] = h1_match.group(1).strip()

        # Try to extract date from content or filename
        date_match = re.search(r"(\d{4}-\d{2}-\d{2})", content)
        if date_match:
            meta["date"] = date_match.group(1)

        # Tags from existing frontmatter
        if meta["has_frontmatter"]:
            parts = content.lstrip().split("---", 2)
            if len(parts) >= 3:
                yaml_block = parts[1]
                tags_match = re.search(r"^tags:\s*\[(.*?)\]", yaml_block, re.MULTILINE)
                if tags_match:
                    meta["tags"] = [t.strip().strip('"').strip("'") for t in tags_match.group(1).split(",")]

        return meta

    def _convert_callouts(self, content: str) -> str:
        """Convert Notion callout HTML to Obsidian callout syntax."""

        def _replace_callout(match):
            inner = match.group(1)
            self.stats["callouts_converted"] += 1

            # Detect callout type from class or emoji
            callout_type = "note"
            emoji_match = re.search(r'<span[^>]*class="notion-[^"]*emoji[^"]*"[^>]*>(.*?)</span>', inner)
            if emoji_match:
                emoji = emoji_match.group(1).strip()
                callout_type = self._emoji_to_callout_type(emoji)
                # Remove the emoji span from inner content
                inner = re.sub(
                    r'<span[^>]*class="notion-[^"]*emoji[^"]*"[^>]*>.*?</span>',
                    "",
                    inner,
                    count=1,
                )

            # Clean up remaining inline styles/classes
            inner = re.sub(r'<(div|span)[^>]*>', "", inner)
            inner = re.sub(r'</(div|span)>', "", inner)
            inner = inner.strip()

            return f"> [!{callout_type}]\n> " + "\n> ".join(inner.split("\n"))

        return HTML_CALLOUT_PATTERN.sub(_replace_callout, content)

    def _convert_toggles(self, content: str) -> str:
        """Convert Notion toggle HTML (<details>/<summary>) to Obsidian callout."""

        def _replace_toggle(match):
            inner = match.group(1)
            self.stats["toggles_converted"] += 1

            # Extract summary
            summary_match = re.search(r"<summary>(.*?)</summary>", inner, re.DOTALL)
            summary = summary_match.group(1).strip() if summary_match else "Toggle"

            # Extract details (everything after summary)
            details = re.sub(r"<summary>.*?</summary>", "", inner, flags=re.DOTALL)
            details = re.sub(r"<(div|span)[^>]*>", "", details)
            details = re.sub(r"</(div|span)>", "", details)
            details = details.strip()

            if details:
                return (
                    f"> [!FAQ]- {summary}\n"
                    + "> " + "\n> ".join(details.split("\n"))
                )
            return summary

        return HTML_TOGGLE_PATTERN.sub(_replace_toggle, content)

    def _emoji_to_callout_type(self, emoji: str) -> str:
        """Map common Notion callout emojis to Obsidian callout types."""
        mapping = {
            "⚠️": "warning",
            "❗": "warning",
            "🚨": "danger",
            "💡": "tip",
            "💪": "tip",
            "✅": "success",
            "✔️": "success",
            "❓": "question",
            "❔": "question",
            "ℹ️": "info",
            "📝": "note",
            "📌": "note",
            "🔗": "link",
            "🔥": "danger",
            "🚀": "tip",
            "🎯": "todo",
            "📋": "todo",
            "💬": "quote",
            "📢": "abstract",
            "📊": "abstract",
            "🗓️": "abstract",
            "🔧": "bug",
            "🐛": "bug",
            "💻": "example",
        }
        return mapping.get(emoji, "note")

    def _strip_obsolete_html(self, content: str) -> str:
        """Remove or convert HTML that Obsidian won't render."""
        # Strip <figure> and <figcaption> (Notion sometimes wraps images)
        content = re.sub(r"</?figure[^>]*>", "", content)
        content = re.sub(r"</?figcaption[^>]*>", "", content)
        # Strip <span> with only styles (no semantic content)
        content = re.sub(r"<span[^>]*style=[^>]*>(.*?)</span>", r"\1", content)
        return content

    def _copy_to_assets(self, src_path: Path) -> str:
        """Copy a file to _assets/, auto-rename on name collision. Returns the final filename."""
        if self.dry_run:
            return src_path.name
        # Dedup: same source path already copied
        for existing_src, existing_dest_name in self._copied_asset_sources:
            if existing_src == src_path:
                return existing_dest_name
        assets_dir = self.output_dir / "_assets"
        assets_dir.mkdir(parents=True, exist_ok=True)
        dest = assets_dir / src_path.name
        if dest.exists():
            stem = dest.stem
            ext = dest.suffix
            counter = 1
            while True:
                candidate = assets_dir / f"{stem}-{counter}{ext}"
                if not candidate.exists():
                    dest = candidate
                    break
                counter += 1
        shutil.copy2(str(src_path), str(dest))
        self._copied_asset_sources.add((src_path.resolve(), dest.name))
        self.stats["images_copied"] += 1
        return dest.name

    def _fix_image_paths(self, content: str, md_path: Path) -> str:
        """Update image references to point to vault assets directory."""
        def _replace_img(match):
            alt = match.group(1)
            src = match.group(2)

            # Skip external URLs
            if src.startswith(("http://", "https://", "data:")):
                return match.group(0)

            img_path = (md_path.parent / src).resolve()

            # Check if the image file exists
            if img_path.exists():
                asset_name = self._copy_to_assets(img_path)
                return f"![[_assets/{asset_name}|{alt}]]" if alt else f"![[_assets/{asset_name}]]"

            # Try without UUID suffix
            stem = img_path.stem
            cleaned_stem = UUID_PATTERN.sub("", stem).strip()
            if cleaned_stem and cleaned_stem != stem:
                for candidate in md_path.parent.iterdir():
                    if candidate.stem == cleaned_stem:
                        asset_name = self._copy_to_assets(candidate)
                        return f"![[_assets/{asset_name}|{alt}]]" if alt else f"![[_assets/{asset_name}]]"

            return match.group(0)

        return NOTION_IMG_PATTERN.sub(_replace_img, content)

    def _fix_internal_links(self, content: str) -> str:
        """Fix internal [[wiki-links]] — strip UUIDs from linked page names."""
        def _replace_link(match):
            link_text = match.group(1)
            # Strip UUID from the link target
            cleaned = UUID_PATTERN.sub("", link_text).strip()
            if cleaned != link_text:
                self.stats["links_fixed"] += 1
                return f"[[{cleaned}]]"
            return match.group(0)

        return INTERNAL_LINK_PATTERN.sub(_replace_link, content)

    def _add_frontmatter(self, content: str, metadata: dict) -> str:
        """Add YAML frontmatter if not already present."""
        if self._has_yaml_frontmatter(content):
            return content

        frontmatter = ["---"]
        frontmatter.append(f'title: "{metadata["title"]}"')
        if metadata["date"]:
            frontmatter.append(f'created: {metadata["date"]}')
        if metadata["tags"]:
            tags_str = ", ".join(f'"{t}"' for t in metadata["tags"])
            frontmatter.append(f"tags: [{tags_str}]")
        # Add source tag
        frontmatter.append('source: "notion-import"')
        frontmatter.append("---")

        self.stats["frontmatters_added"] += 1
        return "\n".join(frontmatter) + "\n" + content

    # ── CSV Database Processing ────────────────────────────────────────────

    def _process_csv_files(self):
        """Convert Notion database CSVs into individual markdown notes."""
        print("\n📊 Processing CSV databases...")
        csv_files = []
        for root, dirs, files in os.walk(str(self.work_dir)):
            for fname in files:
                if fname.lower().endswith(".csv"):
                    csv_files.append(Path(root) / fname)

        if not csv_files:
            print("   No CSV files found")
            return

        for csv_path in csv_files:
            self._process_one_csv(csv_path)

        print(f"   Processed {self.stats['csves_processed']} CSV databases")

    def _process_one_csv(self, csv_path: Path):
        """Convert a single CSV database into markdown notes."""
        try:
            content = csv_path.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            print(f"   ⚠️  Error reading CSV {csv_path}: {e}")
            self.stats["errors"] += 1
            return

        # Try reading as CSV
        try:
            reader = csv.DictReader(io.StringIO(content))
            rows = list(reader)
        except Exception as e:
            print(f"   ⚠️  Could not parse CSV {csv_path}: {e}")
            self.stats["errors"] += 1
            return

        if not rows or not reader.fieldnames:
            return

        db_name = csv_path.stem
        cleaned_name = UUID_PATTERN.sub("", db_name).strip() or "Database"
        fields = reader.fieldnames

        # Create a database index note
        index_lines = ["---", f'title: "{cleaned_name}"', "source: notion-database-import", f'db_name: "{cleaned_name}"', "---", ""]
        index_lines.append(f"# {cleaned_name}")
        index_lines.append("")
        index_lines.append(f"| {' | '.join(fields)} |" if fields else "")
        if fields:
            index_lines.append(f"|{'|'.join(['---'] * len(fields))}|")
        for row in rows:
            index_lines.append(f"| {' | '.join(row.get(f, '') for f in fields)} |")
        index_lines.append("")

        if not self.dry_run:
            index_path = self.output_dir / "databases" / f"{cleaned_name}.md"
            index_path.parent.mkdir(parents=True, exist_ok=True)
            index_path.write_text("\n".join(index_lines), encoding="utf-8")
        self.stats["csves_processed"] += 1

        # Also create individual notes for each row if there's a "Name" or "Title" field
        name_field = None
        for candidate in ("Name", "Title", "name", "title", "Task", "Project"):
            if candidate in fields:
                name_field = candidate
                break

        if name_field:
            for row in rows:
                row_name = row.get(name_field, "").strip()
                if not row_name:
                    continue
                # Sanitize filename
                safe_name = re.sub(r'[\\/*?:"<>|]', "", row_name)[:100]
                if not safe_name:
                    continue

                note_lines = [
                    "---",
                    f'title: "{row_name}"',
                    f'database: "{cleaned_name}"',
                    "source: notion-database-import",
                    "---",
                    "",
                    f"# {row_name}",
                    "",
                ]
                for f in fields:
                    val = row.get(f, "").strip()
                    if val:
                        note_lines.append(f"**{f}:** {val}")
                        note_lines.append("")

                if not self.dry_run:
                    note_path = self.output_dir / "databases" / f"{safe_name}.md"
                    note_path.parent.mkdir(parents=True, exist_ok=True)
                    note_path.write_text("\n".join(note_lines), encoding="utf-8")

    # ── Asset Collection ───────────────────────────────────────────────────

    def _collect_assets(self):
        """Copy remaining image/media files into _assets/ if not already done."""
        print("\n📎 Collecting assets...")
        image_extensions = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".bmp", ".ico"}

        count = 0
        for root, dirs, files in os.walk(str(self.work_dir)):
            for fname in files:
                ext = Path(fname).suffix.lower()
                if ext not in image_extensions:
                    continue
                src = Path(root) / fname
                if any(src.resolve() == s for s, _ in self._copied_asset_sources):
                    continue
                self._copy_to_assets(src)
                count += 1

        if count:
            print(f"   Copied {count} assets to _assets/")

    def _cleanup(self):
        """Remove temp extraction directory."""
        if self.temp_dir and self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
            print(f"\n🧹 Cleaned up temp directory")

    def _print_summary(self):
        print("\n" + "=" * 50)
        print("📋 Migration Summary")
        print("=" * 50)
        print(f"   Pages processed:      {self.stats['pages']}")
        print(f"   Databases converted:  {self.stats['csves_processed']}")
        print(f"   UUIDs stripped:       {self.stats['uuids_stripped']}")
        print(f"   Images copied:        {self.stats['images_copied']}")
        print(f"   Frontmatters added:   {self.stats['frontmatters_added']}")
        print(f"   Callouts converted:   {self.stats['callouts_converted']}")
        print(f"   Toggles converted:    {self.stats['toggles_converted']}")
        print(f"   Links fixed:          {self.stats['links_fixed']}")
        if self.stats["errors"]:
            print(f"   ⚠️  Errors:              {self.stats['errors']}")
        print("=" * 50)


# ── CLI Entry Point ────────────────────────────────────────────────────────

def guide_mode():
    """Interactive guide mode for non-technical users."""
    print()
    print("=" * 56)
    print("   🚀 Notion → Obsidian 迁移助手 · 交互式引导")
    print("=" * 56)
    print()
    print("欢迎！我会一步一步带你完成迁移。")
    print()

    # Step 1: Notion export
    print("📋 第 1 步：从 Notion 导出数据")
    print("   在 Notion 中点击右上角 ••• → Export → 格式选「Markdown & CSV」")
    print("   → 下载 ZIP 文件到电脑")
    print()
    while True:
        ans = input("   已经导出了吗？(y/n): ").strip().lower()
        if ans == "y":
            break
        elif ans == "n":
            print("   先导出再来~ 我等你。")
            print()
        else:
            print("   请输入 y 或 n")

    # Step 2: Get input path
    print()
    print("📂 第 2 步：告诉我你的 Notion 导出文件在哪")
    print("   把 ZIP 文件拖到终端窗口，路径会自动填入")
    print()
    while True:
        raw = input("   路径: ").strip().strip("'\"").strip()
        if not raw:
            print("   路径不能为空")
            continue
        p = Path(raw).expanduser()
        if p.suffix.lower() == ".zip" and p.exists():
            input_path = str(p)
            break
        if p.is_dir():
            # Check if there are markdown files inside
            has_md = any(f.suffix.lower() == ".md" for f in p.rglob("*"))
            if has_md:
                input_path = str(p)
                break
            print("   目录里没找到 .md 文件，确定这是 Notion 导出目录吗？")
        else:
            print(f"   找不到这个文件或目录: {p}")

    # Step 3: Output path
    print()
    print("📁 第 3 步：输出到哪个目录？")
    default_out = "~/obsidian-vault"
    print(f"   直接回车使用默认: {default_out}")
    print("   也可以自己输入路径（支持拖拽文件夹）")
    print()
    raw = input("   路径: ").strip().strip("'\"").strip()
    output_path = Path(raw).expanduser() if raw else Path(default_out).expanduser()

    # Step 4: Preview + confirm
    print()
    print("📋 摘要预览：")
    print(f"   输入: {input_path}")
    print(f"   输出: {output_path}")
    print()
    ans = input("   确认执行？(Y/n): ").strip().lower()
    if ans == "n":
        print("   已取消。")
        return

    # Step 5: Run migration
    print()
    print("=" * 56)
    print("   开始迁移...")
    print("=" * 56)
    migrator = Notion2Obsidian(
        input_path=input_path,
        output_dir=str(output_path),
        dry_run=False,
    )
    migrator.run()

    # Step 6: Next steps
    print()
    print("=" * 56)
    print("   ✅ 迁移完成！接下来做什么？")
    print("=" * 56)
    print()
    print("1. 打开 Obsidian")
    print(f"2. 设置 → 打开别的仓库 → 选择文件夹: {output_path}")
    print("3. 开始浏览你的笔记！")
    print()
    print("💡 推荐安装插件（设置 → 社区插件 → 浏览）:")
    print("   • Dataview — 数据库笔记查询")
    print("   • Templater — 笔记模板")
    print("   • Tag Wrangler — 标签批量管理")
    print()
    print("📄 详细指南见: migration-checklist.md")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="Notion → Obsidian migration tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Quick migration from ZIP
  python3 notion2obsidian.py ~/Downloads/Notion-Export.zip -o ~/my-obsidian-vault

  # Interactive guide (recommended for first-time users)
  python3 notion2obsidian.py --guide

  # Preview without writing
  python3 notion2obsidian.py ~/Downloads/Notion-Export.zip --dry-run
        """,
    )
    parser.add_argument("input", nargs="?", help="Path to Notion export .zip file or extracted directory")
    parser.add_argument("-o", "--output", default="./obsidian-vault", help="Output Obsidian vault directory (default: ./obsidian-vault)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done without making changes")
    parser.add_argument("--guide", action="store_true", help="Interactive guided mode (recommended for first-time users)")

    args = parser.parse_args()

    if args.guide:
        guide_mode()
        return

    if not args.input:
        parser.print_help()
        print()
        print("💡 首次使用? 试试 --guide 交互模式:")
        print("   python3 notion2obsidian.py --guide")
        return

    migrator = Notion2Obsidian(
        input_path=args.input,
        output_dir=args.output,
        dry_run=args.dry_run,
    )
    migrator.run()


if __name__ == "__main__":
    main()
