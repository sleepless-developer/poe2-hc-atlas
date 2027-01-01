"""Keep the standalone reader in sync with the interactive PoE 2 atlas."""
import ast
import json
import re
import sys
from html import escape
from pathlib import Path

docs = Path(__file__).resolve().parent / "docs"
page = (docs / "index.html").read_text(encoding="utf-8")
reader = docs / "guide.html"


def grab(pattern):
    match = re.search(pattern, page)
    if not match:
        raise ValueError("Atlas data or markup missing")
    return match[1]


def between(start, end):
    pos = page.index(start)
    return page[pos:page.index(end, pos)]


core = json.loads(grab(r"const data=\[null,\.\.\.(.*?)\],edges="))
edges = json.loads(grab(r"\],edges=(.*?);"))
gates = dict(re.findall(r"(\w+):'([^']+)'", grab(r"const gate=\{(.*?)\};")))
risk = set(json.loads(grab(r"const red=new Set\((\[.*?\])\)")))
plans = json.loads(grab(r"const plans=(.*);"))
wombs = json.loads(grab(r"const wombPaths=(.*);"))
biomes = ast.literal_eval(grab(r"const bio=(.*);"))
phases = re.findall(r'<option value="[1-6]">(\d+)–([^<]+)</option>', page)

assert len(core) == 75 and len(phases) == 6
assert len(plans) == 6 and sum(len(p["n"]) - 1 for p in plans.values()) == 194
assert len(biomes) == 8


def prior(links, index, count):
    assert all(0 <= u <= count and 0 <= v <= count and u != v for u, v in links)
    return sorted(j for pair in links if index in pair for j in pair if j < index)


def node(key, number, n, prev, danger, condition, options):
    assert prev and n[2] and n[3] and n[6]
    route = "От старта" if 0 in prev else "Через № " + " или № ".join(map(str, prev))
    heading = f'{number:02} · {escape(n[2])}'
    warning = ' <span class="risk"> · Риск HC</span>' if danger else ""
    detail = " · ".join(filter(None, (escape(n[3]), route, escape(condition))))
    choices = ""
    if options:
        choices = ('<p class="choices">Для HC — <b>' + escape(options[0]) + "</b>. "
                   + "Другие варианты — " + " / ".join(map(escape, options[1:])) + ".</p>")
    return (f'<div class="node" id="{key}-{number}"><h4>{heading}{warning}</h4>'
            f'<small>{detail}</small><p>{escape(n[6])}</p>{choices}</div>')


style = """
<style>
*{box-sizing:border-box}html{color-scheme:dark;scroll-padding-top:18px}
body{margin:0;background:#10191a;color:#f1f2e9;font:17px/1.55 'Segoe UI',sans-serif;overflow-wrap:anywhere}
main{max-width:815px;margin:auto;padding:clamp(14px,4vw,34px)}
h1,h2{font:normal clamp(30px,5vw,42px)/1.2 Georgia,serif;color:#f6d592}
h2{border-top:2px solid #46615b;padding-top:24px;font-size:30px;margin-top:36px}
h3{color:#99d8cc;font-size:20px;margin:1.5em 0 .3em}
h4,p{margin:0}p{margin:.4em 0}small,.muted,footer{color:#c1d0cf;font-size:15px}
article,.node,.birth{padding:14px 0;border-bottom:1px solid #304546;break-inside:avoid}
.gJourney div{padding:5px 0}.gJourney b{display:inline-block;min-width:32px}
article h3{margin:0}a{color:#8ce1cf;text-underline-offset:4px}nav{display:flex;flex-wrap:wrap;gap:8px 16px;margin:18px 0}
.k,b,.choices b{color:#f6d592}.k,.choices{font-size:15px}.risk{color:#ffad90;font-size:15px}
.callout,header{padding:16px;border-left:3px solid #dbb67a;background:#192929}header h1{margin:.3em 0}
:target{background:#253938}.master small{display:block}.sources li,.master li{margin-bottom:12px}
@media print{body,body *{color:black!important;background:white!important}nav,.back{display:none}h2,h3{break-after:avoid}}
</style>
"""
out = [
    between("<!doctype html>", "<style>")
    .replace("Атлас PoE 2 · Hardcore", "Атлас PoE 2 · Все узлы Hardcore")
    .replace("script-src 'unsafe-inline'", "script-src 'none'"),
    style, '</head><body><main id="top">',
    '<header><div class="k">PATH OF EXILE 2 · HARDCORE · 1.0.1</div>'
    '<h1>Атлас по шагам</h1><p>75 основных талантов и 194 узла механик. '
    'Порядок рассчитан на осторожное прохождение карт.</p>'
    '<a href="index.html">Открыть интерактивную схему →</a></header>',
    between("<nav>", '<a class="reader"') + "</nav>",
    between('<section><article><div class="k">Первое', '<h2 id="path">'),
    '<h2 id="path">Основное дерево · 75 талантов</h2>',
    '<p>Номера задают рекомендуемый порядок. Если путь закрыт, оставь очко до выполнения условия '
    'или выбери доступную ветку. На узлах с выбором эффект можно изменить. '
    'Пять бесплатных узлов уникальных карт здесь не учитываются.</p>',
]
stages = {int(start): f"{start}–{name}" for start, name in phases}
out.append("<nav>" + "".join(f'<a href="#stage-{i}">{name}</a>' for i, name in stages.items()) + "</nav>")
for i, n in enumerate(core, 1):
    if i in stages:
        out.append(f'<h3 id="stage-{i}">{stages[i]}</h3>')
    prev = n[5] or [0]
    assert set(prev).issubset(prior(edges, i, len(core))), i
    condition = "" if n[4] == "start" else gates[n[4]]
    if n[7]:
        condition = " · ".join(filter(None, (condition, "Выбор эффекта")))
    out.append(node("core", i, n, prev, i in risk, condition, []))

