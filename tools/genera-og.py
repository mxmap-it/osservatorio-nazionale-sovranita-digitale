#!/usr/bin/env python3
"""Anteprime social (og:image) una per lingua, con i numeri veri di data/kpi.json (ticket #15).

    python3 tools/genera-og.py            # scrive static/brand/og-it.png e og-en.png
    python3 tools/genera-og.py --tieni-html

Disegna una pagina HTML 1200x630 e la fotografa con Chrome headless (serve `google-chrome`
o `chromium`; il font Titillium Web arriva da Google Fonts). Il quadrato 10x10 è il dato:
ogni cella è l'1% degli enti, arrotondato col metodo dei resti più grandi perché la somma
faccia 100. Rigenerare quando i KPI cambiano in modo visibile (la percentuale intera).
"""
from __future__ import annotations

import argparse, html, json, math, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "static" / "brand"
BG, BG2, INK, MUTED, RULE = "#0A2342", "#0D3366", "#F2F6FB", "#A9BCD6", "#2A4A75"
# Validati con il validatore di palette (dark, superficie BG, tutte le coppie): CVD ΔE ≥ 11.
COL = {"extra_eu": "#CF7F26", "eu_non_it": "#5B8DEF", "it": "#1E9E8A", "unknown": "#4D6280"}
ORDINE = ["extra_eu", "eu_non_it", "it", "unknown"]

TESTI = {
    "it": {
        "kicker": "Osservatorio Nazionale Sovranità Digitale",
        "titolo": "Sovranità digitale della PA: la posta elettronica",
        "big": "degli enti pubblici affida la posta elettronica a fornitori sotto giurisdizione extra-UE",
        "etichette": {"extra_eu": "extra-UE", "eu_non_it": "UE non italiani", "it": "italiani",
                      "unknown": "non determinabile"},
        "griglia": "ogni quadrato = 1% di {n} enti",
        "piede": "Dati aperti MxMap.it · CC BY-SA 4.0",
        "num": lambda x: f"{x:,.0f}".replace(",", "."),
        "pct": lambda x: f"{x:.1f}".replace(".", ",") + "%",
    },
    "en": {
        "kicker": "National Digital Sovereignty Observatory",
        "titolo": "Digital sovereignty in Italy’s public sector: email",
        "big": "of Italian public bodies entrust their email to providers under non-EU jurisdiction",
        "etichette": {"extra_eu": "non-EU", "eu_non_it": "EU, non-Italian", "it": "Italian",
                      "unknown": "undetermined"},
        "griglia": "each square = 1% of {n} bodies",
        "piede": "Open data by MxMap.it · CC BY-SA 4.0",
        "num": lambda x: f"{x:,.0f}",
        "pct": lambda x: f"{x:.1f}%",
    },
}

LOGO = """<svg width="76" height="64" viewBox="0 0 76 64"><g transform="translate(4,0)">
<circle cx="34" cy="40" r="5" fill="#fff"/>
<path d="M21 40 A13 13 0 0 0 47 40" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round"/>
<path d="M13 40 A21 21 0 0 0 55 40" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" opacity=".65"/>
<path d="M5 40 A29 29 0 0 0 63 40" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" opacity=".4"/>
<rect x="20" y="52" width="9" height="3" fill="#46D08A"/><rect x="29.5" y="52" width="9" height="3" fill="#fff"/>
<rect x="39" y="52" width="9" height="3" fill="#FF6B74"/></g></svg>"""


def celle(sov: dict) -> list[str]:
    """100 celle, resti più grandi; a parità vince la categoria più piccola, così resta visibile."""
    base = {k: math.floor(sov[k]["pct"]) for k in ORDINE}
    resto = 100 - sum(base.values())
    for k in sorted(ORDINE, key=lambda k: (-(sov[k]["pct"] - base[k]), sov[k]["pct"]))[:resto]:
        base[k] += 1
    return [k for k in ORDINE for _ in range(base[k])]


def intero(s: str) -> str:
    """I termini col trattino non vanno a capo a metà."""
    for w in ("non-EU", "extra-UE"):
        s = s.replace(w, f'<span style="white-space:nowrap">{w}</span>')
    return s


