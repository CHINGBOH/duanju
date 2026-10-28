"""答伦纪元 1 年的查询。

正文仍是这三份 Markdown，这里不另存一套城：

- 答伦_城内结构_纪元1年.md：席位、门、房间
- 答伦_公共服务岗位与责任_纪元1年.md：权责和交接
- 答伦_季节资源账与商队服务链_纪元1年.md：年景、商队、一天

漏刻、校时署和天庭不在现行席位里。吞吐数字稿子里没写的，这里也不补。
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
STRUCTURE = HERE / "答伦_城内结构_纪元1年.md"
OFFICES = HERE / "答伦_公共服务岗位与责任_纪元1年.md"
SEASON = HERE / "答伦_季节资源账与商队服务链_纪元1年.md"
LEXICON = HERE / "词典.yaml"

SEAT = re.compile(r"G\d{2}")
PLACE_ID = re.compile(r"^(?:G\d{2}|X\d{2}|H)$")
ROOM_CODE = re.compile(r"^(R\d+|不设)$")
RETIRED_NAMES = ("校时署", "更鼓台", "天约高台", "校时院", "祭仪院", "天庭")

# 商队八步里的用语对齐到现行席位。只认环节原文里出现的词，不另写一套路线。
STEP_WORDS = (
    ("路标", ("G10",)),
    ("问路", ("G10",)),
    ("卸驮", ("X01", "X02")),
    ("门房", ("G18",)),
    ("驮站", ("G09",)),
    ("饮畜", ("X01",)),
    ("分水", ("G08", "X05")),
    ("渠工", ("G08",)),
    ("寄存", ("G11",)),
    ("仓", ("G11",)),
    ("修车", ("G16",)),
    ("补具", ("G16",)),
    ("工匠", ("G16",)),
    ("换驮", ("G09", "G05")),
    ("牧户", ("G05",)),
    ("译述", ("G13",)),
    ("译者", ("G13",)),
    ("称量", ("G12",)),
    ("交易", ("G12", "G13")),
    ("住宿", ("G19",)),
    ("客馆", ("G19",)),
    ("院主", ("G07",)),
    ("离城", ("G18", "G11", "G09")),
)


@dataclass
class Room:
    code: str
    label: str
    seat: str
    cells: list[tuple[str, str]]


@dataclass
class Place:
    id: str
    name: str = ""
    door: str = ""
    sequence: str = ""
    status: str = ""
    rooms: list[Room] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    same_as: str = ""
    extra: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class Office:
    id: str
    title: str = ""
    can: str = ""
    handoff: str = ""
    site: str = ""
    not_here: str = ""


@dataclass
class Contract:
    id: str
    ends: str
    delivery: str
    cost: str


@dataclass
class Retired:
    name: str
    handling: str


@dataclass
class City:
    places: dict[str, Place] = field(default_factory=dict)
    offices: dict[str, Office] = field(default_factory=dict)
    contracts: list[Contract] = field(default_factory=list)
    powers: list[dict[str, str]] = field(default_factory=list)
    streets: list[dict[str, str]] = field(default_factory=list)
    flows: list[dict[str, str]] = field(default_factory=list)
    seasons: list[dict[str, str]] = field(default_factory=list)
    steps: list[dict[str, str]] = field(default_factory=list)
    day: list[dict[str, str]] = field(default_factory=list)
    drought: list[str] = field(default_factory=list)
    retired: list[Retired] = field(default_factory=list)
    population: str = ""
    unset: str = ""


def _stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def _plain(text: str) -> str:
    return text.replace("**", "").strip()


def _tables(text: str) -> list[tuple[list[str], list[list[str]]]]:
    lines = text.splitlines()
    found: list[tuple[list[str], list[list[str]]]] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith("|") and index + 1 < len(lines) and re.match(r"^\|\s*-+", lines[index + 1]):
            header = _cells(line)
            index += 2
            rows: list[list[str]] = []
            while index < len(lines) and lines[index].startswith("|"):
                rows.append(_cells(lines[index]))
                index += 1
            found.append((header, rows))
            continue
        index += 1
    return found


def _cells(line: str) -> list[str]:
    return [part.strip() for part in line.strip().strip("|").split("|")]


def _row(header: list[str], cells: list[str]) -> dict[str, str]:
    return {key: cells[i] if i < len(cells) else "" for i, key in enumerate(header)}


def _blocks(text: str) -> list[tuple[str, str]]:
    matches = list(re.finditer(r"^(#{2,3})[ \t]+(.+?)\s*$", text, re.M))
    blocks: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        blocks.append((match.group(2).strip(), text[start:end]))
    return blocks


def _prose(body: str) -> list[str]:
    lines: list[str] = []
    for line in body.splitlines():
        if line.startswith("|") or line.startswith("#"):
            continue
        stripped = line.strip()
        if stripped:
            lines.append(stripped)
    return lines


def _title_ids(title: str) -> list[str]:
    if "城外的村" in title:
        return ["G03", "G04"]
    found = re.findall(r"G\d{2}|X\d{2}", title)
    if title == "H" or title.startswith("H "):
        found.append("H")
    return list(dict.fromkeys(found))


def _room_code(label: str) -> str:
    token = label.split()[0] if label else ""
    if ROOM_CODE.fullmatch(token):
        return token
    return ""


def _mentions(text: str, place_id: str) -> bool:
    return re.search(rf"(?<![A-Z0-9]){re.escape(place_id)}(?!\d)", text) is not None


def _step_places(text: str) -> list[str]:
    # 「不能让门房单独裁决」是否定句，不把这一步算到城门上。
    usable = text.replace("不能让门房", "")
    found: list[str] = []
    for word, ids in STEP_WORDS:
        if word in usable:
            for place_id in ids:
                if place_id not in found:
                    found.append(place_id)
    return found


def load_lexicon() -> dict:
    data = yaml.safe_load(LEXICON.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        raise ValueError("词典.yaml 缺少 entries")
    return data


def validate_lexicon(city: City) -> list[str]:
    """词典里的席位名必须和城内结构、岗位表一致。"""
    data = load_lexicon()
    errors: list[str] = []
    by_id: dict[str, dict] = {}
    for entry in data["entries"]:
        entry_id = str(entry.get("id", ""))
        if not entry.get("name") or not entry.get("status") or not entry.get("means") or not entry.get("not"):
            errors.append(f"词典条目缺字段：{entry_id or entry.get('name')}")
        if entry_id in by_id:
            errors.append(f"词典 id 重复：{entry_id}")
        if entry_id:
            by_id[entry_id] = entry
    for place_id, place in city.places.items():
        entry = by_id.get(place_id)
        if entry is None:
            errors.append(f"词典没有 {place_id} {place.name}")
            continue
        if entry.get("name") != place.name:
            errors.append(f"词典 {place_id} 写的是「{entry.get('name')}」，城内结构是「{place.name}」")
        if place_id.startswith("G") and entry.get("role") != city.offices[place_id].title:
            errors.append(f"词典 {place_id} 的岗位是「{entry.get('role')}」，责任图是「{city.offices[place_id].title}」")
    for name in ("答伦", "达伦", "塔伦", "苇泊", "偷时", "校时署"):
        hits = [entry for entry in data["entries"] if entry.get("name") == name]
        if not hits:
            errors.append(f"词典没收「{name}」")
        elif hits[0].get("status") not in {"废止", "未接入", "历史方案"}:
            errors.append(f"「{name}」应标成废止、未接入或历史方案")
    return errors


def load() -> City:
    structure = STRUCTURE.read_text(encoding="utf-8")
    offices = OFFICES.read_text(encoding="utf-8")
    season = SEASON.read_text(encoding="utf-8")
    city = City()
    _load_structure(city, structure)
    _load_offices(city, offices)
    _load_season(city, season)
    return city


def _load_structure(city: City, text: str) -> None:
    pop = re.search(r"城心约\s*(\d+)，沿河约\s*(\d+)，牧地约\s*(\d+)", text)
    if pop:
        city.population = f"城心约 {pop.group(1)}，沿河约 {pop.group(2)}，牧地约 {pop.group(3)}"
    unset = re.search(r"日接待量、仓容、粮能撑几天、渠流量、价格和税费\*\*仍未定\*\*", text)
    if unset:
        city.unset = "日接待量、仓容、粮能撑几天、渠流量、价格和税费仍未定"

    for header, rows in _tables(text):
        if header[:2] == ["层", "净宽"]:
            city.streets = [_row(header, row) for row in rows]
        elif header[:2] == ["ID", "地方"]:
            for row in rows:
                item = _row(header, row)
                place_id = item.get("ID", "")
                if place_id in {"—", "-", "–"}:
                    city.retired.append(Retired(item.get("地方", ""), f"{item.get('状态', '')}。{item.get('从外到里', '')}"))
                    continue
                if not PLACE_ID.fullmatch(place_id):
                    continue
                city.places[place_id] = Place(
                    id=place_id,
                    name=item.get("地方", ""),
                    door=item.get("门开向", ""),
                    sequence=item.get("从外到里", ""),
                    status=item.get("状态", ""),
                )
        elif header[:2] == ["ID", "结构"]:
            for row in rows:
                item = _row(header, row)
                place = city.places.get(item.get("ID", ""))
                if place is None:
                    continue
                for key in header[1:]:
                    if item.get(key):
                        place.extra.append((key, item[key]))
        elif header[:1] == ["名字"]:
            for row in rows:
                item = _row(header, row)
                city.retired.append(Retired(item.get("名字", ""), item.get("处理", "")))

    covered: set[str] = set()
    for title, body in _blocks(text):
        ids = [place_id for place_id in _title_ids(title) if place_id in city.places]
        if not ids:
            continue
        covered.update(ids)
        notes = _prose(body)
        rooms: list[Room] = []
        for header, rows in _tables(body):
            if not header or header[0] != "房间":
                continue
            seat_at = next((i for i, name in enumerate(header) if "席位" in name), None)
            for row in rows:
                label = row[0] if row else ""
                seat = row[seat_at] if seat_at is not None and seat_at < len(row) else ""
                cells = [(header[i], row[i] if i < len(row) else "") for i in range(1, len(header)) if "席位" not in header[i]]
                rooms.append(Room(_room_code(label), label, seat, cells))
        for place_id in ids:
            place = city.places[place_id]
            place.rooms.extend(rooms)
            place.notes.extend(notes)
            if "序与 H 相同" in "\n".join(notes):
                place.same_as = "H"

    for title, body in _blocks(text):
        for line in _prose(body):
            for place in city.places.values():
                if place.id in covered or not place.id.startswith("G"):
                    continue
                if _mentions(line, place.id) and line not in place.notes:
                    place.notes.append(line)


def _load_offices(city: City, text: str) -> None:
    for header, rows in _tables(text):
        if header[:1] == ["权力来源"]:
            city.powers = [_row(header, row) for row in rows]
        elif header[:1] == ["ID"] and any("岗位" in name for name in header):
            for row in rows:
                item = _row(header, row)
                place_id = item.get("ID", "")
                if PLACE_ID.fullmatch(place_id):
                    city.offices[place_id] = Office(
                        place_id,
                        item.get("岗位（1 名主责）", ""),
                        item.get("自己有权做的事", ""),
                        item.get("必须交接／可被谁质疑", ""),
                    )
        elif header[:1] == ["关系 ID"]:
            for row in rows:
                item = _row(header, row)
                city.contracts.append(Contract(
                    item.get("关系 ID", ""),
                    item.get("两端", ""),
                    item.get("交付与核验", ""),
                    item.get("成本与争议", ""),
                ))
        elif header[:2] == ["ID", "落点"]:
            for row in rows:
                item = _row(header, row)
                office = city.offices.get(item.get("ID", ""))
                if office is not None:
                    office.site = item.get("落点", "")
                    office.not_here = item.get("不在这里做的事", "")


def _load_season(city: City, text: str) -> None:
    for header, rows in _tables(text):
        table = [_row(header, row) for row in rows]
        if header[:1] == ["流入／产出"] or (header and header[0].startswith("流入")):
            city.flows = table
        elif header[:1] == ["状态"]:
            city.seasons = table
        elif header and header[0].startswith("环节"):
            city.steps = table
        elif header[:1] == ["时段"]:
            city.day = table
    for title, body in _blocks(text):
        if "枯水触发" in title:
            city.drought = _prose(body)


def _visible(room: Room, place_id: str) -> bool:
    if not room.seat or "共用" in room.seat:
        return True
    if _mentions(room.seat, place_id):
        return True
    return SEAT.search(room.seat) is None


def _rooms_of(city: City, place: Place) -> tuple[list[Room], str]:
    if place.rooms:
        return [room for room in place.rooms if _visible(room, place.id)], ""
    if place.same_as and place.same_as in city.places:
        source = city.places[place.same_as]
        return [room for room in source.rooms if _visible(room, source.id)], place.same_as
    return [], ""


def _contracts_of(city: City, place_id: str) -> list[Contract]:
    return [item for item in city.contracts if _mentions(item.ends, place_id)]


def validate(city: City) -> list[str]:
    errors: list[str] = []
    seats = {f"G{i:02d}" for i in range(1, 21)}
    outdoors = {f"X{i:02d}" for i in range(1, 9)}
    expected = seats | outdoors | {"H"}
    found = set(city.places)
    if found != expected:
        errors.append(f"总表席位与 G01–G20、X01–X08、H 不一致：缺 {sorted(expected - found)}，多 {sorted(found - expected)}")
    if set(city.offices) != seats:
        errors.append(f"岗位表与 G01–G20 不一致：缺 {sorted(seats - set(city.offices))}，多 {sorted(set(city.offices) - seats)}")
    for place_id, office in city.offices.items():
        if not office.site:
            errors.append(f"{place_id} 没有城郭落点")
        if not office.title or not office.can or not office.handoff:
            errors.append(f"{place_id} 的岗位、权限或交接是空的")
    contract_ids = [item.id for item in city.contracts]
    if contract_ids != [f"C{i:02d}" for i in range(1, 10)]:
        errors.append(f"交接应是 C01–C09，实际是 {contract_ids}")
    for item in city.contracts:
        mentioned = SEAT.findall(item.ends)
        if not mentioned:
            errors.append(f"{item.id} 没有席位端点")
        unknown = [place_id for place_id in mentioned if place_id not in city.offices]
        if unknown:
            errors.append(f"{item.id} 指向不存在的席位 {unknown}")
    for place_id in sorted(seats - {"G17", "G20"}):
        place = city.places[place_id]
        rooms, _source = _rooms_of(city, place)
        if not any(room.code.startswith("R") for room in rooms):
            errors.append(f"{place_id} 没有从外到里的房间")
    if "没有 R1" not in "\n".join(city.places["G20"].notes):
        errors.append("G20 应写明没有自己的房间")
    if "G09" not in city.places["G17"].door and not any("G09" in line for line in city.places["G17"].notes):
        errors.append("G17 应坐在 G09 里")
    retired = "\n".join(item.name + item.handling for item in city.retired)
    for name in RETIRED_NAMES:
        if name not in retired:
            errors.append(f"作废清单里没有 {name}")
    for place in city.places.values():
        for name in ("校时署", "更鼓台", "天约高台"):
            if name in place.name:
                errors.append(f"{place.id} 仍把 {name} 当成现行地方")
    if not city.population:
        errors.append("没有读到城心、沿河、牧地的人口量级")
    if not city.unset:
        errors.append("城内结构里应保留吞吐数字未定这一句")
    if len(city.seasons) != 3:
        errors.append(f"年景应是丰水、平年、枯水三行，实际 {len(city.seasons)} 行")
    if len(city.steps) != 8:
        errors.append(f"商队应是八步，实际 {len(city.steps)} 步")
    for index, step in enumerate(city.steps, start=1):
        places = _step_places(" ".join(step.values()))
        if not places:
            errors.append(f"商队第 {index} 步对不上任何席位：{step.get('环节与地点', '')}")
        missing = [place_id for place_id in places if place_id not in city.places]
        if missing:
            errors.append(f"商队第 {index} 步指向不存在的席位 {missing}")
    if len(city.day) != 5:
        errors.append(f"一天试跑应是五个时段，实际 {len(city.day)} 段")
    if not city.drought:
        errors.append("没有读到枯水触发与恢复")
    if len(city.streets) < 4:
        errors.append("街道净宽表不完整")
    errors.extend(validate_lexicon(city))
    return errors


def _print_place(city: City, place: Place) -> None:
    print(f"{place.id}  {_plain(place.name)}")
    print(f"状态  {_plain(place.status)}")
    print(f"门    {_plain(place.door)}")
    print(f"顺序  {_plain(place.sequence)}")
    office = city.offices.get(place.id)
    if office is not None:
        print(f"岗位  {_plain(office.title)}")
        print(f"有权  {_plain(office.can)}")
        print(f"交接  {_plain(office.handoff)}")
        print(f"落点  {_plain(office.site)}")
        print(f"不做  {_plain(office.not_here)}")
    for key, value in place.extra:
        print(f"{key}  {_plain(value)}")
    rooms, source = _rooms_of(city, place)
    if source:
        labels = "、".join(_plain(room.label) for room in rooms)
        print(f"房间  序与 {source} 相同：{labels}")
        print(f"  门的方向看上面这一席，不沿用 {source} 的朝向")
    elif rooms:
        print("房间")
        for room in rooms:
            seat = f"（{_plain(room.seat)}）" if room.seat and room.seat not in {"—", "-"} else ""
            print(f"  {_plain(room.label)}{seat}")
            for key, value in room.cells:
                if value:
                    print(f"    {key}  {_plain(value)}")
    contracts = _contracts_of(city, place.id)
    if contracts:
        print("契约")
        for item in contracts:
            print(f"  {item.id}  {_plain(item.ends)}")
            print(f"    交付  {_plain(item.delivery)}")
            print(f"    争议  {_plain(item.cost)}")
    if place.notes:
        print("说明")
        for line in place.notes:
            print(f"  {_plain(line)}")
    if city.unset and place.id.startswith("G"):
        print(f"未定  {city.unset}")


def _resolve(city: City, token: str) -> Place | None:
    key = token.strip().upper()
    if key in city.places:
        return city.places[key]
    hits = [place for place in city.places.values() if token and (token in place.name or token in place.id)]
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        names = "、".join(f"{place.id} {place.name}" for place in hits)
        raise ValueError(f"「{token}」对上多处：{names}")
    return None


def _retired_hits(city: City, token: str) -> list[Retired]:
    return [item for item in city.retired if token and token in item.name]


def _search_lines(city: City, query: str) -> list[str]:
    needle = query.lower()
    lines: list[str] = []
    for item in city.retired:
        blob = f"{item.name} {item.handling}"
        if needle in blob.lower():
            lines.append(f"作废  {item.name}  {item.handling}")
    for place in city.places.values():
        chunks = [place.id, place.name, place.door, place.sequence, place.status, *place.notes]
        chunks.extend(value for _key, value in place.extra)
        for room in place.rooms:
            if not _visible(room, place.id):
                continue
            chunks.append(room.label)
            chunks.extend(value for _key, value in room.cells)
        office = city.offices.get(place.id)
        if office is not None:
            chunks.extend((office.title, office.can, office.handoff, office.site, office.not_here))
        blob = "\n".join(chunks)
        if needle in blob.lower():
            lines.append(f"{place.id}  {place.name}  {place.sequence}")
    for item in city.contracts:
        blob = f"{item.id} {item.ends} {item.delivery} {item.cost}"
        if needle in blob.lower():
            lines.append(f"{item.id}  {item.ends}")
    for step in city.steps:
        blob = " ".join(step.values())
        if needle in blob.lower():
            lines.append(f"商队  {step.get('环节与地点', blob)}")
    return lines


def _print_dict_rows(rows: list[dict[str, str]]) -> None:
    for row in rows:
        values = list(row.values())
        if not values:
            continue
        print(_plain(values[0]))
        for key, value in list(row.items())[1:]:
            print(f"  {key}  {_plain(value)}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="duanju city", description="查答伦纪元 1 年。正文仍是三份 Markdown。")
    commands = parser.add_subparsers(dest="cmd")

    commands.add_parser("map", help="总表、街道净宽")
    show = commands.add_parser("show", help="一处席位的房间、权责和契约")
    show.add_argument("ids", nargs="+")
    find = commands.add_parser("find", help="在现行城内找词")
    find.add_argument("query")
    commands.add_parser("offices", help="四种权力、二十个岗位、九条交接")
    season = commands.add_parser("season", help="资源账和丰水、平年、枯水")
    season.add_argument("name", nargs="?", help="丰水、平年或枯水")
    commands.add_parser("caravan", help="商队八步，并标出现行席位")
    commands.add_parser("day", help="平年繁忙日，以及同日来水减少")
    commands.add_parser("check", help="核对席位、房间、契约、商队，以及词典和城能不能对上")
    word = commands.add_parser("dict", help="查答伦词典。不带词时列出全部")
    word.add_argument("query", nargs="?", help="名字、席位 ID，或状态，例如 答伦、G08、废止")
    return parser


def main(argv: list[str] | None = None) -> None:
    _stdout()
    parser = build_parser()
    args = parser.parse_args(argv)
    city = load()
    command = args.cmd or "map"
    if command == "check":
        errors = validate(city)
        if errors:
            print("\n".join(errors))
            raise SystemExit(1)
        print("答伦纪元 1 年对得上：20 个岗位、房间顺序、C01–C09、三种年景、商队八步、一天五个时段。")
        print(city.population)
        print(city.unset)
        return
    if command == "map":
        print(f"答伦 · 纪元 1 年 · {city.population}")
        print(city.unset)
        print("漏刻、校时署、天庭不在下面的席位里。")
        print()
        for place in city.places.values():
            print(f"{place.id:<4} {_plain(place.name)}｜{_plain(place.door)}｜{_plain(place.sequence)}｜{_plain(place.status)}")
        print("\n街道")
        for row in city.streets:
            print(f"  {row.get('层', '')}  {row.get('净宽', '')}  {row.get('连接', '')}")
        return
    if command == "show":
        for index, token in enumerate(args.ids):
            if index:
                print()
            retired = _retired_hits(city, token)
            place = _resolve(city, token)
            if place is None and retired:
                for item in retired:
                    print(f"不作现行  {item.name}")
                    print(f"  {item.handling}")
                continue
            if place is None:
                known = "、".join(list(city.places)[:8])
                raise ValueError(f"没有「{token}」。席位例如 {known}")
            _print_place(city, place)
        return
    if command == "find":
        retired = _retired_hits(city, args.query)
        lines = _search_lines(city, args.query)
        if not lines:
            print(f"现行城里没有「{args.query}」。")
            if retired:
                for item in retired:
                    print(f"作废  {item.name}  {item.handling}")
            return
        for line in lines[:40]:
            print(_plain(line))
        if len(lines) > 40:
            print(f"还有 {len(lines) - 40} 条。把词写长一点。")
        return
    if command == "offices":
        print("四种权力")
        _print_dict_rows(city.powers)
        print("\n岗位")
        for place_id, office in city.offices.items():
            place = city.places.get(place_id)
            name = place.name if place else ""
            print(f"{place_id}  {_plain(name)}  {_plain(office.title)}")
            print(f"  有权  {_plain(office.can)}")
            print(f"  交接  {_plain(office.handoff)}")
            print(f"  落点  {_plain(office.site)}")
            print(f"  不做  {_plain(office.not_here)}")
        print("\n交接")
        for item in city.contracts:
            print(f"{item.id}  {_plain(item.ends)}")
            print(f"  交付  {_plain(item.delivery)}")
            print(f"  争议  {_plain(item.cost)}")
        return
    if command == "season":
        if not args.name:
            print("资源")
            _print_dict_rows(city.flows)
            print("\n年景")
            _print_dict_rows(city.seasons)
            print(f"\n{city.unset}")
            return
        rows = [row for row in city.seasons if args.name in row.get("状态", "")]
        if not rows:
            names = "、".join(row.get("状态", "") for row in city.seasons)
            raise ValueError(f"没有「{args.name}」。可选 {names}")
        _print_dict_rows(rows)
        if "枯水" in args.name:
            print("\n枯水触发与恢复")
            for line in city.drought:
                print(f"  {line}")
        print(f"\n{city.unset}")
        return
    if command == "caravan":
        for step in city.steps:
            title = _plain(step.get("环节与地点", ""))
            places = _step_places(" ".join(step.values()))
            print(title)
            for key, value in step.items():
                if key != "环节与地点":
                    print(f"  {key}  {_plain(value)}")
            named = "、".join(f"{place_id} {city.places[place_id].name}" for place_id in places if place_id in city.places)
            print(f"  席位  {named}")
        return
    if command == "day":
        _print_dict_rows(city.day)
        print(f"\n{city.unset}")
        return
    if command == "dict":
        _print_lexicon(args.query)
        return
    parser.print_help()


def _print_lexicon(query: str | None) -> None:
    entries = load_lexicon()["entries"]
    if not query:
        for entry in entries:
            role = f"  {entry['role']}" if entry.get("role") else ""
            print(f"{entry['name']}{role}  〔{entry['status']}〕  {entry['kind']}")
        return
    needle = query.lower()
    hits = []
    for entry in entries:
        blob = "\n".join([
            str(entry.get("id", "")),
            str(entry.get("name", "")),
            str(entry.get("role", "")),
            str(entry.get("kind", "")),
            str(entry.get("status", "")),
            " ".join(entry.get("also") or []),
            str(entry.get("means", "")),
            str(entry.get("not", "")),
        ])
        if needle in blob.lower():
            hits.append(entry)
    if not hits:
        print(f"词典里没有「{query}」。")
        return
    for index, entry in enumerate(hits):
        if index:
            print()
        role = f"（{entry['role']}）" if entry.get("role") else ""
        print(f"{entry.get('id', '')}  {entry['name']}{role}")
        print(f"状态  {entry['status']}  {entry['kind']}")
        print(f"是    {entry['means'].strip()}")
        print(f"不是  {entry['not'].strip()}")
        print(f"见    {entry['source']}")
