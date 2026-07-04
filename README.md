# Book Translate — PDF/EPUB 分页翻译工具

将英文 PDF/EPUB 书籍按批次调用 DeepSeek API 翻译为中文 Markdown。支持断点续翻、合并已有批次。

## 功能

- 📄 支持 PDF 和 EPUB 两种格式
- 🔄 分批翻译，每 10 页为一批，避免上下文超限
- 💾 每批独立保存，支持断点续翻
- 📦 自动合并所有批次为完整翻译文件
- 🧠 使用 DeepSeek API，翻译质量优秀

## 安装

```bash
# 1. 安装 Python 依赖
pip install pdfplumber EbookLib beautifulsoup4 openai

# 2. 设置 API Key
export DEEPSEEK_API_KEY="sk-你的-key"
```

## 使用

```bash
# 翻译 PDF
python3 scripts/translate_book.py "book.pdf"

# 翻译 EPUB，自定义每批页数
python3 scripts/translate_book.py "book.epub" --pages 5

# 指定输出目录
python3 scripts/translate_book.py "book.pdf" --output my_translation/

# 仅合并已有批次（不重新翻译）
python3 scripts/translate_book.py dummy.pdf --merge-only --output output/
```

## 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `input_file` | PDF 或 EPUB 文件路径 | 必填 |
| `--pages N` | 每批页数 | 10 |
| `--output DIR` | 输出目录 | output |
| `--merge-only` | 仅合并已有批次 | — |

## 输出结构

```
output/
├── part_001.md          # 第 1 批翻译
├── part_002.md          # 第 2 批翻译
├── ...
└── full_translation.md  # 合并后的完整翻译
```

## 适配建议

翻译质量不满意时，可以调整 `scripts/translate_book.py` 中的：

- `SYSTEM_PROMPT` — 翻译风格指令
- `temperature` — `0.0` 直译，`0.5+` 更有文采
- `DEEPSEEK_MODEL` — 可选 `deepseek-chat` 或 `deepseek-coder`（技术书籍）

## Claude Code 集成

本仓库也是一个 [Claude Code](https://claude.ai/code) 技能。将仓库克隆到 `.claude/skills/book-translate/` 即可在 Claude Code 中使用：

```
翻译 books/atomic-habits.pdf
```

## 故障排查

| 问题 | 原因 | 解决 |
|------|------|------|
| `ImportError: pdfplumber` | 依赖未安装 | `pip install pdfplumber` |
| `ImportError: ebooklib` | EPUB 依赖未安装 | `pip install EbookLib beautifulsoup4` |
| `ValueError: DEEPSEEK_API_KEY` | API Key 未设置 | `export DEEPSEEK_API_KEY="sk-..."` |
| 扫描版 PDF 无文本 | 只有图片 | 先用 OCR 工具识别文字 |
| 翻译中断 | 网络/限流 | 删除最后不完整的 part 文件，重新运行 |
| Token 超出限制 | 每批文本过长 | 减小 `--pages` 参数（如改为 5） |

## License

MIT
