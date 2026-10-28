"""AI 短剧知识库：以 DuckDB 为核心的构建与查询工具。

源文件（改这些，不要直接改库）：
  docs/*.md, books/*.md     资料正文
  kb/sources.yaml           资料登记（类型、来源可信度）
  kb/tags.yaml              标签词表（自动打标规则）
  kb/manual_tags.csv        手工补标 / 删标
  kb/tropes.yaml            套路库
  kb/beats.yaml             节拍模板
  kb/prompts.yaml           提示词模板
  kb/schema.sql, views.sql  表结构与视图

生成物：data/kb.duckdb（源文件比库新时，任何命令都会先自动重建）

常用命令：
  python scripts/kb.py build                     强制重建
  python scripts/kb.py stats                     资料与标签概览
  python scripts/kb.py tags [分面]               标签词表及命中数
  python scripts/kb.py find 相认                  全文搜索
  python scripts/kb.py find -t 反转 -t 豪门身世    按标签组合查（同时满足）
  python scripts/kb.py find 蒙太奇 -p 原文         只看公版原文
  python scripts/kb.py show 123                  查看某块全文
  python scripts/kb.py tropes [套路名]            套路库及参考资料
  python scripts/kb.py beats [模板名]             节拍模板
  python scripts/kb.py prompts [模板名]           提示词模板
  python scripts/kb.py pack -r 身世错位相认 -b 单集90秒 -P 单集剧本 -o work/pack.md
                                                 导出喂给大模型的参考资料包
  python scripts/kb.py tag 123 潜台词             手工补标（加 --remove 删标）
  python scripts/kb.py sql "SELECT * FROM v_tag_stats"
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

import duckdb
import yaml

ROOT = Path(__file__).resolve().parents[1]
KB = ROOT / "kb"
DB = ROOT / "data" / "kb.duckdb"
SHELVES = ("docs", "books")
SKIP = {"README.md"}
MAX_CHUNK = 1500

HEADING = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
CHAPTER = re.compile(r"^(CHAPTER|Chapter|PART|Part)\b(.*)$")
ROMAN = re.compile(r"^[IVXLCDM]{1,8}\.?$")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ---------------------------------------------------------------- 切分

def split_sections(text: str) -> list[dict]:
    """按 Markdown 标题（以及古登堡书里的 CHAPTER / 罗马数字行）切成小节。"""
    out: list[dict] = []
    cur: dict | None = None
    parent = ""
    fence = False

    def close() -> None:
        if cur is not None:
            cur["body"] = "\n".join(cur["lines"]).strip()
            out.append(cur)

    for line in text.splitlines():
        s = line.strip()
        if s.startswith("```"):
            fence = not fence
        m = None if fence else HEADING.match(line)
        ch = None if fence else CHAPTER.match(s)
        rn = None if fence else ROMAN.match(s)
        if not (m or ch or rn):
            if cur is None:
                cur = {"level": 1, "heading": "（前言）", "parent": "", "lines": []}
            cur["lines"].append(line)
            continue
        close()
        if m:
            level, heading = len(m.group(1)), m.group(2).strip()
        elif ch:
            level, heading = 2, s
        else:
            level, heading = 3, s
        if level <= 2:
            parent = heading if level == 2 else ""
        cur = {"level": level, "heading": heading, "parent": parent if level == 3 else "", "lines": []}
    close()
    return out


def split_body(body: str) -> list[str]:
    """过长的小节按空行分段，再累积成不超过 MAX_CHUNK 字的块。"""
    if len(body) <= MAX_CHUNK:
        return [body] if body else []
    parts, buf = [], ""
    for para in re.split(r"\n\s*\n", body):
        while len(para) > MAX_CHUNK:  # 单段太长就硬切
            if buf:
                parts.append(buf)
                buf = ""
            parts.append(para[:MAX_CHUNK])
            para = para[MAX_CHUNK:]
        if buf and len(buf) + len(para) + 2 > MAX_CHUNK:
            parts.append(buf)
            buf = para
        else:
            buf = f"{buf}\n\n{para}" if buf else para
    if buf.strip():
        parts.append(buf)
    return parts


# ---------------------------------------------------------------- 打标

def load_tag_rules() -> list[dict]:
    raw = yaml.safe_load((KB / "tags.yaml").read_text(encoding="utf-8"))
    rules = []
    for facet, items in raw.items():
        for tag, spec in items.items():
            # YAML 会把 9:16 之类的值解析成数字，这里统一转成字符串
            zh = [str(w) for w in spec.get("zh", [])]
            en = [str(w) for w in spec.get("en", [])]
            pat = None
            if en:
                alt = "|".join(re.escape(w) for w in en)
                pat = re.compile(rf"(?<![A-Za-z])(?:{alt})(?![A-Za-z])", re.IGNORECASE)
            rules.append({"tag": tag, "facet": facet, "desc": spec.get("desc", ""),
                          "zh": zh, "en": en, "pat": pat})
    return rules


def hits(rule: dict, text: str) -> int:
    # 单字别名会打进几乎每一块，例如「秒」。中文至少两个字才计。
    n = sum(text.count(w) for w in rule["zh"] if len(w) >= 2)
    if rule["pat"] is not None:
        n += len(rule["pat"].findall(text))
    return n


def auto_tags(rules: list[dict], heading: str, body: str) -> list[tuple[str, int]]:
    out = []
    for r in rules:
        h, b = hits(r, heading), hits(r, body)
        if h >= 1 or b >= 2:
            out.append((r["tag"], h * 3 + b))
    return out


# ---------------------------------------------------------------- 构建

def source_files() -> list[Path]:
    files = []
    for shelf in SHELVES:
        files += [p for p in sorted((ROOT / shelf).glob("*.md")) if p.name not in SKIP]
    return files


def stale() -> bool:
    if not DB.exists():
        return True
    t = DB.stat().st_mtime
    inputs = source_files() + list(KB.glob("*.yaml")) + list(KB.glob("*.sql")) + list(KB.glob("*.csv"))
    inputs.append(Path(__file__))
    return any(p.stat().st_mtime > t for p in inputs)


def build(verbose: bool = True) -> None:
    DB.parent.mkdir(parents=True, exist_ok=True)
    tmp = DB.with_suffix(".building")
    if tmp.exists():
        tmp.unlink()
    con = duckdb.connect(str(tmp))
    con.execute((KB / "schema.sql").read_text(encoding="utf-8"))

    meta = {m["path"]: m for m in yaml.safe_load((KB / "sources.yaml").read_text(encoding="utf-8"))}
    rules = load_tag_rules()
    con.executemany(
        "INSERT INTO tags VALUES (?, ?, ?, ?, ?)",
        [(r["tag"], r["facet"], r["desc"], r["zh"], r["en"]) for r in rules],
    )

    src_rows, chunk_rows, tag_rows = [], [], []
    chunk_index: dict[tuple[str, str], list[int]] = {}
    warnings: list[str] = []
    for path, item in meta.items():
        if item.get("pending"):
            continue
        if not (ROOT / path).is_file():
            warnings.append(f"sources.yaml 登记了 {path}，磁盘上没有这份 Markdown")
    tagset = {r["tag"] for r in rules}
    cid = 0
    for sid, path in enumerate(source_files(), 1):
        rel = path.relative_to(ROOT).as_posix()
        m = meta.get(rel, {})
        text = path.read_text(encoding="utf-8")
        sections = split_sections(text)
        title = m.get("title") or next((s["heading"] for s in sections if s["level"] == 1), path.stem)
        src_rows.append((sid, rel, rel.split("/")[0], title, m.get("author"), m.get("year"),
                         m.get("kind", "未分类"), m.get("provenance", "未知"), m.get("note")))
        source_tags = [str(t) for t in (m.get("tags") or [])]
        for tag in source_tags:
            if tag not in tagset:
                warnings.append(f"{rel}：来源标签 {tag} 不在 tags.yaml 中，已跳过")
        source_tags = [t for t in source_tags if t in tagset]
        for so, sec in enumerate(sections):
            if re.sub(r"\s+", "", sec["heading"]) in ("目录", "Contents", "CONTENTS", "TableofContents"):
                continue  # 目录只是标题列表，会干扰检索
            label = f"{sec['parent']} {sec['heading']}"
            for part, body in enumerate(split_body(sec["body"])):
                cid += 1
                chunk_rows.append((cid, sid, so, part, sec["level"], sec["parent"], sec["heading"], body, len(body)))
                chunk_index.setdefault((rel, sec["heading"]), []).append(cid)
                chosen: dict[str, tuple[int, str]] = {}
                for tag, w in auto_tags(rules, label, body):
                    chosen[tag] = (w, "auto")
                for tag in source_tags:
                    if tag not in chosen:
                        chosen[tag] = (8, "source")
                for tag, (w, method) in chosen.items():
                    tag_rows.append((cid, tag, w, method))

    con.executemany("INSERT INTO sources VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", src_rows)
    con.executemany("INSERT INTO chunks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", chunk_rows)
    con.executemany("INSERT INTO chunk_tags VALUES (?, ?, ?, ?)", tag_rows)

    # 手工标签：按 文件 + 小节标题 定位，作用于该小节所有块；也可以直接写 chunk_id
    known = tagset
    manual = KB / "manual_tags.csv"
    if manual.exists():
        with manual.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                tag, action = row["tag"].strip(), (row.get("action") or "add").strip()
                if tag not in known:
                    warnings.append(f"manual_tags.csv：标签 {tag} 不在 tags.yaml 中，已跳过")
                    continue
                ids = chunk_index.get((row["path"].strip(), row["heading"].strip()), [])
                if not ids and row["heading"].strip().isdigit():
                    ids = [int(row["heading"])]
                if not ids:
                    warnings.append(f"manual_tags.csv：找不到 {row['path']} / {row['heading']}")
                    continue
                for i in ids:
                    con.execute("DELETE FROM chunk_tags WHERE chunk_id = ? AND tag = ?", [i, tag])
                    if action != "remove":
                        con.execute("INSERT INTO chunk_tags VALUES (?, ?, 10, 'manual')", [i, tag])

    for t in yaml.safe_load((KB / "tropes.yaml").read_text(encoding="utf-8")):
        bad = [x for x in t["tags"] if x not in known]
        if bad:
            warnings.append(f"tropes.yaml：{t['name']} 用了未定义的标签 {bad}")
        con.execute("INSERT INTO tropes VALUES (?, ?, ?, ?, ?, ?)",
                    [t["name"], t["tags"], t.get("origin"), t.get("mechanism"), t.get("beats", []), t.get("pitfall")])

    for tpl in yaml.safe_load((KB / "beats.yaml").read_text(encoding="utf-8")):
        con.execute("INSERT INTO beat_templates VALUES (?, ?, ?)", [tpl["template"], tpl["unit"], tpl.get("desc")])
        for i, b in enumerate(tpl["beats"], 1):
            con.execute("INSERT INTO beats VALUES (?, ?, ?, ?, ?, ?, ?)",
                        [tpl["template"], i, b["start"], b["end"], b["name"], b["goal"], b.get("tags", [])])

    for p in yaml.safe_load((KB / "prompts.yaml").read_text(encoding="utf-8")):
        con.execute("INSERT INTO prompts VALUES (?, ?, ?, ?)", [p["name"], p["stage"], p.get("vars", []), p["body"]])

    con.execute((KB / "views.sql").read_text(encoding="utf-8"))

    # 建立 BM25 全文倒排索引
    try:
        con.execute("LOAD fts;")
        con.execute("PRAGMA create_fts_index('chunks', 'chunk_id', 'heading', 'body', overwrite=1);")
        fts_ok = True
    except Exception as e:
        fts_ok = False
        warnings.append(f"FTS 索引创建异常: {e}")

    con.close()
    if DB.exists():
        DB.unlink()
    tmp.rename(DB)

    if verbose:
        print(f"已重建 {DB.relative_to(ROOT)}：{len(src_rows)} 个文件，{len(chunk_rows)} 个文本块，"
              f"{len(tag_rows)} 条自动标签" + ("（BM25全文倒排索引已就绪）" if fts_ok else ""))
        unregistered = [r[1] for r in src_rows if r[1] not in meta]
        if unregistered:
            print("  这些文件没在 kb/sources.yaml 登记：", ", ".join(unregistered))
        for w in warnings:
            print("  警告：", w)


def connect() -> duckdb.DuckDBPyConnection:
    if stale():
        build()
    con = duckdb.connect(str(DB), read_only=True)
    try:
        con.execute("LOAD fts;")
    except Exception:
        pass
    return con


# ---------------------------------------------------------------- 查询

def table(rows: list[tuple], headers: list[str]) -> None:
    def w(s: str) -> int:
        return sum(2 if ord(ch) > 0x2E80 else 1 for ch in s)

    cells = [[("" if v is None else ", ".join(v) if isinstance(v, list) else str(v)) for v in r] for r in rows]
    widths = [max([w(h)] + [w(r[i]) for r in cells]) for i, h in enumerate(headers)]
    widths = [min(x, 60) for x in widths]

    def fmt(r: list[str]) -> str:
        out = []
        for s, n in zip(r, widths):
            while w(s) > n:
                s = s[:-1]
            out.append(s + " " * (n - w(s)))
        return "  ".join(out).rstrip()

    print(fmt(headers))
    print("  ".join("-" * n for n in widths))
    for r in cells:
        print(fmt(r))


def cmd_stats(con, a) -> None:
    print("资料：")
    table(con.execute("SELECT kind, provenance, count(*), sum(chunks), sum(chars) FROM v_sources "
                      "GROUP BY ALL ORDER BY kind, provenance").fetchall(),
          ["类型", "可信度", "文件", "块", "字数"])
    print()
    table(con.execute("SELECT path, provenance, chunks, top_tags FROM v_sources").fetchall(),
          ["文件", "可信度", "块", "主要标签"])
    n = con.execute("SELECT count(*), (SELECT count(*) FROM v_untagged) FROM chunks").fetchone()
    print(f"\n文本块 {n[0]}，其中未打标 {n[1]}")
    print("套路 {} 个，节拍模板 {} 个，提示词 {} 个".format(
        *con.execute("SELECT (SELECT count(*) FROM tropes), (SELECT count(*) FROM beat_templates), "
                     "(SELECT count(*) FROM prompts)").fetchone()))


def cmd_tags(con, a) -> None:
    sql = "SELECT facet, tag, chunks, sources, manual, description FROM v_tag_stats"
    params = []
    if a.facet:
        sql += " WHERE facet = ?"
        params.append(a.facet)
    table(con.execute(sql, params).fetchall(), ["分面", "标签", "块", "文件", "手工", "说明"])


def cmd_doctor(_con, _a) -> None:
    """登记和磁盘是否一致。待转写的扫描件不算失败。"""
    meta = yaml.safe_load((KB / "sources.yaml").read_text(encoding="utf-8"))
    registered = {m["path"]: m for m in meta}
    on_disk = []
    for shelf in SHELVES:
        for path in sorted((ROOT / shelf).glob("*.md")):
            if path.name not in SKIP:
                on_disk.append(path.relative_to(ROOT).as_posix())
    missing = [path for path, item in registered.items() if not (ROOT / path).is_file() and not item.get("pending")]
    pending = [path for path, item in registered.items() if item.get("pending") and not (ROOT / path).is_file()]
    ready = [path for path, item in registered.items() if item.get("pending") and (ROOT / path).is_file()]
    extra = [path for path in on_disk if path not in registered]
    print(f"已登记 {len(registered)}，磁盘上 {len(on_disk)}，未登记 {len(extra)}，缺正文 {len(missing)}，待转写 {len(pending)}")
    for path in extra:
        print(f"  未登记  {path}")
    for path in missing:
        print(f"  缺正文  {path}")
    for path in pending:
        print(f"  待转写  {path}")
    for path in ready:
        print(f"  已有正文，去掉 pending：{path}")
    if extra or missing:
        raise SystemExit(1)


def cmd_find(con, a) -> None:
    if any(q in {"达伦", "答伦", "答伦城", "塔伦"} for q in a.query):
        print("城叫楼兰，不在这个库里。答伦、达伦、塔伦是旧称或误写。查城用：python -m duanju city dict 楼兰")
    where, params, score = ["1=1"], [], ["0"]
    for q in a.query:
        where.append("(contains(heading, ?) OR contains(body, ?) OR body ILIKE ?)")
        params += [q, q, f"%{q}%"]
    for t in a.tag:
        where.append("list_contains(tags, ?)")
        params.append(t)
    if a.kind:
        where.append("kind = ?")
        params.append(a.kind)
    if a.prov:
        where.append("provenance = ?")
        params.append(a.prov)
    sparams = []
    for q in a.query:
        score.append("(CASE WHEN contains(heading, ?) THEN 20 ELSE 0 END)"
                     " + (length(body) - length(replace(lower(body), lower(?), ''))) / greatest(length(?), 1)")
        sparams += [q, q, q]
    for t in a.tag:
        score.append("coalesce((SELECT weight FROM chunk_tags ct WHERE ct.chunk_id = v.chunk_id AND ct.tag = ?), 0)")
        sparams.append(t)
    sql = (f"SELECT chunk_id, provenance, path, heading, tags, preview, ({' + '.join(score)}) AS score "
           f"FROM v_chunks v WHERE {' AND '.join(where)} ORDER BY score DESC, chars DESC LIMIT ?")
    rows = con.execute(sql, sparams + params + [a.limit]).fetchall()
    if not rows:
        print("没有命中。")
        return
    for cid, prov, path, heading, tags, preview, score in rows:
        print(f"[{cid}] {path}  {heading}  （{prov}，得分 {score}）")
        print(f"     标签：{', '.join(tags[:6]) or '—'}")
        print(f"     {preview}")
    print(f"\n用 `kb.py show <编号>` 看全文。")


def cmd_show(con, a) -> None:
    for cid in a.ids:
        r = con.execute("SELECT path, title, provenance, parent, heading, tags, body FROM v_chunks "
                        "WHERE chunk_id = ?", [cid]).fetchone()
        if not r:
            print(f"没有编号为 {cid} 的块")
            continue
        path, title, prov, parent, heading, tags, body = r
        print(f"# [{cid}] {title} / {parent + ' / ' if parent else ''}{heading}")
        print(f"来源：{path}（{prov}）  标签：{', '.join(tags) or '—'}\n")
        print(body)
        print()


def cmd_tropes(con, a) -> None:
    if not a.name:
        table(con.execute("SELECT trope, tags, origin FROM tropes ORDER BY trope").fetchall(),
              ["套路", "标签", "经典出处"])
        return
    r = con.execute("SELECT trope, tags, origin, mechanism, beats, pitfall FROM tropes WHERE trope = ?",
                    [a.name]).fetchone()
    if not r:
        print("没有这个套路。可选：", ", ".join(x[0] for x in con.execute("SELECT trope FROM tropes").fetchall()))
        return
    print(f"# {r[0]}\n标签：{', '.join(r[1])}\n出处：{r[2]}\n机制：{r[3]}\n节拍：{' → '.join(r[4])}\n注意：{r[5]}\n")
    print("参考资料：")
    table(con.execute("SELECT chunk_id, provenance, path, heading, overlap, score FROM v_trope_refs "
                      "WHERE trope = ? ORDER BY overlap DESC, score DESC LIMIT ?", [a.name, a.limit]).fetchall(),
          ["编号", "可信度", "文件", "小节", "重叠标签", "得分"])


def cmd_beats(con, a) -> None:
    if not a.name:
        table(con.execute("SELECT template, unit, description FROM beat_templates").fetchall(),
              ["模板", "单位", "说明"])
        return
    table(con.execute("SELECT seq, span, name, goal, tags FROM v_beats WHERE template = ?", [a.name]).fetchall(),
          ["#", "时段", "节拍", "要做什么", "标签"])


def cmd_prompts(con, a) -> None:
    if not a.name:
        table(con.execute("SELECT stage, name, vars FROM v_prompts").fetchall(), ["阶段", "模板", "变量"])
        return
    r = con.execute("SELECT stage, vars, body FROM prompts WHERE name = ?", [a.name]).fetchone()
    print(f"# {a.name}（{r[0]}）变量：{', '.join(r[1])}\n\n{r[2]}" if r else "没有这个模板。")


def cmd_pack(con, a) -> None:
    """把套路、节拍、相关片段、提示词拼成一份 Markdown，直接发给大模型做参考框架。"""
    out = ["# 短剧创作参考资料包", ""]
    tags = list(a.tag)
    for name in a.trope:
        r = con.execute("SELECT trope, tags, origin, mechanism, beats, pitfall FROM tropes WHERE trope = ?",
                        [name]).fetchone()
        if not r:
            sys.exit(f"没有套路：{name}")
        tags += [t for t in r[1] if t not in tags]
        out += [f"## 套路：{r[0]}", f"- 经典出处：{r[2]}", f"- 机制：{r[3]}",
                f"- 节拍：{' → '.join(r[4])}", f"- 注意：{r[5]}", ""]
    for name in a.beats:
        rows = con.execute("SELECT span, name, goal FROM v_beats WHERE template = ?", [name]).fetchall()
        if not rows:
            sys.exit(f"没有节拍模板：{name}")
        out += [f"## 节拍模板：{name}", "| 时段 | 节拍 | 要做什么 |", "| --- | --- | --- |"]
        out += [f"| {s} | {n} | {g} |" for s, n, g in rows]
        out.append("")

    if tags or a.query:
        where, params, score, sparams = ["1=1"], [], ["chars"], []
        if tags:
            where.append("list_has_any(tags, ?)")
            params.append(tags)
            score.append("(SELECT coalesce(sum(weight), 0) * count(*) FROM chunk_tags ct "
                         "WHERE ct.chunk_id = v.chunk_id AND list_contains(?, ct.tag))")
            sparams.append(tags)
        for q in a.query:
            where.append("(contains(heading, ?) OR contains(body, ?))")
            params += [q, q]
            score.append("(CASE WHEN contains(heading, ?) THEN 20 ELSE 0 END)")
            sparams.append(q)
        if a.prov:
            where.append("list_contains(?, provenance)")
            params.append(a.prov)
        rows = con.execute(
            f"SELECT chunk_id, title, provenance, heading, body FROM v_chunks v WHERE {' AND '.join(where)} "
            f"AND chars > 80 ORDER BY ({' + '.join(score)}) DESC LIMIT 50", params + sparams).fetchall()
        out += ["## 参考片段", f"（按标签 {', '.join(tags) or '—'} 检索；“AI编写”的片段是改写或解读，不是原著原文）", ""]
        budget = a.max
        for cid, title, prov, heading, body in rows:
            if budget <= 200:
                break
            text = body[: min(len(body), budget, a.each)]
            budget -= len(text)
            out += [f"### [{cid}] {title} · {heading}（{prov}）", "", text, ""]

    for name in a.prompt:
        r = con.execute("SELECT body FROM prompts WHERE name = ?", [name]).fetchone()
        if not r:
            sys.exit(f"没有提示词模板：{name}")
        out += [f"## 任务指令：{name}", "", r[0]]

    md = "\n".join(out)
    if a.out:
        p = Path(a.out)
        if not p.is_absolute():
            p = ROOT / p
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(md, encoding="utf-8")
        print(f"已写出 {p}（{len(md)} 字）")
    else:
        print(md)


def cmd_tag(con, a) -> None:
    con.close()
    c = duckdb.connect(str(DB), read_only=True)
    r = c.execute("SELECT path, heading FROM v_chunks WHERE chunk_id = ?", [a.id]).fetchone()
    known = {x[0] for x in c.execute("SELECT tag FROM tags").fetchall()}
    c.close()
    if not r:
        sys.exit(f"没有编号为 {a.id} 的块")
    bad = [t for t in a.tags if t not in known]
    if bad:
        sys.exit(f"标签不在词表中：{bad}（先加到 kb/tags.yaml）")
    f = KB / "manual_tags.csv"
    new = not f.exists()
    with f.open("a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["path", "heading", "tag", "action"])
        for t in a.tags:
            w.writerow([r[0], r[1], t, "remove" if a.remove else "add"])
    print(f"已记入 kb/manual_tags.csv：{r[0]} / {r[1]} {'−' if a.remove else '+'} {', '.join(a.tags)}")
    build(verbose=False)


def cmd_sql(con, a) -> None:
    cur = con.execute(a.query)
    table(cur.fetchmany(a.limit), [d[0] for d in cur.description])


def main() -> None:
    ap = argparse.ArgumentParser(description="AI 短剧知识库（DuckDB）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("build", help="强制重建")
    sub.add_parser("doctor", help="核对登记和磁盘，不重建库")
    sub.add_parser("stats", help="概览")
    p = sub.add_parser("tags", help="标签词表")
    p.add_argument("facet", nargs="?")

    p = sub.add_parser("find", help="搜索")
    p.add_argument("query", nargs="*")
    p.add_argument("-t", "--tag", action="append", default=[], help="标签，可重复，需同时满足")
    p.add_argument("-k", "--kind", help="剧本 / 理论 / 技术 / 史料 / 文学 / 工作流")
    p.add_argument("-p", "--prov", help="原文 / 全文 / 摘要 / AI编写")
    p.add_argument("-n", "--limit", type=int, default=10)

    p = sub.add_parser("show", help="查看块全文")
    p.add_argument("ids", nargs="+", type=int)

    for name in ("tropes", "beats", "prompts"):
        p = sub.add_parser(name)
        p.add_argument("name", nargs="?")
        p.add_argument("-n", "--limit", type=int, default=10)

    p = sub.add_parser("pack", help="导出参考资料包")
    p.add_argument("-r", "--trope", action="append", default=[], help="套路名，可重复")
    p.add_argument("-b", "--beats", action="append", default=[], help="节拍模板名")
    p.add_argument("-t", "--tag", action="append", default=[], help="额外标签")
    p.add_argument("-q", "--query", action="append", default=[], help="正文必须包含的词")
    p.add_argument("-p", "--prov", action="append", default=[], help="只要某些可信度，可重复")
    p.add_argument("-P", "--prompt", action="append", default=[], help="附上的提示词模板")
    p.add_argument("--max", type=int, default=8000, help="参考片段总字数上限")
    p.add_argument("--each", type=int, default=1500, help="单个片段字数上限")
    p.add_argument("-o", "--out")

    p = sub.add_parser("tag", help="手工补标")
    p.add_argument("id", type=int)
    p.add_argument("tags", nargs="+")
    p.add_argument("--remove", action="store_true")

    p = sub.add_parser("sql", help="直接执行 SQL")
    p.add_argument("query")
    p.add_argument("-n", "--limit", type=int, default=50)

    a = ap.parse_args()
    if a.cmd == "build":
        build()
        return
    if a.cmd == "doctor":
        cmd_doctor(None, a)
        return
    con = connect()
    try:
        globals()[f"cmd_{a.cmd}"](con, a)
    finally:
        try:
            con.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
