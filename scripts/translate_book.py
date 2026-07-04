#!/usr/bin/env python3
"""
PDF/EPUB 分页翻译工具
- 支持输入 .pdf 或 .epub 文件
- 每 10 页为一批，调用 DeepSeek API 翻译成中文
- 输出到 output/ 目录，每批保存为 part_xxx.md
- 最后合并所有部分为 full_translation.md
"""

import os
import sys
import re
import json
import time
import argparse
from pathlib import Path

# 文件解析库
try:
    import pdfplumber
except ImportError:
    pdfplumber = None

try:
    import ebooklib
    from ebooklib import epub
    from bs4 import BeautifulSoup
except ImportError:
    ebooklib = None
    epub = None

# DeepSeek API (使用 OpenAI 兼容接口)
from openai import OpenAI

# ================== 配置 ==================
DEFAULT_PAGES_PER_BATCH = 10
DEFAULT_OUTPUT_DIR = "output"
# DeepSeek API 配置
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
# 请通过环境变量设置 DEEPSEEK_API_KEY
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = "deepseek-chat"  # 或者 "deepseek-coder"

# 翻译系统提示
SYSTEM_PROMPT = (
    "你是一位专业的书籍翻译专家。请将用户提供的英文内容翻译成简体中文。"
    "要求：\n"
    "1. 保持原文的风格、语气和段落结构；\n"
    "2. 专业术语翻译准确；\n"
    "3. 只输出翻译结果，不要添加任何解释或额外评论。"
)

# ================== 辅助函数 ==================
def setup_api_client():
    """初始化 DeepSeek API 客户端"""
    if not DEEPSEEK_API_KEY:
        raise ValueError("请在环境变量 DEEPSEEK_API_KEY 中设置你的 API Key")
    return OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

def extract_text_from_pdf(pdf_path):
    """从 PDF 提取每页文本，返回列表（每个元素为一页）"""
    if pdfplumber is None:
        raise ImportError("请安装 pdfplumber: pip install pdfplumber")
    pages_text = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                pages_text.append(text.strip())
            else:
                pages_text.append("")  # 空页占位
    return pages_text

def extract_text_from_epub(epub_path):
    """从 EPUB 提取文本，按 HTML 分页粗略分为页面（按字符数估算）"""
    if epub is None:
        raise ImportError("请安装 EbookLib 和 beautifulsoup4: pip install EbookLib beautifulsoup4")
    book = epub.read_epub(epub_path)
    all_text = []
    # 遍历所有文档项
    for item in book.get_items():
        if item.get_type() == ebooklib.ITEM_DOCUMENT:
            soup = BeautifulSoup(item.get_content(), 'html.parser')
            text = soup.get_text(separator='\n', strip=True)
            if text:
                all_text.append(text)
    # 合并所有文本，然后按每 3000 字符估算为一页（实际可调整）
    full_text = "\n\n".join(all_text)
    # 按段落大致分页（每 2500-3500 字符一页，模仿真实页面）
    approx_page_size = 3000
    pages = []
    for i in range(0, len(full_text), approx_page_size):
        pages.append(full_text[i:i+approx_page_size])
    return pages

