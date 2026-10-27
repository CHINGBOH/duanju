"""Download the two Xiyu Zhuan pages as plain Markdown for the local books corpus."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen


PAGES = (
    "https://www.quanxue.cn/ls_zhengshi/hanshu/hanshu111.html",
    "https://www.quanxue.cn/ls_zhengshi/hanshu/hanshu112.html",
)
OUTPUT = Path(__file__).resolve().parents[1] / "books" / "汉书_西域传.md"


class ChapterParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_body = False
        self.in_heading = False
        self.in_paragraph = False
        self.heading_parts: list[str] = []
        self.paragraph_parts: list[str] = []
        self.paragraphs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "div" and ("id", "page_global") in attrs:
            self.in_body = True
        if not self.in_body:
            return
        if tag == "h1":
            self.in_heading = True
        elif tag == "p":
            self.in_paragraph = True
            self.paragraph_parts = []

    def handle_endtag(self, tag: str) -> None:
        if not self.in_body:
            return
        if tag == "h1":
            self.in_heading = False
        elif tag == "p":
            paragraph = " ".join("".join(self.paragraph_parts).split())
            if paragraph:
                self.paragraphs.append(paragraph)
            self.in_paragraph = False
        elif tag == "div":
            self.in_body = False

    def handle_data(self, data: str) -> None:
        if self.in_heading:
            self.heading_parts.append(data)
        if self.in_paragraph:
            self.paragraph_parts.append(data)

    @property
    def heading(self) -> str:
        return " ".join("".join(self.heading_parts).split())


def fetch_chapter(url: str) -> ChapterParser:
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=30) as response:
        document = response.read().decode("utf-8-sig")
    parser = ChapterParser()
    parser.feed(document)
    if not parser.heading.startswith("《汉书》卷96") or len(parser.paragraphs) < 40:
        raise ValueError(f"Page structure changed or chapter incomplete: {url}")
    return parser


def main() -> None:
    chapters = [(url, fetch_chapter(url)) for url in PAGES]
    lines = [
        "# 《汉书·西域传》",
        "",
        "> 据全学网《汉书》卷96上、下网页转存原文，未作校勘；网页原有异体、标点及疑似讹字照录。",
        "> 来源：[卷96上](https://www.quanxue.cn/ls_zhengshi/hanshu/hanshu111.html)；[卷96下](https://www.quanxue.cn/ls_zhengshi/hanshu/hanshu112.html)。",
        "",
    ]
    for url, chapter in chapters:
        lines.extend([f"## {chapter.heading}", "", f"来源：{url}", ""])
        for paragraph in chapter.paragraphs:
            lines.extend([paragraph, ""])
    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved {OUTPUT}")
    for url, chapter in chapters:
        print(f"{chapter.heading}: {len(chapter.paragraphs)} paragraphs; {url}")


if __name__ == "__main__":
    main()