out += [
    '<h2 id="mechanics">Деревья механик</h2>',
    '<p>У каждой механики отдельные очки и нумерация. Стартовый узел обозначен звездой на схеме. '
    'Сначала проверь условия открытия нужной ветки.</p>',
    "<nav>" + "".join(f'<a href="#{k}">{p["label"]}</a>' for k, p in plans.items()) + "</nav>",
]
for key, p in plans.items():
    size = len(p["n"]) - 1
    out += [
        f'<h3 id="{key}">{p["label"]} · {p["en"]} · {size}</h3>',
        f'<p class="k">{p["hub"]}</p>',
        '<p>За каждого босса цепочки дают по 6 очков. Medved и Vorana доступны с T11, Uhtred и Olroth с T14.</p>'
        if key == "expedition" else
        '<p>Проходи карты вокруг этой точки. За победу над верховным боссом механики владелец области также получает 3 очка.</p>',
        f'<p>{escape(p["start"])}</p><p class="callout">{escape(p["safety"])}</p>',
    ]
    for i, n in enumerate(p["n"][1:], 1):
        cond = p["gates"][n[5]] if n[5] >= 0 else ""
        out.append(node(key, i, n, prior(p["edges"], i, size), n[4] == 2, cond, n[7]))
    out.append('<nav class="back"><a href="#mechanics">Все механики ↑</a><a href="#top">К началу ↑</a></nav>')

out.append(between('<div id="genesis">', '<div id="gBudget"'))
out.append(between('<h3>Валюта · Lavish Wombgift</h3>', '<div id="gPlanner"')
           .replace('Звезда обозначает утробу. На схеме показаны только нужные узлы.',
                    'Для каждого шага указан номер уже взятого узла, от которого к нему можно пройти.'))
assert set(wombs) == {"cat", "div", "ex"}
for key, path in wombs.items():
    assert len(path["nodes"]) == 15
    coords = [path["root"]]
    out.append(f'<h3 id="genesis-{key}">{escape(path["title"])}</h3><p>{escape(path["summary"])}</p>')
    for number, (prev, x, y, ru, en, tip) in enumerate(path["nodes"], 1):
        assert 0 <= prev < number and ru and en and tip
        assert 25 < x < 535 and 25 < y < path["h"] - 25
        assert all((x - a)**2 + (y - b)**2 > 50**2 for a, b in coords)
        coords.append([x, y])
        route = "От утробы" if prev == 0 else f"От № {prev}"
        out.append(f'<div class="birth" id="genesis-{key}-{number}">'
                   f'<h4>{number:02} · {escape(ru)}</h4><small>{escape(en)} · {route}</small>'
                   f'<p>{escape(tip)}</p></div>')
    out.append('<nav><a href="#genesis">К началу Дерева зарождения ↑</a></nav>')
assert wombs["cat"]["nodes"][5][4] == "Complete Refinement"
assert wombs["div"]["nodes"][9][4] == "Nurture Divinity"
assert wombs["ex"]["nodes"][7][4] == "Riches Beget Riches"
out.append(between('<p><b>Как читать Surpassing Chance.', '<h2 id="biomes">'))
out.append('<h2 id="biomes">Биомы</h2>')
for title, tip, nums in biomes:
    links = " · ".join(f'<a href="#core-{i}">№ {i}</a>' for i in nums)
    out.append(f'<article><h3>{title}</h3><p>{tip}</p>' +
               (links or '<a href="#expedition-22">Экспедиция · № 22</a>') + '</article>')
out += [between('<h2 id="masters">', "<footer>"),
        '<footer>Атлас PoE 2 · 1.0.1 · <a href="#top">К началу ↑</a> · '
        '<a href="index.html">Интерактивная схема</a></footer></main></body></html>']
text = "\n".join(out) + "\n"

for view in (page, text):
    main = view.split("<script>")[0]
    ids = re.findall(r' id="([^"]+)"', main)
    assert len(ids) == len(set(ids))
    # Mechanic names are routed by fromHash on the interactive page only.
    anchors = set(ids)
    if view is page:
        assert "function fromHash()" in view
        anchors.update(plans)
    assert set(re.findall(r'href="#([^"]+)"', main)) <= anchors
    assert not re.search(r'file:|[A-Za-z]:[\\/]+Users|[a-zA-Z0-9_]+#\d{4}\b|<script\s+src=', view, re.I)
assert text.count('class="node"') == 269 and "<script" not in text
assert text.count('class="birth"') == 45 and 'id="gPlanner"' not in text
if sys.argv[1:] == ["--write"]:
    reader.write_text(text, encoding="utf-8", newline="\n")
assert reader.read_text(encoding="utf-8") == text, "Regenerate with python check.py --write"
print("75 main nodes, 194 mechanic nodes, 45 Genesis steps, 8 biomes and all internal links verified.")
