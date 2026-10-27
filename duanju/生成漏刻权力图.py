"""从岗位和契约数据生成可交互 HTML 与可独立查看的 SVG。仅使用标准库。"""

from __future__ import annotations

import html
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "漏刻_权力框架.json"
HTML_OUT = ROOT / "漏刻_权力关系图.html"
SVG_OUT = ROOT / "漏刻_权力关系图.svg"


def e(value: object) -> str:
    return html.escape(str(value), quote=True)


def build_svg(data: dict) -> str:
    offices = {office["id"]: office for office in data["offices"]}
    colors = {faction["id"]: faction["color"] for faction in data["factions"]}
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1200" role="img" aria-label="漏刻开篇时代权力岗位与契约关系图">',
        '<style>text{font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif} '
        '.ground{fill:#111b27}.zone{fill:#172332;stroke:#334358;stroke-width:2;rx:24} '
        '.zone-title{fill:#e7edf5;font-size:25px;font-weight:700} '
        '.edge{stroke:#7790a3;stroke-width:2;opacity:.35;fill:none;cursor:pointer} '
        '.edge:hover,.edge.active{stroke:#f5cf7d;stroke-width:5;opacity:1} '
        '.edge.off{opacity:.045} '
        '.node{cursor:pointer}.node rect{fill:#203244;stroke-width:3;rx:14} '
        '.node:hover rect,.node.active rect{fill:#31465b;stroke-width:5} '
        '.node.off{opacity:.22}.office{fill:#f3f6fa;font-size:22px;font-weight:700} '
        '.holder{fill:#f3d18b;font-size:20px}.mandate{fill:#b5c7d5;font-size:14px} '
        '.small{fill:#859bb0;font-size:15px}.title{fill:#fff;font-size:34px;font-weight:700} '
        '.subtitle{fill:#a8bbca;font-size:17px}</style>',
        '<rect class="ground" width="1920" height="1200"/>',
        '<text class="title" x="70" y="49">漏刻 · 答伦城权力岗位与直接契约</text>',
        '<text class="subtitle" x="70" y="78">纪元第1年切面 · 框内一岗一人 · 连线可在 HTML 中点选查看契约</text>',
    ]
    zones = [
        ("heaven", "天庭", 435, 82, 1120, 170),
        ("east", "澜朝 · 农耕王朝", 55, 328, 265, 595),
        ("court", "绿洲王廷", 435, 303, 970, 402),
        ("city", "城中机构与民间", 435, 745, 1120, 385),
        ("north", "厄兰诸帐 · 游牧联盟", 1600, 328, 265, 595),
    ]
    for faction, title, x, y, width, height in zones:
        parts.append(f'<rect class="zone" x="{x}" y="{y}" width="{width}" height="{height}"/>')
        parts.append(f'<text class="zone-title" x="{x + 20}" y="{y + 36}" fill="{colors[faction]}">{e(title)}</text>')

    # 边先画，节点后画；默认淡化交叉线，点击节点后突出相邻契约。
    for contract in data["contracts"]:
        a, b = offices[contract["a"]], offices[contract["b"]]
        x1, y1 = a["x"] + 105, a["y"] + 53
        x2, y2 = b["x"] + 105, b["y"] + 53
        parts.append(
            f'<line class="edge" data-contract="{e(contract["id"])}" '
            f'data-a="{e(a["id"])}" data-b="{e(b["id"])}" '
            f'x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">'
            f'<title>{e(contract["id"])} {e(contract["name"])}：{e(a["title"])} ↔ {e(b["title"])}</title></line>'
        )

    for office in data["offices"]:
        x, y = office["x"], office["y"]
        mandate = office["power"]
        if len(mandate) > 11:
            mandate = mandate[:11] + "…"
        parts.append(
            f'<g class="node" data-role="{e(office["id"])}">'
            f'<rect x="{x}" y="{y}" width="210" height="106" stroke="{colors[office["faction"]]}"/>'
            f'<text class="small" x="{x + 14}" y="{y + 24}">{e(office["id"])} · {e(office["faction"])}</text>'
            f'<text class="office" x="{x + 14}" y="{y + 51}">{e(office["title"])}</text>'
            f'<text class="holder" x="{x + 14}" y="{y + 76}">{e(office["holder"])}</text>'
            f'<text class="mandate" x="{x + 14}" y="{y + 96}">{e(mandate)}</text>'
            f'<title>{e(office["title"])}：{e(office["holder"])}。{e(office["power"])}</title>'
            '</g>'
        )
    parts.append('</svg>')
    return "\n".join(parts)


def build_html(data: dict, svg: str) -> str:
    embedded = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    template = r'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>漏刻 · 权力关系图</title>
