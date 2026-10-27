# duanju

AI 短剧工程。仓库根目录就是入口。现在的本机副本在 `D:\Projects\duanju`。

写戏和做工具分开。现行方向是答伦这座开放绿洲城，不是漏刻。2026-10-28 起，「全城偷时」是历史方案。

## 架构

三条线分开，入口都在仓库根目录。

| 线 | 做什么 | 命令 | 不做什么 |
| --- | --- | --- | --- |
| 答伦城 | 读现行 Markdown，查席位、房间、年景和商队 | `python -m duanju city` | 不进 DuckDB，不补吞吐数字，不把漏刻当现行城 |
| 影视知识库 | 索引 `docs/` 和 `books/` | `python -m duanju kb` | 不收录答伦的城郭和房间 |
| 出片 | 镜头表编译成竖屏成片 | `python -m duanju render` | 不读城，也不读知识库 |

城的正文仍以 `duanju/答伦_城内结构_纪元1年.md` 为准。查一个词先看 `duanju/词典.yaml`，那里标着已定、提案、未定和废止。`city` 解析城内结构、岗位与责任、季节账与商队服务链，并用词典核对名字。`python -m duanju city dict 答伦` 查词，`city check` 核对名字和三份稿能不能对上。

## 给 agent：先看城

看布局和城内结构，只读 `duanju/答伦_城内结构_纪元1年.md`。每个席位有从外到里的房间 ID。城怎么走，以那份总表为准。

配合它使用的现行文件：

| 要看的 | 文件 | 状态 |
| --- | --- | --- |
| 房间和门开向哪 | `duanju/答伦_城内结构_纪元1年.md` | 结构提案。席位是已定落点，未画过的室内按六类院落补全 |
| 城郭平面 | `duanju/maps/答伦_城郭布局_纪元1年.svg` | 现行。G01–G20 |
| 城外河带和牧点 | `duanju/maps/答伦_绿洲聚落_纪元1年.svg` | 现行。圆点是聚落群，不是每一座村 |
| 已知世界 | `duanju/maps/答伦_已知世界_纪元1年.svg` | 现行。不是全星球测绘图 |
| 岗位权责 | `duanju/答伦_公共服务岗位与责任_纪元1年.md` | 现行创作模型，人选未定 |
| 街道宽度、器物、技术上限 | `duanju/答伦城_建筑街道室内器物与技术_纪元1年.md` | 类型样板 |
| 人口量级 | `duanju/maps/答伦城_人口与环境设计.md` | 城心约 1500，沿河约 8500，牧地约 4000 |
| 枯水时先停什么、商队八步 | `duanju/答伦_季节资源账与商队服务链_纪元1年.md` | 创作提案。吞吐数字未定 |
| 故事往哪写 | `duanju/答伦_跨代故事总纲_新方向.md` | 当前开发方向 |

不要读，也不要当成现行城：

- `duanju/maps/答伦_城郭布局_纪元1年_初稿.svg`：校时署、更鼓台、天约高台、具名角色都已撤下。
- 建筑示意图里的祭仪院、校时院：虚线，不占城郭席位。天庭未接入。
- `duanju/漏刻_故事主线_暂定版.md`、`漏刻_权力框架_使用说明.md`、`漏刻_权力框架.json`、`漏刻_EP01_五分钟逐镜制作契约.md`：历史方案。
- `work/漏刻/项目.md`：另一条竖屏卡（顾家丧礼抢名分），不是答伦戏核。`work/白骨墩/项目.md` 已停用。

答伦城用 `python -m duanju city` 查，不要用知识库。`scripts/kb.py` 和 `data/kb.duckdb` 只索引 `docs/`、`books/`。库里没有城郭和房间。全文检索是子串，查「达伦」会误中「抵达伦敦」。

房间补全之后，仍然未定的是运行数字和人选：一天能接多少人畜、仓能放多少、粮能撑几天、渠里有多少水、价格、税费、谁担任某个席位。不要从建筑数量把这些补成精确值。代价怎么分，仍看 `duanju/答伦_城市系统缺口审计.md`。

