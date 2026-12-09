"""Build the LinkedIn carousel: 10 square slides (1080x1080) as .dc.html artboards.

Usage: python carousel/build_carousel.py [output_dir]   (default: carousel/export)
Slide text is in French, for the intended audience.
"""
import json
import os
import sys
from datetime import datetime, timezone

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "export")
OUT = os.path.join(ROOT, "project")
os.makedirs(OUT, exist_ok=True)

PAPER, INK, MUTE, LINE = "#F3F4F0", "#111311", "#585C56", "#C9CCC4"
DISPLAY = "'Archivo', 'Arial Narrow', system-ui, sans-serif"
MONO = "'JetBrains Mono', ui-monospace, 'Cascadia Mono', Consolas, monospace"
N = 10
FONTS = ("https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..900"
         "&family=JetBrains+Mono:wght@400;600&display=swap")


def mono(size=20, color=MUTE, extra=""):
    return (f"font-family: {MONO}; font-size: {size}px; letter-spacing: 0.06em; "
            f"text-transform: uppercase; color: {color}; {extra}")


def page(i, title, body, source):
    head = (f'<div style="display: flex; justify-content: space-between; align-items: center; '
            f'padding-bottom: 18px; border-bottom: 3px solid {INK}; {mono(20)}">'
            f'<span>Jets privés · semaine du 22 au 28 nov. 2026</span>'
            f'<span style="color: {INK}; font-weight: 600">{i:02d} / {N:02d}</span></div>')
    foot = (f'<div style="padding-top: 16px; border-top: 1px solid {LINE}; font-family: {MONO}; '
            f'font-size: 17px; line-height: 1.45; color: {MUTE}">{source}</div>')
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="{FONTS}">
<style>
body{{margin:0}}
a{{color:{INK}}}a:hover{{color:{MUTE}}}
</style>
</helmet>
<div style="width: 1080px; height: 1080px; box-sizing: border-box; padding: 60px 72px 52px; background: {PAPER}; color: {INK}; font-family: {DISPLAY}; display: flex; flex-direction: column; gap: 36px">
{head}
<div style="flex-grow: 1; display: flex; flex-direction: column; justify-content: center; gap: 36px; min-height: 0">
{body}
</div>
{foot}
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"accent":{{"editor":"color","default":"#FFC928","options":["#FFC928","#FF8A3D","#9AE6B4","#8EC5FF"]}},"$preview":{{"width":1080,"height":1080}}}}'>
class Component extends DCLogic {{
renderVals() {{
return {{ accent: this.props.accent ?? '#FFC928' }};
}}
}}
</script>
</body>
</html>
"""


def h1(text, size=64, extra=""):
    return (f'<h1 style="margin: 0; font-size: {size}px; line-height: 1.04; font-weight: 800; '
            f'font-stretch: 88%; letter-spacing: -0.02em; text-wrap: balance; {extra}">{text}</h1>')


def p(text, size=30, color=INK, extra=""):
    return (f'<p style="margin: 0; font-size: {size}px; line-height: 1.35; color: {color}; '
            f'text-wrap: pretty; max-width: 900px; {extra}">{text}</p>')


def strip(cells, first_accent=True):
    """Flight strip: cells separated by rules, the first one on the accent colour."""
    out = []
    for k, (label, value) in enumerate(cells):
        bg = "background: {{accent}};" if (k == 0 and first_accent) else ""
        sep = "" if k == 0 else f"border-left: 2px solid {INK};"
        out.append(
            f'<div style="{bg} {sep} padding: 14px 20px; display: flex; flex-direction: column; gap: 6px; flex-grow: 1">'
            f'<span style="{mono(16, INK if k == 0 and first_accent else MUTE)}">{label}</span>'
            f'<span style="font-family: {MONO}; font-size: 30px; font-weight: 600">{value}</span></div>')
    return f'<div style="display: flex; border: 2px solid {INK}; background: #FFFFFF">{"".join(out)}</div>'


slides = []

# 1. Hook
slides.append(("Couverture ×13", f"""
<div style="{mono(22, INK)}">23 aéroports · 27 480 vols suivis par leur transpondeur</div>
<div style="display: flex; align-items: flex-end; gap: 40px">
<div style="background: {{{{accent}}}}; border: 3px solid {INK}; padding: 0 32px 4px; font-size: 260px; line-height: 1; font-weight: 900; font-stretch: 112%; letter-spacing: -0.05em">×13</div>
<div style="{mono(20, MUTE)} padding-bottom: 28px; line-height: 1.6">CO₂ par passager<br>jet privé<br>vs avion de ligne</div>
</div>
{h1("Un passager de jet privé émet 13 fois plus de CO₂ qu’un passager d’avion de ligne.", 60)}
{p("930 kg contre 69 kg par passager, en médiane, sur les vols de 300 à 1 500 km.", 30, MUTE)}
""", "Selon le nombre de passagers retenu pour le jet (de 4,7 à 1) : de ×9 à ×32. Données : OpenSky Network. Méthode : slide 9."))

# 2. Record flight
slides.append(("Le vol record", f"""
{strip([("Départ", "EGGW"), ("Arrivée", "WSSL"), ("Avion", "GL7T"), ("Distance", "10 853 km")])}
{p("Londres-Luton → Singapour, en Bombardier Global 7500, le 23 novembre.", 30)}
<div style="display: flex; align-items: baseline; gap: 28px; flex-wrap: wrap">
<span style="font-size: 230px; line-height: 0.9; font-weight: 900; font-stretch: 100%; letter-spacing: -0.05em">2,9 ans</span>
<span style="{mono(24, MUTE)}">1 056 jours</span>
</div>
{h1("d’empreinte carbone d’un Français moyen, pour chaque passager de ce seul vol.", 52)}
""", "65,7 t de CO₂ pour l’avion, 2,77 passagers par vol privé en moyenne (T&amp;E). Empreinte d’un Français : 8,2 t CO₂e par an (SDES, 2024)."))

# 3. Empty legs
squares = "".join(
    '<div style="width: 76px; height: 76px; box-sizing: border-box; '
    + (f"background: {INK};" if k < 6 else f"border: 3px dashed {INK}; background: #FFFFFF;")
    + '"></div>' for k in range(10))
slides.append(("Vols à vide", f"""
<div style="display: flex; align-items: baseline; gap: 28px">
<span style="background: {{{{accent}}}}; border: 3px solid {INK}; padding: 0 24px; font-size: 200px; line-height: 1; font-weight: 900; letter-spacing: -0.05em">41 %</span>
</div>
{h1("des vols de jets privés se font à vide.", 72)}
<div style="display: flex; flex-direction: column; gap: 14px">
<div style="display: flex; gap: 16px">{squares}</div>
<div style="display: flex; gap: 36px; align-items: center; {mono(18, MUTE)}"><span style="display: flex; align-items: center; gap: 10px"><span style="width: 18px; height: 18px; background: {INK}"></span>avec passagers : 4,7 en moyenne</span><span style="display: flex; align-items: center; gap: 10px"><span style="width: 18px; height: 18px; box-sizing: border-box; border: 2px dashed {INK}; background: #FFFFFF"></span>à vide</span></div>
</div>
{p("L’avion part chercher son client ou rentre à sa base. Ce CO₂ fait partie du voyage : nous l’avons réparti sur les passagers transportés, soit 2,77 par vol.", 30)}
""", "Source : Transport &amp; Environment, « Private jets » (2021, mis à jour en 2024), p. 12, d’après une étude du secteur."))

# 4. Paris -> London
rows = [("Jet privé", 693, True), ("Avion de ligne", 34, False), ("Voiture", 30, False),
        ("Car", 17, False), ("Eurostar", 2, False)]
bars = []
for name, kg, jet in rows:
    w = max(4, round(kg / 693 * 560))
    fill = "background: {{accent}}; border: 2px solid " + INK + ";" if jet else f"background: {INK};"
    bars.append(
        f'<div style="display: grid; grid-template-columns: 230px 580px 110px; align-items: center; gap: 8px">'
        f'<span style="{mono(20, INK)}">{name}</span>'
        f'<div style="height: 44px; display: flex; align-items: center"><div style="width: {w}px; height: 44px; box-sizing: border-box; {fill}"></div></div>'
        f'<span style="font-family: {MONO}; font-size: 28px; font-weight: 600; text-align: right">{kg} kg</span></div>')
slides.append(("Paris-Londres", f"""
<div style="display: flex; flex-direction: column; gap: 10px">
{h1("Paris → Londres", 88)}
<div style="{mono(20)}">CO₂ par personne, aller simple</div>
</div>
<div style="display: flex; flex-direction: column; gap: 18px">{"".join(bars)}</div>
{h1("Près de 350 fois plus en jet qu’en Eurostar, pour 55 min de vol contre 2 h 16 de train.", 44)}
""", "Voiture : 2,2 personnes à bord, la moyenne des longs trajets (ADEME). Train, car, voiture : chiffres ADEME et Eurostar. Avion et jet : nos calculs sur 217 et 84 vols réels Paris-Londres."))

# 5. Scale
def stat(value, label):
    return (f'<div style="display: flex; flex-direction: column; gap: 12px; padding: 24px; border-top: 3px solid {INK}">'
            f'<span style="font-size: 56px; line-height: 1; font-weight: 900; letter-spacing: -0.03em">{value}</span>'
            f'<span style="font-size: 24px; line-height: 1.3">{label}</span></div>')
slides.append(("L'ampleur", f"""
<div style="display: flex; align-items: flex-end; gap: 32px; flex-wrap: wrap">
<span style="background: {{{{accent}}}}; border: 3px solid {INK}; padding: 0 24px; font-size: 220px; line-height: 1; font-weight: 900; letter-spacing: -0.05em">1 898</span>
</div>
{h1("vols de jets privés en une semaine, au départ de 23 aéroports.", 60)}
<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px">
{stat("275", "font moins de 300 km")}
{stat("143", "font un trajet faisable en train en moins de 3 h")}
{stat("8 970 t", "de CO₂, l’empreinte annuelle de 1 094 Français")}
</div>
""", "Chiffre minimum : seuls les départs des 23 aéroports suivis sont comptés, et certains jets masquent leur identité."))

# 6. For the sceptics: price, duration and CO2 of each mode
trows = [("Eurostar", "dès 47 €", "2 h 16", "2 kg", False),
         ("Car", "dès 37 €", "8 h 15", "17 kg", False),
         ("Voiture", "≈ 55 €", "≈ 6 h", "30 kg", False),
         ("Avion de ligne", "69 à 198 €", "1 h 19 + aéroport", "34 kg", False),
         ("Jet privé", "5 000 à 9 000 €*", "55 min", "693 kg", True)]
cell = "padding: 16px 14px; border-bottom: 1px solid " + LINE + ";"
trs = "".join(
    f'<tr style="{"background: {{accent}};" if jet else ""}">'
    f'<td style="{cell} {mono(19, INK)}">{m}</td><td style="{cell} font-size: 26px">{pr}</td>'
    f'<td style="{cell} font-size: 26px">{du}</td><td style="{cell} font-family: {MONO}; font-size: 26px; font-weight: 600; text-align: right">{co}</td></tr>'
    for m, pr, du, co, jet in trows)
th = f"padding: 0 14px 12px; text-align: left; border-bottom: 3px solid {INK}; {mono(16)}"
slides.append(("Pour les réticents", f"""
<div style="display: flex; flex-direction: column; gap: 12px">
<div style="{mono(20)}">Pour les réticents</div>
{h1("Paris → Londres : prix, durée et CO₂ de chaque option.", 56)}
</div>
<table style="width: 100%; border-collapse: collapse">
<thead><tr><th style="{th}">Mode</th><th style="{th}">Prix, aller simple</th><th style="{th}">Durée</th><th style="{th} text-align: right">CO₂ / pers.</th></tr></thead>
<tbody>{trs}</tbody>
</table>
{p("Le train est 17 fois plus sobre que l’avion, pour un prix proche. Le jet émet 350 fois plus que le train, et son prix est souvent réglé par une entreprise, pas par le passager.", 28)}
""", "* Prix de l’avion entier (jet léger), estimations de courtiers. Voiture : essence et tunnel partagés à 2,2 personnes. Train, car, voiture : remplissage moyen réel. Prix relevés en déc. 2026."))

# 7. Airports
airports = [("Paris-Le Bourget", 317), ("Genève", 248), ("Farnborough", 196), ("Madrid", 191),
            ("Milan-Linate", 180), ("Nice", 176), ("Londres-Luton", 156), ("Amsterdam", 110)]
arows = "".join(
    f'<div style="display: grid; grid-template-columns: 280px 560px 72px; align-items: center; gap: 12px">'
    f'<span style="{mono(19, INK)}">{a}</span>'
    f'<div style="height: 34px; display: flex; align-items: center"><div style="width: {round(v / 317 * 560)}px; height: 34px; box-sizing: border-box; '
    + ("background: {{accent}}; border: 2px solid " + INK + ";" if k == 0 else f"background: {INK};")
    + f'"></div></div><span style="font-family: {MONO}; font-size: 26px; font-weight: 600; text-align: right">{v}</span></div>'
    for k, (a, v) in enumerate(airports))
slides.append(("Aéroports", f"""
<div style="display: flex; flex-direction: column; gap: 12px">
{h1("Le Bourget en tête : 45 jets privés par jour.", 64)}
<div style="{mono(20)}">Départs de jets privés en 7 jours, par aéroport</div>
</div>
<div style="display: flex; flex-direction: column; gap: 14px">{arows}</div>
""", "OpenSky Network, 22 au 28 nov. 2026. Les 8 premiers des 23 aéroports suivis."))

# 8. Short airline flights
slides.append(("Vols courts", f"""
<div style="{mono(20)}">Et les vols courts en avion de ligne ?</div>
<span style="font-size: 220px; line-height: 0.9; font-weight: 900; letter-spacing: -0.05em">0,6 %</span>
{h1("984 vols de ligne auraient pu laisser la place à un train de moins de 3 h. Ils pèsent 0,6 % du CO₂ des vols commerciaux suivis.", 46)}
{p("Ce sont souvent des correspondances vers le long-courrier. En France, la loi Climat interdit déjà les vols intérieurs quand le train fait le trajet en moins de 2 h 30.", 30, MUTE)}
""", "Trajets avec train direct de moins de 3 h : durées SNCF Connect, Eurostar, TGV Lyria, Renfe. Loi Climat et résilience, article 145."))

# 9. Method
def mrow(label, text):
    return (f'<div style="display: grid; grid-template-columns: 200px minmax(0, 1fr); gap: 24px; padding: 18px 0; border-top: 1px solid {LINE}">'
            f'<span style="{mono(19, INK)} font-weight: 600; padding-top: 4px">{label}</span>'
            f'<span style="font-size: 26px; line-height: 1.35">{text}</span></div>')
slides.append(("Méthode", f"""
{h1("Comment on a calculé", 64)}
<div style="display: flex; flex-direction: column">
{mrow("Vols", "34 271 départs captés par OpenSky Network, 27 480 analysés.")}
{mrow("Carburant", "OpenAP pour les avions de ligne, vérifié sur 114 valeurs publiées : 41 types, tous à moins de 15 % d’écart. Moyennes Conklin &amp; de Decker pour les jets privés.")}
{mrow("CO₂", "3,16 kg par kg de kérosène brûlé. Combustion seule, sans les traînées.")}
{mrow("Passagers", "Avion de ligne rempli à 82 %. Jet privé : 2,77 passagers par vol, vols à vide compris (T&amp;E).")}
{mrow("Exclus", "Vols d’État et militaires, avions légers, escales non vues. Le cargo est compté à part.")}
</div>
""", "Code, données et journal de méthode complet : voir le lien en dernière slide."))

# 10. Limits + call to action
slides.append(("Limites", f"""
{h1("Ce que ces chiffres ne disent pas", 64)}
<div style="display: flex; flex-direction: column; gap: 18px">
{p("Une semaine et 23 aéroports : un échantillon, pas tout le trafic européen.", 30)}
{p("Les passagers ne sont jamais observés : ce sont des moyennes publiées.", 30)}
{p("Les traînées de condensation ne sont pas comptées : l’effet réel de l’avion sur le climat est plus élevé.", 30)}
</div>
<div style="display: flex; flex-direction: column; gap: 10px; padding: 28px 32px; border: 3px solid {INK}; background: {{{{accent}}}}">
<span style="{mono(18, INK)}">Méthode, code et données</span>
<span style="font-size: 36px; font-weight: 800">github.com/nRebyffe/jets-prives-co2</span>
</div>
""", "Noah Rebyffé · projet personnel, données ouvertes OpenSky."))

files = []
for i, (title, body, source) in enumerate(slides, 1):
    name = "Main.dc.html" if i == 1 else f"S{i:02d}.dc.html"
    html = page(i, title, body.replace("{{{{accent}}}}", "{{accent}}"), source)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(html)
    files.append((name, title))

boards, order = {}, []
for k, (name, title) in enumerate(files):
    row, col = divmod(k, 5)
    boards[name] = {"x": col * (1080 + 80), "y": row * (1080 + 120), "w": 1080, "h": 1080,
                    "title": f"{k + 1:02d} · {title}"}
    order.append(name)
canvas = {
    "v": 3,
    "createdOnFiles": {"v": 1, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")},
    "title": "Jets privés, une semaine",
    "launch": {"view": "canvas"},
    "pages": [],
    "boards": boards,
    "order": order,
    "notes": {"t": {"x": 0, "y": -300, "text": "Carrousel LinkedIn · 10 slides 1080×1080", "kind": "title1", "maxW": 5720}},
    "designSystems": [],
}
with open(os.path.join(OUT, "canvas.json"), "w", encoding="utf-8") as f:
    json.dump(canvas, f, ensure_ascii=False, indent=1)
print("\n".join(n for n, _ in files))
