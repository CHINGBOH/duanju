# -*- coding: utf-8 -*-
from pathlib import Path

SVG = r"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1680" font-family="Microsoft YaHei, SimHei, sans-serif">
  <rect width="1080" height="1680" fill="#f6f1e7"/>
  <text x="64" y="78" font-size="42" font-weight="700" fill="#1c1917">电影是怎么回事</text>
  <text x="64" y="122" font-size="22" fill="#57534e">用镜头，把两个人的关系，从一句换成另一句。</text>
  <text x="64" y="188" font-size="18" font-weight="700" fill="#9a3412">从大到小</text>
  <rect x="64" y="208" width="952" height="86" rx="16" fill="#1c1917"/>
  <text x="92" y="246" font-size="22" font-weight="700" fill="#f6f1e7">整部电影</text>
  <text x="92" y="274" font-size="18" fill="#e7e5e4">开头：他是才子，她不认识他。结尾：她认出他，跟他走。回不去了。</text>
  <rect x="108" y="310" width="864" height="78" rx="16" fill="#44403c"/>
  <text x="136" y="344" font-size="20" font-weight="700" fill="#f6f1e7">一集</text>
  <text x="136" y="370" font-size="17" fill="#e7e5e4">只把上面那句话往前送一步。送到一半停住，下一集再接。</text>
  <rect x="152" y="404" width="776" height="78" rx="16" fill="#78716c"/>
  <text x="180" y="438" font-size="20" font-weight="700" fill="#fafaf9">一场</text>
  <text x="180" y="464" font-size="17" fill="#f5f5f4">只有两个人。关系只变一次。话说再多，关系没变，这场就白拍了。</text>
  <rect x="196" y="498" width="688" height="78" rx="16" fill="#c2410c"/>
  <text x="224" y="532" font-size="20" font-weight="700" fill="#fff7ed">一个镜头</text>
  <text x="224" y="558" font-size="17" fill="#ffedd5">这一下只干一件事：给谁看、看他的什么。</text>
  <text x="64" y="630" font-size="18" font-weight="700" fill="#9a3412">一场戏的四步</text>
  <rect x="64" y="650" width="210" height="168" rx="16" fill="#fff" stroke="#1c1917" stroke-width="2"/>
  <text x="84" y="686" font-size="15" fill="#9a3412">第 1 步</text>
  <text x="84" y="718" font-size="24" font-weight="700" fill="#1c1917">先摆好</text>
  <text x="84" y="754" font-size="16" fill="#44403c">谁强谁弱</text>
  <text x="84" y="778" font-size="16" fill="#44403c">话还没说</text>
  <rect x="298" y="650" width="210" height="168" rx="16" fill="#fff" stroke="#1c1917" stroke-width="2"/>
  <text x="318" y="686" font-size="15" fill="#9a3412">第 2 步</text>
  <text x="318" y="718" font-size="24" font-weight="700" fill="#1c1917">给压力</text>
  <text x="318" y="754" font-size="16" fill="#44403c">一句就把对方</text>
  <text x="318" y="778" font-size="16" fill="#44403c">按住</text>
  <rect x="532" y="650" width="210" height="168" rx="16" fill="#fff" stroke="#1c1917" stroke-width="2"/>
  <text x="552" y="686" font-size="15" fill="#9a3412">第 3 步</text>
  <text x="552" y="718" font-size="24" font-weight="700" fill="#1c1917">不接招</text>
  <text x="552" y="754" font-size="16" fill="#44403c">换张脸、换种口气</text>
  <text x="552" y="778" font-size="16" fill="#44403c">把话接住</text>
  <rect x="766" y="650" width="250" height="168" rx="16" fill="#1c1917"/>
  <text x="786" y="686" font-size="15" fill="#fdba74">第 4 步</text>
  <text x="786" y="718" font-size="24" font-weight="700" fill="#fff7ed">关系变了</text>
  <text x="786" y="754" font-size="16" fill="#e7e5e4">多半看听的人</text>
  <text x="786" y="778" font-size="16" fill="#e7e5e4">那张脸</text>
  <text x="64" y="872" font-size="18" font-weight="700" fill="#9a3412">什么时候切镜头：小强死了</text>
  <text x="64" y="902" font-size="16" fill="#57534e">还是同一个人，但换了一件事，就要切。换成另一个人，也要切。</text>
  <rect x="64" y="928" width="250" height="280" rx="16" fill="#fff" stroke="#1c1917" stroke-width="2"/>
  <circle cx="189" cy="1036" r="52" fill="#fde68a" stroke="#1c1917" stroke-width="2"/>
  <ellipse cx="170" cy="1024" rx="8" ry="10" fill="#1c1917"/>
  <ellipse cx="208" cy="1024" rx="8" ry="10" fill="#1c1917"/>
  <path d="M172 1056 Q189 1074 206 1056" fill="none" stroke="#1c1917" stroke-width="3"/>
  <text x="84" y="1124" font-size="18" font-weight="700" fill="#1c1917">嘴张开，喊名字</text>
  <text x="84" y="1152" font-size="16" fill="#44403c">「小强！你怎么呀？」</text>
  <text x="84" y="1180" font-size="15" fill="#9a3412">这件事：在叫他</text>
  <path d="M326 1052 H400" stroke="#c2410c" stroke-width="3"/>
  <polygon points="400,1044 416,1052 400,1060" fill="#c2410c"/>
  <text x="318" y="1092" font-size="14" fill="#c2410c">还是他</text>
  <text x="318" y="1114" font-size="14" fill="#c2410c">换件事</text>
  <rect x="424" y="928" width="250" height="280" rx="16" fill="#fff" stroke="#1c1917" stroke-width="2"/>
  <g transform="rotate(-18 549 1036)">
    <circle cx="549" cy="1036" r="52" fill="#fde68a" stroke="#1c1917" stroke-width="2"/>
    <path d="M526 1020 Q534 1028 542 1020" fill="none" stroke="#1c1917" stroke-width="3"/>
    <path d="M556 1020 Q564 1028 572 1020" fill="none" stroke="#1c1917" stroke-width="3"/>
    <path d="M534 1062 Q549 1054 564 1062" fill="none" stroke="#1c1917" stroke-width="3"/>
  </g>
  <text x="444" y="1124" font-size="18" font-weight="700" fill="#1c1917">眼睛闭上</text>
  <text x="444" y="1152" font-size="16" fill="#44403c">「白发人送黑发人」</text>
  <text x="444" y="1180" font-size="15" fill="#9a3412">这件事：在办丧事</text>
  <path d="M686 1052 H760" stroke="#c2410c" stroke-width="3"/>
  <polygon points="760,1044 776,1052 760,1060" fill="#c2410c"/>
  <text x="686" y="1092" font-size="14" fill="#c2410c">换成</text>
  <text x="670" y="1114" font-size="14" fill="#c2410c">另一个人</text>
  <rect x="784" y="928" width="232" height="280" rx="16" fill="#1c1917"/>
  <circle cx="900" cy="1036" r="52" fill="#fde68a" stroke="#f6f1e7" stroke-width="2"/>
  <circle cx="882" cy="1024" r="7" fill="#1c1917"/>
  <circle cx="918" cy="1024" r="7" fill="#1c1917"/>
  <ellipse cx="900" cy="1060" rx="14" ry="10" fill="#1c1917"/>
  <text x="804" y="1124" font-size="18" font-weight="700" fill="#fff7ed">旁边的人</text>
  <text x="804" y="1152" font-size="16" fill="#e7e5e4">「身光颈靓」</text>
  <text x="804" y="1180" font-size="15" fill="#fdba74">笑落在这张脸上</text>
  <text x="64" y="1264" font-size="18" font-weight="700" fill="#9a3412">什么时候别切</text>
  <text x="64" y="1294" font-size="16" fill="#57534e">两件东西必须一起看见，就留在同一个画面里。切开，观众就只听到讲解。</text>
  <rect x="64" y="1320" width="952" height="200" rx="16" fill="#fff" stroke="#1c1917" stroke-width="2"/>
  <circle cx="220" cy="1400" r="28" fill="#fde68a" stroke="#1c1917" stroke-width="2"/>
  <path d="M220 1428 V1490" stroke="#1c1917" stroke-width="3"/>
  <path d="M220 1450 H270" stroke="#1c1917" stroke-width="3"/>
  <text x="190" y="1518" font-size="15" fill="#44403c">头仰着</text>
  <path d="M360 1388 Q460 1424 400 1490" fill="none" stroke="#c2410c" stroke-width="6" stroke-linecap="round"/>
  <text x="420" y="1460" font-size="16" fill="#9a3412">一块布抽过来</text>
  <text x="620" y="1410" font-size="20" font-weight="700" fill="#1c1917">一个画面里</text>
  <text x="620" y="1444" font-size="17" fill="#44403c">摆谱和被拆穿同时发生。</text>
  <text x="620" y="1474" font-size="17" fill="#44403c">这就是一整句话。</text>
  <text x="64" y="1578" font-size="18" fill="#1c1917">记三句就够：关系有没有换成新的一句。这一下是谁。这一下在干什么。</text>
  <text x="64" y="1612" font-size="16" fill="#78716c">人没换、事也没换，镜头就停着。人换了，或者事换了，再切。</text>
  <text x="64" y="1646" font-size="16" fill="#78716c">近一点只是把这件事说得更响，不代表更感动。</text>
</svg>
"""

root = Path(__file__).resolve().parents[1]
out = root / "docs" / "电影是怎么回事.svg"
out.write_text(SVG, encoding="utf-8")
html = root / "docs" / "电影是怎么回事.html"
html.write_text(
    "<!DOCTYPE html><meta charset=\"utf-8\"><title>电影是怎么回事</title>"
    "<body style=\"margin:0;background:#f6f1e7\">"
    + SVG
    + "</body>",
    encoding="utf-8",
)
print("svg", out.stat().st_size, "电影" in out.read_text(encoding="utf-8"))
print("html", html.stat().st_size)