## 其他入口

| 要做的事 | 从这里进 |
| --- | --- |
| 查理论、套路、节拍 | `kb/README.md` |
| 把镜头表渲染成片 | 仓库根目录执行 `python -m duanju` |

## 命令

```powershell
.\.venv\Scripts\python.exe -m duanju --help
.\.venv\Scripts\python.exe -m duanju city
.\.venv\Scripts\python.exe -m duanju city show G08
.\.venv\Scripts\python.exe -m duanju city find 秤
.\.venv\Scripts\python.exe -m duanju city season 枯水
.\.venv\Scripts\python.exe -m duanju city caravan
.\.venv\Scripts\python.exe -m duanju city day
.\.venv\Scripts\python.exe -m duanju city dict 答伦
.\.venv\Scripts\python.exe -m duanju city check
.\.venv\Scripts\python.exe -m duanju check
.\.venv\Scripts\python.exe -m duanju analyze 片段.mp4 -o episode.json
.\.venv\Scripts\python.exe -m duanju render episode.json -o out.mp4
.\.venv\Scripts\python.exe -m duanju inspect 片段.mp4
.\.venv\Scripts\python.exe -m duanju kb doctor
.\.venv\Scripts\python.exe -m duanju kb stats
.\.venv\Scripts\python.exe -m duanju kb find 蒙太奇
```

`python -m duanju kb` 和 `scripts/kb.py` 是同一个入口。

`check` 只核对时间轴公式。`analyze` 看黑场和静帧，写出镜头表。`render` 按镜头表调用 ffmpeg 出竖屏成片，`--dry-run` 只写滤镜图。`demo` 用假素材跑通整条管线，输出在 `demo/`。`inspect` 检测切点、景别、对白和节奏，会自己改用 `.venv` 里的 Python。

ffmpeg 要在 `PATH` 里，或设置环境变量 `FFMPEG`、`FFPROBE`。本机若两者都没有，会再找 `D:\Tools\ffmpeg\bin`。

知识库的常用查询写在 `kb/README.md`。改 `kb/` 里的 YAML、CSV，以及 `docs/`、`books/` 里的 Markdown。不要手改 `data/kb.duckdb`。源文件比库新时，查询会先重建。

## 目录

| 目录 | 作用 | 进 Git |
| --- | --- | --- |
| `duanju/` | 出片、`city` 查询，以及答伦、漏刻设定稿和角色图 | 代码、设定、图进；电子书原件不进 |
| `docs/` | 视听理论指南 | 进 |
| `books/` | 原著 Markdown，供知识库切块 | Markdown 进；epub、pdf、azw3 不进 |
| `kb/` | 标签、套路、节拍、提示词、表结构 | 进 |
| `scripts/` | `kb.py` 建库查询，`books_to_md.py` 把书转成 Markdown | 进 |
| `work/` | 项目卡和导出的资料包 | 进 |
| `demo/` | 样例镜头表 | 镜头表进；成片和媒体不进 |
| `clips/` | 参考片 | 不进视频和抽帧 |
| `models/` | Whisper、YOLO 权重 | 不进 |
| `fonts/` | 微软雅黑，渲染字幕用 | 不进 |
| `data/` | 生成的 DuckDB | 不进 |
| `.venv/` | 本机 Python 环境 | 不进 |

## 环境

这台机器已经有 `.venv`，里面装着知识库、检片和转书需要的包。换一台机器时，在仓库根目录：

```powershell
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -e ".[sense,books]"
```

装包装 uv，不用 pip。`sense` 是检片（Whisper、YOLO）。`books` 是电子书和扫描 PDF 转 Markdown。只查知识库、只渲染镜头表时，核心依赖 `duckdb` 和 `PyYAML` 就够，再加本机的 ffmpeg。

检片用的权重放在 `models/`。YOLO 缺文件时会去下 `yolo11n.pt`。Whisper 使用 `models/whisper`。