def pagina(lang: str, kpi: dict) -> str:
    t, e = TESTI[lang], html.escape
    sov = kpi["sovereignty"]
    n = t["num"](kpi["totals"]["n_entities"])
    big = round(sov["extra_eu"]["pct"])
    quadri = "".join(f'<i style="background:{COL[k]}"></i>' for k in celle(sov))
    leg = "".join(
        f'<li><b style="background:{COL[k]}"></b><span class="v">{t["pct"](sov[k]["pct"])}</span> {e(t["etichette"][k])}</li>'
        for k in ORDINE)
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Titillium+Web:wght@400;600;700&display=block" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1200px;height:630px;overflow:hidden}}
body{{background:radial-gradient(1200px 700px at 0% 0%,{BG2},{BG});color:{INK};font-family:'Titillium Web',sans-serif;position:relative}}
.top{{position:absolute;left:64px;top:44px;display:flex;align-items:center;gap:14px}}
.kick{{font-size:23px;font-weight:700;letter-spacing:.02em}}
h1{{position:absolute;left:64px;top:122px;width:1080px;font-size:50px;line-height:1.08;font-weight:700}}
.l{{position:absolute;left:64px;top:268px;width:560px}}
.big{{font-size:150px;line-height:.9;font-weight:700;color:{COL["extra_eu"]};letter-spacing:-.02em}}
.big small{{font-size:80px}}
.sub{{margin-top:14px;font-size:27px;line-height:1.25;color:{INK}}}
.g{{position:absolute;left:700px;top:250px;display:grid;grid-template-columns:repeat(10,22px);gap:4px}}
.g i{{display:block;width:22px;height:22px;border-radius:3px}}
.cap{{position:absolute;left:700px;top:512px;font-size:17px;color:{MUTED}}}
ul{{position:absolute;left:968px;top:248px;list-style:none;font-size:19px;line-height:1.2;color:{MUTED}}}
li{{margin-bottom:22px;display:flex;flex-direction:column;padding-left:24px;position:relative}}
li b{{position:absolute;left:0;top:6px;width:14px;height:14px;border-radius:3px}}
li .v{{font-size:26px;font-weight:700;color:{INK}}}
.foot{{position:absolute;left:64px;right:64px;bottom:34px;border-top:1px solid {RULE};padding-top:14px;display:flex;justify-content:space-between;font-size:20px;color:{MUTED}}}
.foot strong{{color:{INK};font-size:24px}}
</style></head><body>
<div class="top">{LOGO}<div class="kick">{e(t["kicker"])}</div></div>
<h1>{e(t["titolo"])}</h1>
<div class="l"><div class="big">{big}<small>%</small></div><div class="sub">{intero(e(t["big"]))}</div></div>
<div class="g">{quadri}</div>
<div class="cap">{e(t["griglia"].format(n=n))}</div>
<ul>{leg}</ul>
<div class="foot"><span>{e(t["piede"])}</span><strong>osservatorio.mxmap.it</strong></div>
</body></html>"""


def chrome() -> str:
    for c in ("google-chrome", "chromium", "chromium-browser"):
        if shutil.which(c):
            return c
    sys.exit("serve google-chrome o chromium")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tieni-html", action="store_true")
    ap.add_argument("--titolo-it", help="prova un titolo alternativo (non tocca TESTI)")
    ap.add_argument("--titolo-en")
    ap.add_argument("--dest", type=Path, default=OUT, help="cartella di uscita (default static/brand)")
    a = ap.parse_args()
    if a.titolo_it:
        TESTI["it"]["titolo"] = a.titolo_it
    if a.titolo_en:
        TESTI["en"]["titolo"] = a.titolo_en
    kpi = json.loads((ROOT / "data" / "kpi.json").read_text("utf-8"))
    if kpi.get("placeholder"):
        sys.exit("data/kpi.json è il seed con placeholder: scarica prima il kpi.json reale")
    with tempfile.TemporaryDirectory() as tmp:
        for lang in TESTI:
            src = Path(tmp) / f"og-{lang}.html"
            src.write_text(pagina(lang, kpi), "utf-8")
            png = Path(tmp) / f"og-{lang}.png"
            subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--force-device-scale-factor=1", "--window-size=1200,630",
                            "--virtual-time-budget=8000", f"--screenshot={png}", src.as_uri()],
                           check=True, capture_output=True)
            dest = a.dest / f"og-{lang}.png"
            # palette a 256 colori: tiene il file sotto i 300 KB senza sbavature sul testo
            subprocess.run(["convert", str(png), "-strip", "-colors", "256", f"PNG8:{dest}"], check=True)
            print(f"{dest}  {dest.stat().st_size // 1024} KB")
            if a.tieni_html:
                shutil.copy(src, OUT.parent.parent / f"og-{lang}.html")


if __name__ == "__main__":
    main()