def batch_pages(pages, batch_size):
    """将页列表按 batch_size 分组，返回每组文本列表"""
    batches = []
    for i in range(0, len(pages), batch_size):
        batch_pages = pages[i:i+batch_size]
        batch_text = "\n\n".join(batch_pages)
        batches.append((i//batch_size + 1, batch_text))  # (批次号, 文本)
    return batches

def translate_batch(client, batch_num, text, max_retries=3):
    """调用 DeepSeek API 翻译一批文本，返回中文结果"""
    # 估算 token 数，若过长则提前警告（DeepSeek 上下文约 32K，适当限制）
    approx_tokens = len(text) // 4
    if approx_tokens > 25000:
        print(f"警告: 第 {batch_num} 批文本过长（约 {approx_tokens} tokens），可能超出上下文限制。建议减小每批页数。")

    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": text}
                ],
                temperature=0.3,
                max_tokens=8192  # 足够长
            )
            translated = response.choices[0].message.content
            return translated
        except Exception as e:
            print(f"翻译第 {batch_num} 批时出错 (尝试 {attempt+1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # 指数退避
            else:
                raise

def save_batch_output(output_dir, batch_num, translated_text):
    """将翻译结果保存为 part_xxx.md"""
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = output_dir / f"part_{batch_num:03d}.md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"# 第 {batch_num} 批翻译\n\n")
        f.write(translated_text)
        f.write("\n\n---\n")
    return filename

def merge_all_parts(output_dir, final_md="full_translation.md"):
    """合并所有 part_xxx.md 为一个完整的 Markdown 文件"""
    parts = sorted(output_dir.glob("part_*.md"))
    if not parts:
        print("没有找到任何 part 文件，无法合并。")
        return None
    final_path = output_dir / final_md
    with open(final_path, "w", encoding="utf-8") as outfile:
        for part_file in parts:
            with open(part_file, "r", encoding="utf-8") as infile:
                # 跳过每个文件中的 "第 X 批翻译" 一级标题（可选），或者保留
                content = infile.read()
                outfile.write(content)
                outfile.write("\n\n")  # 增加分页符
    return final_path

# ================== 主函数 ==================
def main():
    parser = argparse.ArgumentParser(description="分页翻译 PDF/EPUB 文件")
    parser.add_argument("input_file", help="输入的 PDF 或 EPUB 文件路径")
    parser.add_argument("--pages", type=int, default=DEFAULT_PAGES_PER_BATCH,
                        help=f"每批处理的页数 (默认 {DEFAULT_PAGES_PER_BATCH})")
    parser.add_argument("--output", default=DEFAULT_OUTPUT_DIR,
                        help=f"输出目录 (默认 {DEFAULT_OUTPUT_DIR})")
    parser.add_argument("--merge-only", action="store_true",
                        help="仅合并已有的 part 文件，不再调用 API")
    args = parser.parse_args()

    input_path = Path(args.input_file)
    if not input_path.exists():
        print(f"错误: 文件 {input_path} 不存在")
        sys.exit(1)

    output_dir = Path(args.output)

    # 如果只是合并，跳过提取和翻译
    if args.merge_only:
        final = merge_all_parts(output_dir)
        if final:
            print(f"合并完成: {final}")
        return

    # 1. 提取文本
    suffix = input_path.suffix.lower()
    print(f"正在读取文件: {input_path}")
    if suffix == ".pdf":
        pages = extract_text_from_pdf(str(input_path))
    elif suffix == ".epub":
        pages = extract_text_from_epub(str(input_path))
    else:
        print("不支持的文件格式，请使用 .pdf 或 .epub")
        sys.exit(1)

    if not pages:
        print("未提取到任何文本内容")
        sys.exit(1)

    print(f"共提取 {len(pages)} 页，每批 {args.pages} 页，将分为 { (len(pages)+args.pages-1)//args.pages } 批")

    # 2. 初始化 API 客户端
    try:
        client = setup_api_client()
    except ValueError as e:
        print(e)
        sys.exit(1)

    # 3. 分批翻译
    batches = batch_pages(pages, args.pages)
    total_batches = len(batches)
    for idx, (batch_num, batch_text) in enumerate(batches, start=1):
        print(f"正在翻译第 {batch_num}/{total_batches} 批...")
        # 跳过空文本
        if not batch_text.strip():
            print(f"  第 {batch_num} 批为空，跳过")
            continue
        try:
            translated = translate_batch(client, batch_num, batch_text)
            save_batch_output(output_dir, batch_num, translated)
            print(f"  第 {batch_num} 批翻译完成并保存")
        except Exception as e:
            print(f"  第 {batch_num} 批翻译失败: {e}")
            # 继续处理下一批，不中断整体流程
        # 礼貌性延时，避免 API 频率限制
        time.sleep(1)

    # 4. 合并所有部分
    final_md = merge_all_parts(output_dir)
    if final_md:
        print(f"\n所有翻译任务完成！最终文件: {final_md}")
    else:
        print("\n翻译任务完成，但未生成任何有效批次，请检查错误。")

if __name__ == "__main__":
    main()
