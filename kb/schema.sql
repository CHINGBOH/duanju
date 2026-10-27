-- AI 短剧知识库：表结构
-- 每次 build 都会根据 kb/*.yaml 和 docs/、books/ 下的 Markdown 重新生成整个库。
-- 要改内容就改源文件，不要直接改库里的数据。

CREATE TABLE sources (
    source_id   INTEGER PRIMARY KEY,
    path        VARCHAR UNIQUE,      -- 相对路径，如 books/Aristotle_Poetics.md
    shelf       VARCHAR,             -- docs / books
    title       VARCHAR,
    author      VARCHAR,
    year        INTEGER,
    kind        VARCHAR,             -- 剧本 / 理论 / 技术 / 史料 / 文学 / 工作流 / 未分类
    provenance  VARCHAR,             -- 原文 / 全文 / 摘要 / AI编写 / 未知
    note        VARCHAR
);

-- 文本块：先按 Markdown 标题切成小节，过长的小节再按段落切成不超过约 1500 字的块
CREATE TABLE chunks (
    chunk_id    INTEGER PRIMARY KEY,
    source_id   INTEGER REFERENCES sources(source_id),
    section_ord INTEGER,             -- 小节在文件中的序号
    part        INTEGER,             -- 同一小节切出的第几块（从 0 开始）
    level       INTEGER,             -- 标题级别 1-3
    parent      VARCHAR,             -- 所属二级标题
    heading     VARCHAR,
    body        VARCHAR,
    chars       INTEGER
);

-- 受控标签词表（来自 kb/tags.yaml）
CREATE TABLE tags (
    tag         VARCHAR PRIMARY KEY,
    facet       VARCHAR,             -- 题材 / 结构 / 人物 / 视听 / 喜剧 / 生产
    description VARCHAR,
    aliases_zh  VARCHAR[],
    aliases_en  VARCHAR[]
);

-- 文本块与标签的多对多关系
CREATE TABLE chunk_tags (
    chunk_id    INTEGER REFERENCES chunks(chunk_id),
    tag         VARCHAR REFERENCES tags(tag),
    weight      INTEGER,             -- 标题命中 ×3 + 正文命中次数；手工标签记 10
    method      VARCHAR,             -- auto / manual
    PRIMARY KEY (chunk_id, tag)
);

-- 套路库（kb/tropes.yaml）
CREATE TABLE tropes (
    trope       VARCHAR PRIMARY KEY,
    tags        VARCHAR[],
    origin      VARCHAR,
    mechanism   VARCHAR,
    beats       VARCHAR[],
    pitfall     VARCHAR
);

-- 节拍模板（kb/beats.yaml）
CREATE TABLE beat_templates (
    template    VARCHAR PRIMARY KEY,
    unit        VARCHAR,             -- 秒 / 集
    description VARCHAR
);

CREATE TABLE beats (
    template    VARCHAR REFERENCES beat_templates(template),
    seq         INTEGER,
    start_at    INTEGER,
    end_at      INTEGER,
    name        VARCHAR,
    goal        VARCHAR,
    tags        VARCHAR[],
    PRIMARY KEY (template, seq)
);

-- 提示词模板（kb/prompts.yaml）
CREATE TABLE prompts (
    name        VARCHAR PRIMARY KEY,
    stage       VARCHAR,
    vars        VARCHAR[],
    body        VARCHAR
);

-- 物理索引：加速连接、外键引用与高频字段过滤
CREATE INDEX IF NOT EXISTS idx_chunks_source ON chunks(source_id);
CREATE INDEX IF NOT EXISTS idx_chunk_tags_tag ON chunk_tags(tag);
CREATE INDEX IF NOT EXISTS idx_sources_kind ON sources(kind);
CREATE INDEX IF NOT EXISTS idx_sources_prov ON sources(provenance);

