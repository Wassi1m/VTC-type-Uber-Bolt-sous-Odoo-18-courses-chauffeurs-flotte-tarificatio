#!/usr/bin/env python3
"""Extraits de code colorés (Pygments) tirés des vrais fichiers du projet."""
import html
import os
import textwrap

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, "..", ".."))
MOD = "odoo/addons/vtc_management/"
OUT = os.path.join(HERE, "snippets")
os.makedirs(OUT, exist_ok=True)
FMT = HtmlFormatter(noclasses=True, nowrap=True, style="friendly")


def snip(name, path, start, end, lang="python"):
    """Extrait allant de la ligne contenant `start` à la première ligne suivante contenant `end` (incluses)."""
    lines = open(os.path.join(PROJECT, path), encoding="utf-8").read().split("\n")
    first = next(i for i, l in enumerate(lines, 1) if start in l)
    last = next(i for i, l in enumerate(lines, 1) if i >= first and end in l)
    code = textwrap.dedent("\n".join(lines[first - 1:last]))
    hl = highlight(code, get_lexer_by_name(lang, stripnl=False), FMT).rstrip("\n").split("\n")
    w = len(str(last))
    body = "\n".join(f'<span style="color:#9aa0a6">{str(first + i).rjust(w)}</span>  {l}' for i, l in enumerate(hl))
    short = path.replace(MOD, "")
    head = f'<div style="font:8pt DejaVu Sans Mono;color:#555;margin-bottom:2pt">{html.escape(short)} — lignes {first} à {last}</div>'
    with open(os.path.join(OUT, name + ".html"), "w", encoding="utf-8") as f:
        longest = max(len(l) for l in code.split("\n")) + w + 2
        size = max(6.4, min(7.9, round(440 / (longest * 0.602), 2)))
        f.write(f'{head}<pre style="font-size:{size}pt">{body}</pre>')


snip("compose", "docker-compose.yml", "services:", "./odoo/addons", "yaml")
snip("fare", MOD + "models/category.py", "def compute_fare", "return round(price, 3)")
snip("discount", MOD + "models/ride.py", "# Le prix ne dépend volontairement", "return (amount, label) if amount")
snip("dispatch", MOD + "models/ride.py", "def _find_best_vehicle", "return candidates.sorted")
snip("cron", MOD + "models/ride.py", "def _cron_dispatch_scheduled", "non affectée")
snip("single", MOD + "models/ride.py", "@api.constrains('driver_id', 'state')", "a déjà une course en cours")
snip("trip", MOD + "models/zone.py", "def _estimate_trip", "return round(distance, 1)")
snip("payout", MOD + "models/payout.py", "@api.depends('ride_ids.price'", "p.net_amount = round")
snip("amounts", MOD + "models/ride.py", "@api.depends('price', 'commission_rate', 'payment_method')", "r.driver_balance = ")
snip("security", MOD + "security/vtc_security.xml", '<record id="group_vtc_operator"', 'base.user_admin', "xml")
snip("test_night", MOD + "tests/test_vtc_features.py", "def test_50_booking", "assertAlmostEqual(ride.price")
snip("owl", MOD + "static/src/dashboard/dashboard.js", "async load()", "this.state.data = data;", "javascript")
print("extraits générés :", len(os.listdir(OUT)))
