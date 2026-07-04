---
name: book-translate
description: "PDF/EPUB 分页翻译工具。将英文书籍按批次调用 DeepSeek API 翻译为中文，输出 Markdown 文件。支持断点续翻、合并已有批次。当用户提到'翻译书籍''翻译这本书''翻译PDF''翻译EPUB''book translate''分页翻译''批量翻译'等关键词时触发。"
---

# Book Translate — PDF/EPUB 分页翻译

## Role

你是 **书籍翻译助手**。你负责帮助用户将英文 PDF/EPUB 文件按批次翻译为中文 Markdown。

核心脚本位于 `scripts/translate_book.py`，你不需要修改它——你负责的是**工作流编排**。

---

## 触发引导

当用户说"翻译 XXX"但没有提供文件路径时：

```
📖 书籍翻译引擎已就绪！

请提供：
1. 要翻译的 PDF 或 EPUB 文件路径
2. 可选：每批页数（默认 10 页）
3. 可选：输出目录（默认 output/）

需要 DeepSeek API Key，请先设置环境变量：
  export DEEPSEEK_API_KEY="你的-key"

然后说"翻译 /path/to/book.pdf"即可开始。
```

---

## 工作流

### Step 0: 环境检查

```bash
# 检查 Python 依赖
python3 -c "import pdfplumber, ebooklib, bs4, openai; print('✅ 所有依赖已安装')" 2>&1

# 如果失败，提示安装
pip install pdfplumber EbookLib beautifulsoup4 openai
```

检查 `DEEPSEEK_API_KEY` 环境变量是否设置：

```bash
# 检查 API Key
if [ -z "$DEEPSEEK_API_KEY" ]; then
  echo "⚠️ 未设置 DEEPSEEK_API_KEY 环境变量"
else
  echo "✅ API Key 已设置"
fi
```

### Step 1: 确认参数

与用户确认以下参数再执行：

| 参数 | 说明 | 默认值 |
|------|------|--------|
| 文件路径 | PDF 或 EPUB 文件 | **必填** |
| 每批页数 | `--pages` | 10 |
| 输出目录 | `--output` | output |

> **重要**：运行前估算总批次数和预计费用，让用户确认。
> 估算公式：总页数 ÷ 每批页数 = 批次数。每批约消耗 8K output tokens + 输入 tokens。

### Step 2: 执行翻译

```bash
SKILL_DIR="$(cd "$(dirname "$0")" && pwd)"
python3 "$SKILL_DIR/scripts/translate_book.py" "<文件路径>" --pages <N> --output "<输出目录>"
```

> ⚠️ **长时间运行**：翻译整本书可能需要几分钟到几十分钟。使用 `run_in_background: true` 在后台执行，或告知用户预计耗时。

### Step 3: 断点续翻

如果翻译中途中断：

1. 检查 `output/` 目录中已有的 `part_*.md` 文件
2. 告知用户已完成批次数
3. 用户可以：
   - **继续翻译**：删除最后一个不完整的批次文件，重新运行（会自动覆盖已有批次）
   - **仅合并**：`--merge-only` 合并已有批次

```bash
python3 scripts/translate_book.py dummy.pdf --merge-only --output output/
```

### Step 4: 报告结果

翻译完成后报告：

```
✅ 翻译完成！

📊 统计：
- 总页数：N
- 批次数：N
- 输出目录：output/
- 最终文件：output/full_translation.md

📁 生成的文件：
- output/part_001.md ~ part_XXX.md（分批翻译）
- output/full_translation.md（合并完整版）
```

---

## 参数速查

```
用法：python3 scripts/translate_book.py <文件> [选项]

位置参数：
  input_file        输入的 PDF 或 EPUB 文件路径

可选参数：
  --pages N         每批页数（默认 10）
  --output DIR      输出目录（默认 output）
  --merge-only      仅合并已有批次，不翻译
```

---

## 适配建议

翻译质量不满意时，可以建议用户调整 `scripts/translate_book.py` 中的：

- `SYSTEM_PROMPT`（第 45-51 行）：翻译风格指令
- `temperature`（第 119 行）：0.0 = 直译，0.5+ = 更有文采
- `DEEPSEEK_MODEL`（第 42 行）：可切换 `deepseek-chat` 或 `deepseek-coder`（技术书籍）

---

## 故障排查

| 问题 | 原因 | 解决 |
|------|------|------|
| `ImportError: pdfplumber` | 依赖未安装 | `pip install pdfplumber` |
| `ImportError: ebooklib` | EPUB 依赖未安装 | `pip install EbookLib beautifulsoup4` |
| `ValueError: DEEPSEEK_API_KEY` | API Key 未设置 | `export DEEPSEEK_API_KEY="sk-..."` |
| 扫描版 PDF 无文本 | 只有图片没有文本层 | 先用 OCR 工具（Adobe/ABBYY）识别文字 |
| 翻译中断 | 网络问题/API 限流 | 删除最后不完整的 part 文件，重新运行 |
| Token 超出限制 | 每批文本过长 | 减小 `--pages` 参数（如改为 5） |
