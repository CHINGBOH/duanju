# AI 短剧知识库（DuckDB）

影视资料放进 `data/kb.duckdb`，用 `python -m duanju kb` 或 `scripts/kb.py` 查询和导出。答伦城不在这个库里，查城用 `python -m duanju city`。
**库是生成出来的**：要改内容就改下面这些源文件，任何命令发现源文件比库新，都会先自动重建。

```
docs/*.md, books/*.md   资料正文 ─┐
kb/sources.yaml         资料登记 ─┤
kb/tags.yaml            标签词表 ─┤
kb/manual_tags.csv      手工补标 ─┼─> scripts/kb.py build ─> data/kb.duckdb ─> 视图 / find / pack
kb/tropes.yaml          套路库   ─┤
kb/beats.yaml           节拍模板 ─┤
kb/prompts.yaml         提示词   ─┘
kb/schema.sql, views.sql   表结构与视图
```

## 数据模型

| 表 | 内容 |
| --- | --- |
| `sources` | 每个文件一行：类型 `kind`（剧本/理论/技术/工作流），可信度 `provenance`（原文/摘要/AI编写） |
| `chunks` | 按标题切成小节，过长的再切成约 1500 字一块 |
| `tags` / `chunk_tags` | 受控词表，多对多关系；`weight` 是命中强度，`method` 区分 auto / manual |
| `tropes` | 套路：经典出处、机制、节拍、注意事项 |
| `beat_templates` / `beats` | 按秒或按集切分的节拍模板 |
| `prompts` | 按生产阶段排列的提示词模板 |

| 视图 | 用途 |
| --- | --- |
| `v_chunks` | 文本块 + 来源 + 可信度 + 标签列表（最常用） |
| `v_chunk_tags` | 每个（块, 标签）一行，按标签筛选最方便 |
| `v_scripts` | 只看剧本类 |
| `v_trope_refs` | 套路对应的参考资料（按共同标签的数量和权重排序） |
| `v_tag_stats` | 每个标签打中了多少块，用来调整词表 |
| `v_sources` | 资料总览 |
| `v_beats` / `v_prompts` | 节拍、提示词 |
| `v_untagged` | 还没打上标签的块 |

## 标签怎么打

要打标签，但不用一条条手工打：
1. 在 `kb/tags.yaml` 里定义标签和别名，build 时自动匹配（标题命中 1 次，或正文命中不少于 2 次）。
2. 打错了或漏了：`kb.py tag <编号> 标签` 补标，`--remove` 删标。手工标签记在 `manual_tags.csv` 里，重建也不会丢。
3. 定期看一眼 `kb.py tags`：命中特别多的标签，往往是别名太宽泛了。

## 常用命令

```powershell
$kb = ".\.venv\Scripts\python.exe -m duanju kb"
iex "$kb doctor"                             # 登记和磁盘是否一致，不重建
iex "$kb stats"                              # 概览
iex "$kb tags 结构"                           # 某个分面的标签
iex "$kb find 相认"                           # 全文搜索
iex "$kb find -t 反转 -t 信息差"               # 标签组合（同时满足）
iex "$kb find 蒙太奇 -p 原文"                  # 只看公版原文
iex "$kb show 269"                           # 看全文
iex "$kb tropes 设局反杀（戏中戏）"            # 套路 + 参考资料
iex "$kb beats 单集90秒"
iex "$kb prompts 单集剧本"
iex "$kb sql 'SELECT tag, path, heading FROM v_chunk_tags WHERE facet = ''喜剧'' LIMIT 20'"
```

## 生成短剧：导出参考资料包

把套路、节拍、相关片段和任务指令拼成一份 Markdown，整份发给大模型：

```powershell
.\.venv\Scripts\python.exe scripts\kb.py pack -r 身世错位相认 -b 单集90秒 -P 单集剧本 -o work/pack.md
```

参数：`-r` 套路、`-b` 节拍模板、`-t` 额外标签、`-q` 正文必须包含的词、`-p 原文` 只要某种可信度、`-P` 附上的提示词模板、`--max` 参考片段总字数上限。

## 关于来源可信度

- **原文**：古登堡公版全文（亚里士多德、柏格森、普多夫金、明斯特伯格等），可以直接引用。
- **全文**：用户放入的全书，包括版权期内的书和扫描 OCR。可以检索，引原句要回原书核对。OCR 件会有错字。
- **摘要**：巴赞、爱森斯坦、默奇、希区柯克/特吕弗等，是转述，不是原书。
- **AI编写**：`docs/` 下的指南，以及雷雨、茶馆、莎士比亚、卓别林四个文件。**其中的台词是改写，不是原剧本原文。**
  - 《雷雨》：曹禺作品仍在版权期内（至 2046 年），只能自己购买正版，放入时登记为“摘录”。
  - 《茶馆》：老舍作品在中国大陆已进入公版，可以补入原文。
  - 莎士比亚：英文原著是公版，可从古登堡获取。
  - 卓别林：没有出版过传统剧本，影片仍受版权保护。

新增资料：把 `.md` 放进 `docs/` 或 `books/`，在 `kb/sources.yaml` 里登记一条。电子书和扫描 PDF 用 `scripts/books_to_md.py` 转成 Markdown。整本书的领域标签写在登记项的 `tags` 里，重建时会打到每一块上。正文里的词仍按 `kb/tags.yaml` 自动打标。

查询时先看 `provenance`。`全文` 里的扫描件是 OCR，用来定位，不要当成可以逐字引用的原文。
