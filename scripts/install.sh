#!/bin/bash
# install.sh — One-command install for notion2obsidian
#
# Usage:
#   curl -sL https://raw.githubusercontent.com/YOUR_USER/notion2obsidian/main/scripts/install.sh | bash
#
# Or from a local copy:
#   bash scripts/install.sh

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

echo ""
echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}  Notion → Obsidian 迁移助手 · 一键安装${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# ── Check Python ──────────────────────────────────────────────────────────

PYTHON=""
for cmd in python3 python python3.12 python3.11 python3.10 python3.9 python3.8; do
    if command -v "$cmd" &>/dev/null; then
        VER=$("$cmd" --version 2>&1 | grep -oE '[0-9]+\.[0-9]+' | head -1)
        MAJOR=${VER%%.*}
        MINOR=${VER#*.}
        if [ "$MAJOR" -ge 3 ] && [ "$MINOR" -ge 8 ]; then
            PYTHON="$cmd"
            echo -e "${GREEN}✅ 已检测到 Python: $cmd ($VER)${NC}"
            break
        fi
    fi
done

if [ -z "$PYTHON" ]; then
    echo -e "${RED}❌ 需要 Python 3.8+，未找到。${NC}"
    echo ""
    echo -e "${YELLOW}💡 安装方法：${NC}"
    echo "   Mac: brew install python"
    echo "   Linux: sudo apt install python3 或 sudo yum install python3"
    echo "   Windows: https://python.org/downloads/"
    echo ""
    exit 1
fi

# ── Determine install location ────────────────────────────────────────────

INSTALL_DIR="${HOME}/.local/bin"
mkdir -p "$INSTALL_DIR"

# Determine source: prefer local file, fallback to GitHub raw
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
SOURCE="${PROJECT_DIR}/notion2obsidian.py"

if [ ! -f "$SOURCE" ]; then
    echo -e "${YELLOW}⚠️  本地未找到，尝试从 GitHub 下载...${NC}"
    GH_URL="https://raw.githubusercontent.com/YOUR_USER/notion2obsidian/main/notion2obsidian.py"
    SOURCE="/tmp/notion2obsidian.py"
    if ! curl -sL --fail "$GH_URL" -o "$SOURCE"; then
        echo -e "${RED}❌ 下载失败，请检查网络或手动下载。${NC}"
        echo "   项目地址: https://github.com/YOUR_USER/notion2obsidian"
        exit 1
    fi
fi

# ── Copy script ───────────────────────────────────────────────────────────

cp "$SOURCE" "${INSTALL_DIR}/notion2obsidian.py"
chmod +x "${INSTALL_DIR}/notion2obsidian.py"

echo -e "${GREEN}✅ 已安装到: ${INSTALL_DIR}/notion2obsidian.py${NC}"

# ── Check PATH ───────────────────────────────────────────────────────────

if [[ ":$PATH:" != *":${INSTALL_DIR}:"* ]]; then
    echo ""
    echo -e "${YELLOW}⚠️  ${INSTALL_DIR} 不在 PATH 中，添加以下内容到 ~/.zshrc 或 ~/.bashrc：${NC}"
    echo '   export PATH="$HOME/.local/bin:$PATH"'
    echo ""
    echo -e "${YELLOW}   然后运行: source ~/.zshrc${NC}"
    echo ""
    echo -e "${YELLOW}   或者直接使用完整路径:${NC}"
    echo -e "   ${GREEN}   ${INSTALL_DIR}/notion2obsidian.py --guide${NC}"
else
    echo -e "${GREEN}✅ ${INSTALL_DIR} 已在 PATH 中${NC}"
    echo ""
    echo -e "${GREEN}🚀 使用方式：${NC}"
    echo "   notion2obsidian.py --guide              # 交互式引导（推荐）"
    echo "   notion2obsidian.py Notion-Export.zip -o ~/vault  # 直接迁移"
fi

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  安装完成！运行 --guide 开始迁移${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
