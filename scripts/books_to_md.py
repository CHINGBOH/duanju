"""把 books/ 里的电子书和扫描 PDF 转成 Markdown，供 kb.py 入库。

电子书（epub、azw3）抽正文。扫描 PDF 用 RapidOCR 识别，页码写成二级标题。
已有同名 Markdown 且非空时跳过。加 --force 才覆盖。

普多夫金的 PDF 是扫描件，同名全书已有文本版，不在这里重做。
"""

from __future__ import annotations

import argparse
import io
import os
import re
import shutil
import sys
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
BOOKS = ROOT / "books"
DUANJU = ROOT / "duanju"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# (格式, 从哪本里找, 输出文件名, 书名)
# 格式 epub / azw3 / pdf。glob 相对 books/，以 duanju: 开头的相对 duanju/。
JOBS = [
    ("epub", "楼兰 (井上靖*", "Inoue_Yasushi_楼兰.md", "楼兰"),
    ("epub", "楼兰六百年*", "楼兰六百年.md", "楼兰六百年"),
    ("epub", "丝绸之路：一部全新的世界史*", "Frankopan_丝绸之路.md", "丝绸之路"),
    ("epub", "自由的声音*", "Winock_自由的声音.md", "自由的声音"),
    ("epub", "编剧的艺术*", "Egri_编剧的艺术.md", "编剧的艺术"),
    ("epub", "肖申克的救赎*", "King_肖申克的救赎.md", "肖申克的救赎"),
    ("epub", "设计心理学*", "Norman_设计心理学.md", "设计心理学"),
    ("azw3", "故事：材质*", "McKee_故事.md", "故事"),
    ("epub", "duanju:毛泽东选集*", "Mao_毛泽东选集.md", "毛泽东选集"),
    ("pdf", "以眼说话*", "Block_以眼说话.md", "以眼说话"),
    ("pdf", "分镜头脚本设计教程*", "Cristiano_分镜头脚本设计.md", "分镜头脚本设计教程"),
    ("pdf", "原动画基础教程*", "Williams_原动画基础教程.md", "原动画基础教程"),
    ("pdf", "新疆出土佉卢*", "Burrow_佉卢文书译文集.md", "新疆出土佉卢文书译文集"),
    ("pdf", "理解人体形态*", "Lauricella_理解人体形态.md", "理解人体形态"),
    ("pdf", "电影语言的语法*", "Arijon_电影语言的语法.md", "电影语言的语法"),
    ("pdf", "电影镜头设计*", "Katz_电影镜头设计.md", "电影镜头设计"),
    ("pdf", "眨眼之间*", "Murch_眨眼之间_全文.md", "眨眼之间"),
]


def pick(pattern: str) -> Path:
    if pattern.startswith("duanju:"):
        folder, pattern = DUANJU, pattern.split(":", 1)[1]
    else:
        folder = BOOKS
    cands = sorted(folder.glob(pattern), key=lambda p: ("(1)" in p.name, len(p.name), p.name))
    if not cands:
        raise FileNotFoundError(pattern)
    return cands[0]


def clean(text: str) -> str:
    text = text.replace("\u00a0", " ").replace("\u200b", "")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


class ToMd(HTMLParser):
    SKIP = {"script", "style", "head", "nav"}
    BLOCK = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "div", "li", "tr", "blockquote"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.buf: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in self.SKIP:
            self.skip += 1
        if self.skip:
            return
        if tag in self.BLOCK or tag == "br":
            self.flush(tag if tag in self.BLOCK else None)
        if tag == "li":
            self.buf.append("- ")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self.SKIP and self.skip:
            self.skip -= 1
            return
        if self.skip:
            return
        if tag in self.BLOCK:
            self.flush(tag)

    def handle_data(self, data: str) -> None:
        if not self.skip and data:
            self.buf.append(data)

    def flush(self, tag: str | None) -> None:
        text = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        self.buf = []
        if not text or not tag:
            return
        if tag.startswith("h"):
            level = min(int(tag[1]), 3)
            self.out.append(f"{'#' * level} {text}")
        else:
            self.out.append(text)

    def markdown(self) -> str:
        self.flush("p")
        return clean("\n\n".join(self.out))


def html_to_md(raw: str) -> str:
    parser = ToMd()
    parser.feed(raw)
    parser.close()
    return parser.markdown()


def epub_text(path: Path) -> str:
    parts: list[str] = []
    with zipfile.ZipFile(path) as z:
        container = z.read("META-INF/container.xml").decode("utf-8", "replace")
        opf_rel = re.search(r'full-path="([^"]+)"', container).group(1)
        opf = z.read(opf_rel).decode("utf-8", "replace")
        base = Path(opf_rel).parent.as_posix()
        manifest: dict[str, str] = {}
        for item in re.findall(r"<item\b([^>]*?)/?>", opf, flags=re.I):
            iid = re.search(r'\bid="([^"]+)"', item)
            href = re.search(r'\bhref="([^"]+)"', item)
            media = re.search(r'\bmedia-type="([^"]+)"', item)
            if not (iid and href):
                continue
            if media and "html" not in media.group(1):
                continue
            manifest[iid.group(1)] = unquote(href.group(1))
        spine = re.findall(r'<itemref\b[^>]*\bidref="([^"]+)"', opf)
        names = z.namelist()
        for iid in spine:
            href = manifest.get(iid)
            if not href:
                continue
            rel = f"{base}/{href}" if base not in ("", ".") else href
            rel = str(Path(rel).as_posix())
            if rel not in names:
                alt = next((n for n in names if n.endswith(Path(href).name)), None)
                if alt is None:
                    continue
                rel = alt
            raw = z.read(rel).decode("utf-8", "replace")
            text = html_to_md(raw)
            if text:
                parts.append(text)
    return clean("\n\n".join(parts))