<style>
  :root{color-scheme:dark;font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif}
  *{box-sizing:border-box} body{margin:0;background:#0b131d;color:#e9eef3}
  header{padding:18px 24px;border-bottom:1px solid #334358;display:flex;gap:20px;align-items:center;flex-wrap:wrap}
  h1{font-size:22px;margin:0} .meta{color:#a7b8c8;font-size:14px}
  main{display:grid;grid-template-columns:minmax(0,1fr) 365px;height:calc(100vh - 78px);min-height:650px}
  .canvas{min-width:0;overflow:auto;background:#111b27} .canvas svg{width:100%;min-width:1050px;height:auto;display:block}
  aside{border-left:1px solid #334358;padding:20px;overflow:auto;background:#142130}
  aside h2{font-size:21px;margin:0 0 12px} aside h3{font-size:15px;color:#f3d18b;margin:20px 0 6px}
  p{line-height:1.55}.muted{color:#9eafbf}.role-list{padding:0;list-style:none}
  .role-list button{width:100%;text-align:left;margin:4px 0;background:#203244;color:#edf3f8;border:1px solid #3d5268;padding:9px;border-radius:8px;cursor:pointer}
  .role-list button:hover{border-color:#f3d18b} .chips{display:flex;gap:7px;flex-wrap:wrap;margin:14px 0}
  button{font:inherit} .chip,.export{background:#213246;color:#e9eef3;border:1px solid #455b6f;border-radius:8px;padding:7px 10px;cursor:pointer}
  .chip.active{background:#745a36;border-color:#d2a965} .export{margin-left:auto}
  .detail{background:#1b2b3c;border-radius:10px;padding:14px;margin:12px 0;border:1px solid #385066}
  .label{font-size:12px;color:#9eafbf;letter-spacing:.05em} .value{margin-top:3px}
  @media(max-width:900px){main{display:block;height:auto}.canvas svg{min-width:850px}aside{border-left:0;border-top:1px solid #334358;max-height:none}}
</style>
</head>
<body>
<header><div><h1>《漏刻》答伦城权力岗位网络</h1><div class="meta">纪元第1年 · 一岗一人 · 约700年七段规划的首张切面</div></div><button class="export" id="export">下载当前 SVG</button></header>
<main><div class="canvas" id="canvas">__SVG__</div><aside id="panel"><h2>读图方法</h2><p>点一个岗位，查看其现任者与直接契约；点一条连线，查看双方义务、凭据和违约后果。关系未定稿。</p><div class="chips" id="filters"></div><p class="muted">背景年代分段：建约、扩张、承压、改制、裂约、重订、余响。后六段尚未填写任职者，不沿用第1年的姓名。</p><h3>岗位索引</h3><ul class="role-list" id="roles"></ul></aside></main>
<script type="application/json" id="data">__DATA__</script>
<script>
(() => {
  const data = JSON.parse(document.getElementById('data').textContent);
  const byRole = Object.fromEntries(data.offices.map(x => [x.id,x]));
  const byContract = Object.fromEntries(data.contracts.map(x => [x.id,x]));
  const panel = document.getElementById('panel');
  const svg = document.querySelector('#canvas svg');
  let activeFaction = 'all';
  let selected = null;
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const row = (label,value) => `<div class="detail"><div class="label">${esc(label)}</div><div class="value">${esc(value)}</div></div>`;
  function clearMarks(){svg.querySelectorAll('.node,.edge').forEach(el=>el.classList.remove('active','off'));}
  function selectRole(id){
    selected = {type:'role',id}; activeFaction = 'all'; clearMarks();
    const related = data.contracts.filter(c=>c.a===id||c.b===id);
    svg.querySelectorAll('.node').forEach(el=>el.classList.toggle('off',el.dataset.role!==id && !related.some(c=>c.a===el.dataset.role||c.b===el.dataset.role)));
    svg.querySelectorAll('.edge').forEach(el=>{el.classList.toggle('active',related.some(c=>c.id===el.dataset.contract));el.classList.toggle('off',!related.some(c=>c.id===el.dataset.contract));});
    svg.querySelector(`[data-role="${id}"]`).classList.add('active');
    const o=byRole[id];
    panel.innerHTML=`<h2>${esc(o.title)} · ${esc(o.holder)}</h2><p class="muted">${esc(o.faction)} / ${esc(id)}</p>${row('岗位权限',o.power)}<h3>直接契约（${related.length}）</h3><ul class="role-list">${related.map(c=>`<li><button data-open-contract="${c.id}">${esc(c.id)} ${esc(c.name)} · ${esc(byRole[c.a===id?c.b:c.a].title)}</button></li>`).join('')}</ul><button class="chip" id="back">返回全图</button>`;
    panel.querySelectorAll('[data-open-contract]').forEach(b=>b.onclick=()=>selectContract(b.dataset.openContract));
    panel.querySelector('#back').onclick=showIndex;
  }
  function selectContract(id){
    selected={type:'contract',id}; clearMarks();
    const c=byContract[id];
    svg.querySelectorAll('.edge').forEach(el=>el.classList.toggle('off',el.dataset.contract!==id));
    svg.querySelectorAll('.node').forEach(el=>el.classList.toggle('off',el.dataset.role!==c.a&&el.dataset.role!==c.b));
    svg.querySelector(`[data-contract="${id}"]`).classList.add('active');
    svg.querySelector(`[data-role="${c.a}"]`).classList.add('active');
    svg.querySelector(`[data-role="${c.b}"]`).classList.add('active');
    panel.innerHTML=`<h2>${esc(c.id)} · ${esc(c.name)}</h2><p class="muted">${esc(c.kind)}</p>${row(byRole[c.a].title+' · '+byRole[c.a].holder,c.a_duty)}${row(byRole[c.b].title+' · '+byRole[c.b].holder,c.b_duty)}${row('凭据',c.proof)}${row('违约或争议',c.breach)}<button class="chip" id="goA">查看 ${esc(byRole[c.a].title)}</button> <button class="chip" id="goB">查看 ${esc(byRole[c.b].title)}</button> <button class="chip" id="back">返回全图</button>`;
    panel.querySelector('#goA').onclick=()=>selectRole(c.a);panel.querySelector('#goB').onclick=()=>selectRole(c.b);panel.querySelector('#back').onclick=showIndex;
  }
  function showIndex(){
    selected=null; clearMarks();
    panel.innerHTML='<h2>读图方法</h2><p>点一个岗位，查看现任者与直接契约；点一条连线，查看双方义务、凭据和违约后果。所有内容均为架空世界观提案。</p><div class="chips" id="filters"></div><p class="muted">七百年分为七个暂定阶段；此图只显示纪元第1年的任职切面。后续时代需要新增任职记录与契约版本。</p><h3>岗位索引</h3><ul class="role-list" id="roles"></ul>';
    const filters=panel.querySelector('#filters');
    [{id:'all',name:'全部'},...data.factions].forEach(f=>{let b=document.createElement('button');b.className='chip'+(activeFaction===f.id?' active':'');b.textContent=f.name;b.onclick=()=>{activeFaction=f.id;showIndex();};filters.appendChild(b);});
    const list=panel.querySelector('#roles');
    data.offices.filter(o=>activeFaction==='all'||o.faction===activeFaction).forEach(o=>{let li=document.createElement('li'),b=document.createElement('button');b.textContent=`${o.id} ${o.title} · ${o.holder}`;b.onclick=()=>selectRole(o.id);li.appendChild(b);list.appendChild(li);});
    if(activeFaction!=='all'){svg.querySelectorAll('.node').forEach(el=>el.classList.toggle('off',byRole[el.dataset.role].faction!==activeFaction));svg.querySelectorAll('.edge').forEach(el=>el.classList.toggle('off',byRole[el.dataset.a].faction!==activeFaction&&byRole[el.dataset.b].faction!==activeFaction));}
  }
  svg.querySelectorAll('.node').forEach(el=>el.addEventListener('click',()=>selectRole(el.dataset.role)));
  svg.querySelectorAll('.edge').forEach(el=>el.addEventListener('click',()=>selectContract(el.dataset.contract)));
  document.getElementById('export').onclick=()=>{const clone=svg.cloneNode(true);clone.querySelectorAll('.node,.edge').forEach(el=>el.classList.remove('active','off'));const blob=new Blob([new XMLSerializer().serializeToString(clone)],{type:'image/svg+xml'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='漏刻_权力关系图.svg';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);};
  showIndex();
})();
</script>
</body>
</html>'''
    return template.replace("__SVG__", svg).replace("__DATA__", embedded)


def main() -> None:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    ids = [office["id"] for office in data["offices"]]
    holders = [office["holder"] for office in data["offices"]]
    if len(ids) != len(set(ids)) or len(holders) != len(set(holders)):
        raise ValueError("岗位 ID 或开篇任职者有重复")
    for contract in data["contracts"]:
        if contract["a"] not in ids or contract["b"] not in ids:
            raise ValueError(f"{contract['id']} 指向不存在的岗位")
    svg = build_svg(data)
    SVG_OUT.write_text(svg, encoding="utf-8")
    HTML_OUT.write_text(build_html(data, svg), encoding="utf-8")
    print(f"生成 {len(ids)} 个岗位、{len(data['contracts'])} 条直接契约")
    print(SVG_OUT)
    print(HTML_OUT)


if __name__ == "__main__":
    main()
