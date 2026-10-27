-- AI 短剧知识库：查询视图
-- 日常查询都走视图，不用自己写 join。

-- 1. 文本块总视图：来源、可信度、标签都已经拼好（标签按权重从高到低排列）
CREATE VIEW v_chunks AS
SELECT
    c.chunk_id,
    s.path,
    s.title,
    s.author,
    s.kind,
    s.provenance,
    c.parent,
    c.heading,
    c.part,
    c.chars,
    coalesce(t.tags, []::VARCHAR[]) AS tags,
    replace(left(c.body, 120), chr(10), ' ') AS preview,
    c.body
FROM chunks c
JOIN sources s USING (source_id)
LEFT JOIN (
    SELECT chunk_id, list(tag ORDER BY weight DESC) AS tags
    FROM chunk_tags GROUP BY chunk_id
) t USING (chunk_id);

-- 2. 文本块 × 标签 展开表：按标签查最方便
CREATE VIEW v_chunk_tags AS
SELECT ct.tag, tg.facet, ct.weight, ct.method, v.*
FROM chunk_tags ct
JOIN tags tg USING (tag)
JOIN v_chunks v USING (chunk_id);

-- 3. 剧本视图
CREATE VIEW v_scripts AS
SELECT * FROM v_chunks WHERE kind = '剧本';

-- 4. 标签统计：每个标签命中多少块、多少个文件，用来检查词表打得准不准
CREATE VIEW v_tag_stats AS
SELECT
    tg.facet,
    tg.tag,
    count(ct.chunk_id)                         AS chunks,
    count(DISTINCT c.source_id)                AS sources,
    count(*) FILTER (WHERE ct.method = 'manual') AS manual,
    tg.description
FROM tags tg
LEFT JOIN chunk_tags ct USING (tag)
LEFT JOIN chunks c USING (chunk_id)
GROUP BY tg.facet, tg.tag, tg.description
ORDER BY tg.facet, chunks DESC;

-- 5. 资料总览：每个文件多少块、多少字，以及前 5 个标签
CREATE VIEW v_sources AS
SELECT
    s.source_id, s.path, s.title, s.author, s.kind, s.provenance,
    count(DISTINCT c.chunk_id) AS chunks,
    sum(c.chars)               AS chars,
    (SELECT list(tag ORDER BY n DESC)[1:5]
       FROM (SELECT ct.tag, count(*) AS n
               FROM chunk_tags ct JOIN chunks c2 USING (chunk_id)
              WHERE c2.source_id = s.source_id
              GROUP BY ct.tag)) AS top_tags
FROM sources s
LEFT JOIN chunks c USING (source_id)
GROUP BY ALL
ORDER BY s.kind, s.path;

-- 6. 套路 → 参考资料：块的标签和套路的标签重叠越多、权重越高，越靠前
CREATE VIEW v_trope_refs AS
SELECT
    tr.trope,
    v.chunk_id,
    v.path,
    v.provenance,
    v.heading,
    count(*)       AS overlap,
    sum(ct.weight) AS score,
    v.preview
FROM tropes tr
JOIN chunk_tags ct ON list_contains(tr.tags, ct.tag)
JOIN v_chunks v USING (chunk_id)
GROUP BY tr.trope, v.chunk_id, v.path, v.provenance, v.heading, v.preview
HAVING count(*) >= 2;

-- 7. 节拍模板展开
CREATE VIEW v_beats AS
SELECT
    b.template, bt.unit, b.seq,
    printf('%d-%d%s', b.start_at, b.end_at, bt.unit) AS span,
    b.name, b.goal, b.tags
FROM beats b
JOIN beat_templates bt USING (template)
ORDER BY b.template, b.seq;

-- 8. 提示词模板（按阶段排序）
CREATE VIEW v_prompts AS
SELECT stage, name, vars, body FROM prompts ORDER BY stage;

-- 9. 没打上任何标签的块：用来补词表或手工打标
CREATE VIEW v_untagged AS
SELECT chunk_id, path, provenance, heading, chars, preview
FROM v_chunks
WHERE len(tags) = 0;