def azw3_text(path: Path) -> str:
    import mobi

    tempdir, extracted = mobi.extract(str(path))
    try:
        extracted = Path(extracted)
        if extracted.suffix.lower() == ".epub":
            return epub_text(extracted)
        raw = extracted.read_text(encoding="utf-8", errors="replace")
        return html_to_md(raw) if "<" in raw[:2000] else clean(raw)
    finally:
        shutil.rmtree(tempdir, ignore_errors=True)


def write_md(dest: Path, title: str, body: str, banner: str) -> None:
    text = clean(f"# {title}\n\n> {banner}\n\n{body}")
    dest.write_text(text + "\n", encoding="utf-8")
    print(f"写出 {dest.name}  {len(text)} 字", flush=True)


_ENG = None


def _make_engine():
    """单进程占用显卡。1050 Ti 只有 4GB，不要再开多个识别进程。

    onnxruntime-gpu 1.31 需要 CUDA 13 的 cublasLt64_13.dll，这台机器的 torch 是 CUDA 12，
    而且 Pascal 显卡跑不了那套库。DirectML 走同一块显卡。
    """
    torch_lib = ROOT / ".venv" / "Lib" / "site-packages" / "torch" / "lib"
    os.environ["PATH"] = str(torch_lib) + os.pathsep + os.environ.get("PATH", "")
    os.environ["OMP_NUM_THREADS"] = "1"
    import cv2
    from rapidocr_onnxruntime import RapidOCR

    cv2.setNumThreads(1)
    return RapidOCR(use_cls=False, det_use_dml=True, rec_use_dml=True, rec_batch_num=16)


def _init_worker() -> None:
    global _ENG
    _ENG = _make_engine()


def _ocr_page(blobs: list[bytes]) -> str:
    parts = [_ocr_jpeg(blob) for blob in blobs]
    return "\n\n".join(part for part in parts if part)


def _ocr_jpeg(blob: bytes) -> str:
    import numpy as np
    from PIL import Image

    im = Image.open(io.BytesIO(blob)).convert("RGB")
    im.thumbnail((1600, 2200))
    result, _ = _ENG(np.array(im))
    if not result:
        return ""
    lines = []
    for _box, text, score in result:
        if score < 0.5:
            continue
        line = re.sub(r"\s+", " ", str(text)).strip()
        if not line or re.fullmatch(r"\d{1,4}", line):
            continue
        if re.search(r"[\u4e00-\u9fff]", line):
            line = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", line)
        lines.append(line)
    paras: list[str] = []
    buf = ""
    for line in lines:
        if not buf:
            buf = line
            continue
        if buf[-1] in "。！？；":
            paras.append(buf)
            buf = line
        else:
            buf += line
    if buf:
        paras.append(buf)
    return "\n\n".join(paras)


def pdf_pages(path: Path) -> list[tuple[int, list[bytes]]]:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = []
    for i, page in enumerate(reader.pages, 1):
        blobs = [img.data for img in page.images if img.data]
        if blobs:
            pages.append((i, blobs))
    return pages


def ocr_pdf(path: Path, dest: Path, title: str, workers: int) -> None:
    pages = pdf_pages(path)
    print(f"OCR {title}  {len(pages)} 页  DirectML", flush=True)
    texts: dict[int, str] = {}
    if workers <= 1:
        global _ENG
        _ENG = _make_engine()
        for done, (n, blobs) in enumerate(pages, 1):
            texts[n] = _ocr_page(blobs)
            if done % 20 == 0 or done == len(pages):
                print(f"  {title} {done}/{len(pages)}", flush=True)
    else:
        from concurrent.futures import ProcessPoolExecutor, as_completed

        with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as pool:
            futs = {pool.submit(_ocr_page, blobs): n for n, blobs in pages}
            done = 0
            for fut in as_completed(futs):
                texts[futs[fut]] = fut.result()
                done += 1
                if done % 20 == 0 or done == len(pages):
                    print(f"  {title} {done}/{len(pages)}", flush=True)
    parts = [f"## 第{n}页\n\n{texts[n]}" for n, _ in pages if len(texts.get(n, "")) >= 12]
    banner = f"由扫描件 OCR 生成，供检索。错字要回原 PDF 核对。原文件：{path.name}"
    write_md(dest, title, "\n\n".join(parts), banner)


def main() -> None:
    ap = argparse.ArgumentParser(description="电子书和扫描 PDF 转 Markdown")
    ap.add_argument("--only", choices=["text", "pdf", "all"], default="all")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--workers", type=int, default=1, help="扫描件识别进程数。这块显卡用 1")
    ap.add_argument("--book", action="append", default=[], help="只转这些输出文件名")
    a = ap.parse_args()
    for kind, pattern, name, title in JOBS:
        if a.book and name not in a.book:
            continue
        if a.only == "text" and kind == "pdf":
            continue
        if a.only == "pdf" and kind != "pdf":
            continue
        dest = BOOKS / name
        if dest.exists() and dest.stat().st_size > 500 and not a.force:
            print(f"已有 {name}，跳过", flush=True)
            continue
        src = pick(pattern)
        print(f"读取 {src.name[:60]}", flush=True)
        if kind == "epub":
            write_md(dest, title, epub_text(src), f"由电子书抽出的正文。原文件：{src.name}")
        elif kind == "azw3":
            write_md(dest, title, azw3_text(src), f"由电子书抽出的正文。原文件：{src.name}")
        else:
            ocr_pdf(src, dest, title, a.workers)


if __name__ == "__main__":
    main()
