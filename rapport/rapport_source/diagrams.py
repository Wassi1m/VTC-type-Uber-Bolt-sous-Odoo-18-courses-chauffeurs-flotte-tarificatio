#!/usr/bin/env python3
"""Génère les diagrammes et les courbes SVG du rapport VTC Odoo."""
import os
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")
os.makedirs(OUT, exist_ok=True)

FONT = "Liberation Sans, DejaVu Sans, sans-serif"
INK, MUTE, LINE = "#16181d", "#5b5f66", "#BDBAB0"
HL_FILL, HL_STROKE = "#E7F0FB", "#2F74D0"
NAVY = "#1F3864"


class SVG:
    def __init__(self, w, h, title=None):
        self.w, self.h, self.el = w, h, []
        if title:
            self.text(24, 34, title, 19, bold=True, anchor="start")

    def add(self, s):
        self.el.append(s)

    def text(self, x, y, s, size=14, bold=False, color=INK, anchor="middle", italic=False):
        fw = "bold" if bold else "normal"
        fs = "italic" if italic else "normal"
        self.add(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{fw}" '
                 f'font-style="{fs}" fill="{color}" text-anchor="{anchor}">{escape(s)}</text>')

    def box(self, x, y, w, h, title, sub=None, hl=False, fill="#fff", stroke=LINE, rx=9, tsize=15, ssize=13, sw=1.6):
        if hl:
            fill, stroke, sw = HL_FILL, HL_STROKE, 2.4
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
        lines = sub.split("\n") if sub else []
        total = tsize + len(lines) * (ssize + 4)
        ty = y + h / 2 - total / 2 + tsize * 0.85
        if title:
            self.text(x + w / 2, ty, title, tsize, bold=True)
        for i, l in enumerate(lines):
            self.text(x + w / 2, ty + (i + 1) * (ssize + 4) + 1, l, ssize, color=MUTE)

    def arrow(self, x1, y1, x2, y2, dashed=False, color="#9C9A92", label=None, lx=None, ly=None, head=True, sw=1.6, lsize=12, lcolor=MUTE):
        d = ' stroke-dasharray="5,4"' if dashed else ""
        m = ' marker-end="url(#ah)"' if head else ""
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}"{d}{m}/>')
        if label:
            self.text(lx if lx is not None else (x1 + x2) / 2, ly if ly is not None else (y1 + y2) / 2 - 6, label, lsize, color=lcolor)

    def path(self, d, dashed=False, color="#9C9A92", head=True, sw=1.6):
        da = ' stroke-dasharray="5,4"' if dashed else ""
        m = ' marker-end="url(#ah)"' if head else ""
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{da}{m}/>')

    def save(self, name):
        defs = ('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
                '<path d="M0,0 L10,5 L0,10 z" fill="#8F8D85"/></marker>'
                '<marker id="ahb" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
                f'<path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>'
                '<marker id="aho" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse">'
                f'<path d="M0,0 L10,5 L0,10" fill="none" stroke="{INK}" stroke-width="1.3"/></marker></defs>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">'
               f'<rect width="100%" height="100%" fill="white"/>{defs}' + "".join(self.el) + "</svg>")
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(svg)



OK, WARN, ORANGE, BLUE, SOFT = "#2E6B2E", "#A02020", "#D9730D", "#2F74D0", "#F5F4EF"


def num(v, d=0):
    return f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


# ------------------------------------------------------------------ Chapitre 1
def principe():
    s = SVG(1000, 440, "La plateforme relie le client, le chauffeur et l'exploitant")
    s.box(20, 170, 200, 110, "Client", "commande, paie\net note la course", tsize=17, ssize=14)
    s.box(370, 140, 260, 170, "Plateforme VTC", "prix · affectation · suivi\npaiement · fidélité\nversements chauffeurs", hl=True, tsize=18, ssize=14)
    s.box(780, 170, 200, 110, "Chauffeur", "conduit son véhicule\nclient après client", tsize=17, ssize=14)
    s.arrow(222, 200, 366, 200, label="1. demande", lsize=14, ly=191)
    s.arrow(366, 250, 224, 250, label="2. prix annoncé", lsize=14, ly=271)
    s.arrow(632, 200, 776, 200, label="3. affectation", lsize=14, ly=191)
    s.arrow(776, 250, 634, 250, label="5. commission", lsize=14, ly=271)
    s.path("M880,168 C880,70 120,70 120,166")
    s.text(500, 84, "4. prise en charge et trajet", 14, color=MUTE)
    s.box(370, 360, 260, 62, "Exploitant", "tarifs, flotte, contrôles, bilan", tsize=16, ssize=14)
    s.arrow(500, 358, 500, 314)
    s.save("fig_principe.svg")


def pipeline():
    s = SVG(1000, 500, "Le parcours d'une course, de la demande au versement du chauffeur")
    top = [("1. Demande", "immédiate ou\nréservée à l'avance"), ("2. Prix", "distance, durée,\nnuit, remise"),
           ("3. Affectation", "zone, note,\nnombre de courses"), ("4. Trajet", "acceptée,\npuis en cours"),
           ("5. Fin de course", "paiement, reçu PDF,\nnote du client")]
    for i, (t, sub) in enumerate(top):
        s.box(20 + i * 198, 90, 168, 110, t, sub, hl=(i == 2), tsize=16, ssize=13.5)
        if i:
            s.arrow(20 + i * 198 - 28, 145, 20 + i * 198 - 3, 145)
    s.box(20, 290, 366, 110, "Contrôles automatiques", "permis · assurance · visite technique\nplaces · disponibilité · solde du portefeuille", fill=SOFT, tsize=16, ssize=13.5)
    s.path("M203,290 V246 H500 V204", dashed=True)
    s.text(352, 238, "bloquent une affectation non conforme", 13, color=MUTE)
    low = [("8. Pilotage", "tableau de bord,\nalertes, rapports"), ("7. Suivi client", "fidélité, portefeuille,\nréclamations"),
           ("6. Règlement", "commission, part,\nrelevé PDF")]
    for i, (t, sub) in enumerate(low):
        s.box(416 + i * 198, 290, 168, 110, t, sub, tsize=16, ssize=13.5)
    s.arrow(896, 202, 896, 287)
    s.arrow(810, 345, 784, 345)
    s.arrow(612, 345, 586, 345)
    s.add(f'<rect x="20" y="436" width="960" height="44" rx="9" fill="#EEEDE8" stroke="{LINE}" stroke-width="1.4"/>')
    s.text(500, 464, "Un seul outil : le module vtc_management sur Odoo 18 et PostgreSQL 16, lancé avec Docker Compose", 15)
    s.save("fig_pipeline.svg")


def gantt():
    import datetime as dt
    d_ = dt.date
    tasks = [("Étude du besoin et cadrage", d_(2026, 10, 12), d_(2026, 10, 18), 0),
             ("Installation Docker et Odoo 18", d_(2026, 10, 19), d_(2026, 10, 25), 1),
             ("Analyse et conception UML", d_(2026, 10, 19), d_(2026, 11, 1), 0),
             ("Sprint 1 : flotte et tarifs", d_(2026, 10, 26), d_(2026, 11, 8), 1),
             ("Sprint 2 : clients et courses", d_(2026, 11, 9), d_(2026, 11, 22), 1),
             ("Sprint 3 : affectation, droits", d_(2026, 11, 23), d_(2026, 12, 6), 1),
             ("Tests et première rédaction", d_(2026, 11, 16), d_(2026, 12, 13), 0),
             ("Sprint 4 : version 2, mesures", d_(2026, 12, 14), d_(2026, 12, 25), 1)]
    marks = [(1, d_(2026, 10, 25)), (3, d_(2026, 11, 7)), (5, d_(2026, 12, 1)), (7, d_(2026, 12, 25))]
    start, end = d_(2026, 10, 12), d_(2026, 12, 28)
    x0, x1, rh = 262, 985, 38
    sc = (x1 - x0) / (end - start).days
    s = SVG(1000, 128 + len(tasks) * rh, "Planning de réalisation (octobre – décembre 2026)")
    cur = start
    while cur < end:
        x = x0 + (cur - start).days * sc
        s.add(f'<line x1="{x:.1f}" y1="62" x2="{x:.1f}" y2="{84 + len(tasks) * rh}" stroke="#E4E2DC" stroke-width="1"/>')
        s.text(x + 3, 76, cur.strftime("%d/%m"), 12, color=MUTE, anchor="start")
        cur += dt.timedelta(days=7)
    for i, (t, a, b, impl) in enumerate(tasks):
        y = 88 + i * rh
        xa, xb = x0 + (a - start).days * sc, x0 + ((b - start).days + 1) * sc
        s.text(20, y + 19, t, 14.5, anchor="start")
        s.add(f'<rect x="{xa:.1f}" y="{y + 4}" width="{min(xb, x1) - xa:.1f}" height="21" rx="4" fill="{BLUE if impl else "#9FB4D8"}"/>')
    for i, m in marks:
        x, y = x0 + ((m - start).days + 0.5) * sc, 88 + i * rh + 14.5
        s.add(f'<polygon points="{x:.1f},{y - 10} {x + 10:.1f},{y} {x:.1f},{y + 10} {x - 10:.1f},{y}" fill="{ORANGE}" stroke="white" stroke-width="1.6"/>')
    yl = 88 + len(tasks) * rh + 12
    for x, c, t in ((262, "#9FB4D8", "étude et rédaction"), (440, BLUE, "développement")):
        s.add(f'<rect x="{x}" y="{yl}" width="16" height="12" fill="{c}"/>')
        s.text(x + 22, yl + 11, t, 13, color=MUTE, anchor="start")
    s.add(f'<polygon points="598,{yl - 3} 607,{yl + 6} 598,{yl + 15} 589,{yl + 6}" fill="{ORANGE}"/>')
    s.text(614, yl + 11, "version du module (25/10, 07/11, 01/12, 25/12)", 13, color=MUTE, anchor="start")
    s.save("fig_gantt.svg")


# ------------------------------------------------------------------ Chapitre 2
def mvc():
    s = SVG(1000, 330, "Odoo : chaque clic traverse la vue, le modèle et la base de données")
    s.box(20, 90, 200, 120, "Utilisateur", "navigateur web", tsize=17, ssize=14)
    s.box(280, 90, 200, 120, "Vue", "XML et OWL :\nformulaire, liste,\nkanban, calendrier", tsize=17, ssize=13.5)
    s.box(540, 90, 200, 120, "Modèle", "classe Python + ORM :\nchamps, calculs,\ncontraintes, actions", hl=True, tsize=17, ssize=13.5)
    s.box(800, 90, 180, 120, "PostgreSQL", "tables et contraintes\nSQL", tsize=17, ssize=13.5)
    for xa, xb, a, b in ((222, 278, "clic", "écran"), (482, 538, "appel", "données"), (742, 798, "SQL", "lignes")):
        s.arrow(xa, 135, xb, 135)
        s.arrow(xb, 168, xa, 168)
        s.text((xa + xb) / 2, 126, a, 13, color=MUTE)
        s.text((xa + xb) / 2, 187, b, 13, color=MUTE)
    s.add(f'<rect x="280" y="250" width="460" height="50" rx="9" fill="#EEEDE8" stroke="{LINE}" stroke-width="1.4"/>')
    s.text(510, 281, "Droits d'accès vérifiés à chaque appel, selon le groupe", 14.5)
    s.arrow(640, 250, 640, 213, dashed=True)
    s.save("fig_mvc.svg")


# ------------------------------------------------------------------ Chapitre 3
def usecase():
    s = SVG(1000, 850)

    def actor(x, y, name, sub=None):
        s.add(f'<g stroke="{INK}" stroke-width="2" fill="none"><circle cx="{x}" cy="{y}" r="13" fill="white"/>'
              f'<path d="M{x},{y + 13} v34 M{x - 20},{y + 26} h40 M{x},{y + 47} l-16,26 M{x},{y + 47} l16,26"/></g>')
        s.text(x, y + 96, name, 15, bold=True)
        if sub:
            s.text(x, y + 114, sub, 12.5, color=MUTE)

    def uc(cx, cy, label, hl=False):
        lines = label.split("\n")
        s.add(f'<ellipse cx="{cx}" cy="{cy}" rx="142" ry="33" fill="{HL_FILL if hl else "#fff"}" stroke="{HL_STROKE if hl else INK}" stroke-width="{2 if hl else 1.3}"/>')
        for i, l in enumerate(lines):
            s.text(cx, cy + 5 + (i - (len(lines) - 1) / 2) * 17, l, 14)
    s.add(f'<rect x="170" y="12" width="660" height="742" rx="10" fill="#FAFAF8" stroke="{NAVY}" stroke-width="1.6"/>')
    s.text(500, 38, "Module Gestion VTC", 16, bold=True, color=NAVY)
    A = ["Estimer un prix", "Créer une course\nou une réservation", "Affecter un chauffeur", "Suivre, terminer\nou annuler une course",
         "Gérer les clients et\nleur portefeuille", "Traiter une réclamation", "Suivre l'entretien\ndes véhicules", "Consulter le tableau de\nbord et les rapports"]
    B = ["Gérer les chauffeurs\net les véhicules", "Fixer les tarifs et les zones", "Créer un code promo", "Accorder un geste\ncommercial",
         "Régler les chauffeurs", "Consulter les commissions", "Affecter les réservations\nqui approchent", "Alerter sur les documents\nbientôt expirés"]
    ys = [92 + i * 88 for i in range(8)]
    for y in ys:
        s.add(f'<line x1="88" y1="356" x2="193" y2="{y}" stroke="#8F8D85" stroke-width="1.2"/>')
    for y in ys[:6]:
        s.add(f'<line x1="900" y1="246" x2="807" y2="{y}" stroke="#8F8D85" stroke-width="1.2"/>')
    for y in ys[6:]:
        s.add(f'<line x1="900" y1="632" x2="807" y2="{y}" stroke="#8F8D85" stroke-width="1.2"/>')
    for i, y in enumerate(ys):
        uc(335, y, A[i], hl=(i == 2))
        uc(665, y, B[i], hl=(i == 6))
    actor(62, 320, "Opérateur")
    actor(925, 210, "Administrateur")
    actor(925, 596, "Tâches", "planifiées (cron)")
    s.add(f'<path d="M523,{ys[6]} H500 V{ys[2]} H480" fill="none" stroke="{INK}" stroke-width="1.2" stroke-dasharray="6,4" marker-end="url(#aho)"/>')
    s.add(f'<rect x="466" y="391" width="68" height="20" fill="#FAFAF8"/>')
    s.text(500, 405, "«include»", 13, color=MUTE)
    s.add(f'<path d="M925,318 V336 H990 V800 H62 V452" fill="none" stroke="{INK}" stroke-width="1.4"/>')
    s.add(f'<polygon points="62,440 54,456 70,456" fill="white" stroke="{INK}" stroke-width="1.4"/>')
    s.text(500, 824, "L'administrateur hérite de tous les droits de l'opérateur", 14, color=MUTE, italic=True)
    s.save("fig_usecase.svg")


# ------------------------------------------------------------------ Chapitre 4
def layers():
    s = SVG(1000, 560, "Architecture logique : quatre couches")
    rows = [("Présentation", "#F5F4EF", [("Vues Odoo (XML)", "formulaire, liste, kanban,\ncalendrier, graphique, pivot"), ("Tableau de bord", "composant OWL, Chart.js,\nrafraîchi toutes les 60 s"), ("Documents PDF", "QWeb + wkhtmltopdf :\nreçu et relevé")]),
            ("Métier", HL_FILL, [("12 modèles", "course, client, chauffeur,\nvéhicule, versement…"), ("4 assistants", "estimation, annulation,\nrecharge, versements"), ("2 tâches planifiées", "réservations (5 min),\ndocuments (1 jour)")]),
            ("Cadre Odoo", "#F5F4EF", [("ORM", "champs calculés,\ncontraintes, transactions"), ("Sécurité", "2 groupes,\ndroits par modèle"), ("Messagerie", "historique (chatter),\nactivités à faire")]),
            ("Données", "#F5F4EF", [("PostgreSQL 16", "tables, clés étrangères,\ncontraintes SQL"), ("Filestore", "photos et fichiers joints")])]
    for i, (name, bg, comps) in enumerate(rows):
        y = 60 + i * 122
        s.add(f'<rect x="16" y="{y}" width="968" height="108" rx="10" fill="{bg}" stroke="{LINE}" stroke-width="1.2"/>')
        s.text(82, y + 60, name, 16, bold=True, color=NAVY)
        w = (970 - 160 - (len(comps) - 1) * 16) / len(comps)
        for j, (t, sub) in enumerate(comps):
            s.box(160 + j * (w + 16), y + 11, w, 86, t, sub, tsize=15.5, ssize=13.5)
    s.save("fig_layers.svg")


def deployment():
    s = SVG(1000, 500, "Déploiement : un poste, deux conteneurs, deux volumes")
    s.add(f'<rect x="14" y="56" width="972" height="430" rx="12" fill="#FAFAF8" stroke="{LINE}" stroke-width="1.6"/>')
    s.text(30, 84, "Hôte : Ubuntu 24.04 · Intel Core i7-1355U · 16 Go de RAM", 14, bold=True, anchor="start")
    s.box(34, 180, 200, 110, "Navigateur", "poste de l'opérateur\nou tablette", tsize=16, ssize=14)
    s.add(f'<rect x="300" y="104" width="668" height="364" rx="12" fill="#FFFFFF" stroke="{HL_STROKE}" stroke-width="1.8" stroke-dasharray="7,5"/>')
    s.text(954, 456, "docker compose up -d", 14, bold=True, color=HL_STROKE, anchor="end")
    s.box(330, 170, 260, 130, "odoo", "image odoo:18 · port 8069\nPython 3.12, wkhtmltopdf\n+ module vtc_management", hl=True, tsize=17, ssize=14)
    s.box(690, 170, 250, 130, "odoo-db", "image postgres:16\nport 5432, interne\nau réseau Docker", tsize=17, ssize=14)
    s.arrow(236, 235, 326, 235)
    s.text(270, 222, "HTTP", 13, color=MUTE)
    s.text(270, 256, ":8069", 13, color=MUTE)
    s.arrow(592, 235, 686, 235, label="SQL", lsize=13, ly=226)
    for x, w, t, sub in ((330, 122, "odoo-data", "fichiers"), (468, 122, "./odoo/addons", "code du module"), (740, 150, "odoo-db-data", "base de données")):
        s.add(f'<path d="M{x},372 h{w - 16} l16,16 v50 h-{w} z" fill="#EEEDE8" stroke="{LINE}" stroke-width="1.4"/>')
        s.text(x + w / 2, 408, t, 14, bold=True)
        s.text(x + w / 2, 427, sub, 13, color=MUTE)
        s.arrow(x + w / 2, 302, x + w / 2, 370, dashed=True, head=False)
    s.save("fig_deploy.svg")


def classes():
    s = SVG(1056, 1010)

    def cls(x, y, w, name, attrs, ops=(), hl=False):
        lh, h1 = 19, 30
        h2, h3 = lh * len(attrs) + 10, (lh * len(ops) + 10 if ops else 0)
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h1 + h2 + h3}" fill="#fff" stroke="{HL_STROKE if hl else INK}" stroke-width="{2.2 if hl else 1.3}"/>')
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h1}" fill="{HL_FILL}" stroke="{HL_STROKE if hl else INK}" stroke-width="{2.2 if hl else 1.3}"/>')
        s.text(x + w / 2, y + 20, name, 15, bold=True)
        for i, a in enumerate(attrs):
            s.text(x + 9, y + h1 + 18 + i * lh, a, 13, anchor="start")
        if ops:
            s.add(f'<line x1="{x}" y1="{y + h1 + h2}" x2="{x + w}" y2="{y + h1 + h2}" stroke="{INK}" stroke-width="1"/>')
            for i, o in enumerate(ops):
                s.text(x + 9, y + h1 + h2 + 18 + i * lh, o, 13, anchor="start")

    def link(d, *labels):
        s.add(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="1.3"/>')
        for x, y, t, *a in labels:
            s.text(x, y, t, 13, color=INK if t[0] in "01" else MUTE, anchor=a[0] if a else "middle")
    s.add('<g transform="translate(24,0)">')
    # liens d'abord, classes ensuite
    link("M300,208 H372", (308, 201, "1", "start"), (366, 201, "0..*", "end"))                      # client - course
    link("M300,86 H372", (308, 79, "0..*", "start"), (366, 79, "0..1", "end"))                      # client - zone favorite
    link("M642,66 H714", (650, 59, "0..1", "start"), (708, 59, "0..*", "end"))                      # zone - chauffeur
    link("M507,136 V190", (515, 152, "0..2", "start"), (515, 184, "0..*", "start"), (560, 168, "départ, arrivée", "start"))
    link("M642,215 H714", (650, 208, "0..*", "start"), (708, 208, "0..1", "end"))                   # course - chauffeur
    link("M642,420 H714", (650, 413, "0..*", "start"), (708, 413, "0..1", "end"))                   # course - véhicule
    link("M300,420 H372", (308, 413, "0..1", "start"), (366, 413, "0..*", "end"))                   # promo - course
    link("M300,630 H336 V540 H372", (308, 623, "0..*", "start"), (366, 533, "0..1", "end"))         # réclamation - course
    link("M40,640 H8 V150 H40", (12, 633, "0..*", "start"), (22, 143, "1", "start"))                # réclamation - client
    link("M170,798 V775 H-14 V110 H40", (178, 791, "0..*", "start"), (22, 103, "1", "start"))       # portefeuille - client
    link("M507,581 V700", (515, 600, "0..*", "start"), (515, 694, "1", "start"))                    # course - catégorie
    link("M642,770 H694 V480 H714", (650, 763, "1", "start"), (708, 473, "0..*", "end"))            # catégorie - véhicule
    link("M850,230 V346", (858, 248, "0..1", "start"), (858, 340, "0..*", "start"))                 # chauffeur - véhicule
    link("M850,560 V606", (858, 582, "1", "start"), (858, 600, "0..*", "start"))                    # véhicule - entretien
    link("M714,850 H668 V570 H642", (708, 843, "0..1", "end"), (650, 563, "0..*", "start"))         # versement - course
    link("M984,850 H1020 V150 H984", (990, 843, "0..*", "start"), (990, 143, "1", "start"))         # versement - chauffeur
    cls(40, 60, 260, "Client", ["nom, téléphone {unique}", "email, adresse favorite", "/ points de fidélité", "/ niveau : bronze, argent, or", "/ solde du portefeuille"], ["_get_loyalty_rate()"])
    cls(372, 30, 270, "Zone", ["nom {unique}, code", "latitude, longitude"], ["_estimate_trip(zone)"])
    cls(714, 30, 270, "Chauffeur", ["nom, CIN {unique}, téléphone", "permis, expiration du permis", "statut, taux de commission", "/ note moyenne, nb courses", "/ gains, solde à régler"],
        ["action_go_online()", "action_suspend()", "_check_can_work()"])
    cls(372, 190, 270, "Course", ["référence, statut", "adresses et zones", "type : immédiate, réservée", "départ prévu, début, fin", "distance, durée, passagers", "/ tarif de nuit, remise, prix",
        "/ commission, part chauffeur", "/ solde chauffeur", "mode de paiement", "note, commentaire", "motif d'annulation"],
        ["action_auto_assign()", "action_accept()", "action_start()", "action_finish()", "action_cancel()", "action_print_receipt()", "_find_best_vehicle()"], hl=True)
    cls(40, 330, 260, "Code promo", ["code {unique}", "type : %, montant fixe", "valeur, plafond", "prix minimum", "dates de validité", "limites d'utilisation", "/ statut, nb utilisations"], ["_check_usable(course)", "_get_discount(prix)"])
    cls(40, 580, 260, "Réclamation", ["référence, motif, priorité", "description, réponse", "geste commercial (TND)", "statut"], ["action_start()", "action_resolve()"])
    cls(40, 798, 260, "Mouvement de portefeuille", ["date, montant", "type : recharge, paiement, geste", "libellé"])
    cls(372, 700, 270, "Catégorie", ["nom, places", "prise en charge", "prix / km, prix / minute", "tarif minimum", "majoration de nuit (%)"], ["compute_fare(km, min, nuit)"])
    cls(714, 346, 270, "Véhicule", ["immatriculation {unique}", "marque, modèle, année", "fin d'assurance", "prochaine visite technique", "statut", "/ documents à jour"], ["action_set_maintenance()", "action_set_available()", "_cron_document_alerts()"])
    cls(714, 606, 270, "Entretien", ["type, garage, coût", "date prévue, kilométrage", "nouvelle échéance", "statut"], ["action_start()", "action_done()"])
    cls(714, 790, 270, "Versement", ["référence, période", "/ total, commission", "/ encaissé en espèces", "/ encaissé en ligne", "/ solde net, sens", "statut : à régler, réglé"], ["action_load_rides()", "action_pay()"])
    s.text(507, 968, "« / » : attribut calculé automatiquement par Odoo", 13, color=MUTE, italic=True)
    s.add("</g>")
    s.save("fig_classes.svg")


def state(name, title, h, states, trans, init, finals=()):
    s = SVG(1000, h, title)
    for x, y, label, hl in states:
        s.box(x - 78, y - 28, 156, 56, label, None, hl=hl, rx=28, tsize=16)
    ix, iy, tx = init
    s.add(f'<circle cx="{ix}" cy="{iy}" r="9" fill="{INK}"/>')
    s.arrow(ix + 9, iy, tx, iy, color=INK)
    for fx, fy in finals:
        s.add(f'<circle cx="{fx}" cy="{fy}" r="12" fill="none" stroke="{INK}" stroke-width="1.6"/><circle cx="{fx}" cy="{fy}" r="7" fill="{INK}"/>')
    for d, *labels in trans:
        s.add(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="1.4" marker-end="url(#ahb)"/>')
        for x, y, t, *a in labels:
            s.text(x, y, t, 13.5, color=MUTE, anchor=a[0] if a else "middle")
    s.save(name)


def states():
    state("fig_state_ride.svg", "Cycle de vie d'une course", 390,
          [(140, 130, "Demandée", True), (400, 130, "Acceptée", False), (650, 130, "En cours", False), (880, 130, "Terminée", False), (400, 300, "Annulée", False)],
          [("M218,130 H320", (269, 102, "chauffeur affecté"), (269, 119, "[contrôles OK]")), ("M478,130 H570", (524, 119, "démarrer")), ("M728,130 H800", (764, 119, "terminer")),
           ("M140,158 V300 H320", (150, 236, "annuler (motif obligatoire)", "start")), ("M400,158 V270", (410, 222, "annuler", "start")), ("M650,158 V300 H480", (640, 236, "annuler", "end")),
           ("M880,158 V210", (860, 252, "prix figé, paiement enregistré"),), ("M400,328 V350",)],
          (30, 130, 60), [(880, 222), (400, 364)])
    state("fig_state_driver.svg", "Statuts d'un chauffeur", 330,
          [(160, 130, "Hors ligne", False), (500, 130, "En ligne", True), (840, 130, "En course", False), (330, 280, "Suspendu", False)],
          [("M238,118 H420", (329, 92, "mettre en ligne"), (329, 109, "[permis valide, véhicule libre]")), ("M422,144 H240", (331, 164, "mettre hors ligne")),
           ("M578,118 H760", (669, 109, "course acceptée")), ("M762,144 H580", (671, 164, "terminée ou annulée")),
           ("M130,158 V290 H250", (140, 236, "suspendre", "start")), ("M262,262 V210 H190 V160", (268, 236, "réactiver", "start")), ("M500,158 V280 H410", (510, 236, "suspendre", "start"))],
          (30, 130, 80))
    state("fig_state_vehicle.svg", "Statuts d'un véhicule", 210,
          [(170, 130, "En course", False), (500, 130, "Disponible", True), (840, 130, "Maintenance", False)],
          [("M422,118 H250", (336, 109, "course démarrée")), ("M248,144 H420", (336, 164, "terminée ou annulée")),
           ("M578,118 H760", (669, 109, "entrée au garage")), ("M762,144 H580", (671, 164, "entretien terminé"))],
          (500, 66, 500))
    p = os.path.join(OUT, "fig_state_vehicle.svg")
    t = open(p, encoding="utf-8").read()
    t = t.replace(f'<line x1="509" y1="66" x2="500" y2="66" stroke="{INK}"', f'<line x1="500" y1="75" x2="500" y2="100" stroke="{INK}"')
    open(p, "w", encoding="utf-8").write(t)


def sequence(name, title, actors, msgs, h, frames=(), notes=()):
    s = SVG(1000, h, title)
    n = len(actors)
    xs = [82 + i * (836 / (n - 1)) for i in range(n)]
    for y0, y1, label in frames:
        s.add(f'<rect x="8" y="{y0}" width="984" height="{y1 - y0}" fill="#FAFAF8" stroke="{NAVY}" stroke-width="1.2"/>')
    for x, (a, hl) in zip(xs, actors):
        s.add(f'<line x1="{x}" y1="102" x2="{x}" y2="{h - 14}" stroke="#A9A7A0" stroke-width="1.3" stroke-dasharray="6,5"/>')
    for y0, y1, label in frames:
        w = 16 + len(label) * 7.4
        s.add(f'<path d="M8,{y0} h{w} v16 l-8,8 h-{w - 8} z" fill="{HL_FILL}" stroke="{NAVY}" stroke-width="1.2"/>')
        s.text(14, y0 + 17, label, 13, bold=True, color=NAVY, anchor="start")
    for x, (a, hl) in zip(xs, actors):
        s.box(x - 76, 54, 152, 48, a, None, hl=hl, tsize=14.5)
    for a, b, label, y, ret in msgs:
        x1, x2 = xs[a], xs[b]
        if a == b:
            s.path(f"M{x1},{y} h34 v20 h-32", color=INK, sw=1.3)
            for i, l in enumerate(label.split("\n")):
                s.text(x1 + 42, y + 14 + i * 16, l, 13, anchor="start")
            continue
        dash = ' stroke-dasharray="6,4"' if ret else ""
        s.add(f'<line x1="{x1}" y1="{y}" x2="{x2 - (4 if x2 > x1 else -4)}" y2="{y}" stroke="{INK}" stroke-width="1.3"{dash} marker-end="url(#{"aho" if ret else "ahb"})"/>')
        s.text((x1 + x2) / 2, y - 7, label, 13)
    s.save(name)


def sequences():
    sequence("fig_seq_dispatch.svg", "« Trouver un chauffeur » : affectation automatique",
             [("Opérateur", False), ("Écran Odoo", False), ("Course", True), ("Véhicule, chauffeur", False), ("PostgreSQL", False)],
             [(0, 1, "clic « Trouver un chauffeur »", 138, False), (1, 2, "action_auto_assign()", 172, False),
              (2, 2, "statut « Demandée » ?\nréservation pas trop tôt ?", 190, False),
              (2, 3, "_find_best_vehicle()", 252, False), (3, 4, "véhicules de la catégorie", 284, False), (4, 3, "candidats", 316, True),
              (3, 3, "tri : zone, note,\nnombre de courses", 330, False), (3, 2, "meilleur véhicule", 388, True),
              (2, 3, "permis, documents, statut", 442, False), (2, 3, "chauffeur → « En course »", 476, False),
              (2, 4, "enregistre la course « Acceptée » et l'historique", 510, False), (2, 1, "course mise à jour", 544, True), (1, 0, "nom du chauffeur affiché", 572, True),
              (2, 1, "message « Aucun chauffeur disponible »", 634, True)],
             660, frames=[(404, 586, "alt [un candidat]"), (594, 648, "[sinon]")])
    sequence("fig_seq_finish.svg", "« Terminer » : prix, paiement et libération du chauffeur",
             [("Opérateur", False), ("Écran Odoo", False), ("Course", True), ("Portefeuille", False), ("Véhicule, chauffeur", False)],
             [(0, 1, "clic « Terminer »", 138, False), (1, 2, "action_finish()", 172, False), (2, 2, "heure de fin, durée réelle\nsi elle était vide", 188, False),
              (2, 2, "prix, commission,\npart et solde chauffeur", 238, False),
              (2, 3, "solde suffisant ?", 334, False), (2, 3, "débit du prix de la course", 368, False),
              (2, 4, "véhicule « Disponible »", 428, False), (2, 4, "chauffeur « En ligne », zone d'arrivée", 462, False),
              (2, 1, "course « Terminée », champs figés", 502, True), (0, 1, "note, puis « Imprimer le reçu »", 536, False), (1, 0, "reçu PDF", 566, True)],
             590, frames=[(292, 388, "opt [paiement par portefeuille]")])


def funnel():
    s = SVG(1000, 430, "Exemple réel : course Eco de Leila Guesmi au départ des Berges du Lac")
    steps = [("21", "véhicules", "toute la flotte"), ("10", "Eco", "bonne catégorie"), ("7", "disponibles", "ni en course,\nni au garage"), ("5", "en ligne", "chauffeur connecté"), ("5", "en règle", "permis, assurance,\nvisite technique")]
    for i, (n, t, sub) in enumerate(steps):
        x, h = 20 + i * 196, 118 - i * 8
        s.add(f'<rect x="{x}" y="{64 + i * 4}" width="172" height="{h}" rx="9" fill="{HL_FILL if i == 4 else "#fff"}" stroke="{HL_STROKE if i == 4 else LINE}" stroke-width="{2.2 if i == 4 else 1.5}"/>')
        s.text(x + 86, 98, f"{n} {t}", 17, bold=True)
        for k, l in enumerate(sub.split("\n")):
            s.text(x + 86, 120 + k * 17, l, 13.5, color=MUTE)
        if i:
            s.arrow(x - 22, 122, x - 3, 122)
    cols = [(40, "Rang"), (110, "Chauffeur"), (340, "1. Même zone ?"), (640, "2. Note"), (780, "3. Courses faites")]
    for x, t in cols:
        s.text(x, 224, t, 14, bold=True, color=NAVY, anchor="start")
    rows = [("1", "Hela Ben Youssef", "Oui : Les Berges du Lac", "4,1", "31"), ("2", "Zied Bouslama", "Non : El Menzah", "4,5", "65"), ("3", "Tarek Ben Youssef", "Non : La Manouba", "4,5", "83"),
            ("4", "Yasmine Ben Youssef", "Non : La Manouba", "3,9", "41"), ("5", "Sarra Mabrouk", "Non : La Marsa", "3,3", "70")]
    for i, r in enumerate(rows):
        y = 236 + i * 32
        s.add(f'<rect x="20" y="{y}" width="960" height="28" rx="5" fill="{HL_FILL if i == 0 else "#F7F7F5"}" stroke="{HL_STROKE if i == 0 else "none"}" stroke-width="1.6"/>')
        for (x, _t), v in zip(cols, r):
            s.text(x, y + 19, v, 14.5, bold=(i == 0), anchor="start")
    s.text(500, 420, "La zone passe avant la note : Hela est choisie. À note égale, Zied passe avant Tarek car il a fait moins de courses.", 13.5, color=MUTE, italic=True)
    s.save("fig_funnel.svg")


def booking():
    s = SVG(1000, 250, "Réservation : le chauffeur n'est bloqué qu'au dernier moment")
    y = 140
    s.arrow(30, y, 975, y, color=INK)
    x60, x30, x0 = 430, 660, 890
    s.add(f'<rect x="60" y="{y - 34}" width="{x60 - 60}" height="26" rx="5" fill="#EEEDE8"/>')
    s.text((60 + x60) / 2, y - 16, "affectation refusée : trop tôt", 14, color=MUTE)
    s.add(f'<rect x="{x60 + 3}" y="{y - 34}" width="{x30 - x60 - 6}" height="26" rx="5" fill="#DCE6F5"/>')
    s.text((x60 + x30) / 2, y - 16, "affectation manuelle", 14)
    s.add(f'<rect x="{x30 + 3}" y="{y - 34}" width="{x0 - x30 - 6}" height="26" rx="5" fill="{HL_FILL}" stroke="{HL_STROKE}" stroke-width="1.6"/>')
    s.text((x30 + x0) / 2, y - 16, "affectation automatique", 14, bold=True)
    for x, a, b in ((60, "Réservation", "enregistrée"), (x60, "− 60 min", "l'opérateur peut choisir"), (x30, "− 30 min", "la tâche planifiée agit"), (x0, "Départ", "du client")):
        s.add(f'<circle cx="{x}" cy="{y}" r="7" fill="{BLUE}" stroke="white" stroke-width="2"/>')
        an = "start" if x == 60 else "middle"
        s.text(x if x != 60 else 40, y + 32, a, 15, bold=True, anchor=an)
        s.text(x if x != 60 else 40, y + 51, b, 13.5, color=MUTE, anchor=an)
    s.text(500, 230, "La tâche planifiée passe toutes les 5 minutes et réessaie tant qu'aucun chauffeur n'est libre", 13.5, color=MUTE, italic=True)
    s.save("fig_booking.svg")


def settlement():
    s = SVG(1000, 330, "Versement : deux courses à 10 TND, commission de 20 %")
    s.box(20, 70, 290, 96, "Course payée en espèces", "le chauffeur a encaissé 10 TND\nil doit la commission", tsize=16, ssize=14)
    s.box(20, 196, 290, 96, "Course payée par carte", "la plateforme a encaissé 10 TND\nelle doit la part du chauffeur", tsize=16, ssize=14)
    s.box(400, 78, 180, 80, "− 2 TND", "commission due", tsize=20, ssize=14)
    s.box(400, 204, 180, 80, "+ 8 TND", "part à verser", tsize=20, ssize=14)
    s.arrow(312, 118, 396, 118)
    s.arrow(312, 244, 396, 244)
    s.box(690, 128, 290, 106, "Solde net : + 6 TND", "la plateforme verse 6 TND\nau chauffeur, en une seule fois", hl=True, tsize=19, ssize=14)
    s.path("M582,118 H636 V168 H686")
    s.path("M582,244 H636 V196 H686")
    s.save("fig_settlement.svg")


# ------------------------------------------------------------------ Chapitre 6 : courbes
def hbars(name, title, data, unit, vmax, target=None, tlabel="", inside=False, lw=250):
    rh = 36
    s = SVG(1000, 70 + len(data) * rh + (34 if target else 10), title)
    x0, x1 = lw, 880
    sc = (x1 - x0) / vmax
    if target:
        x = x0 + target * sc
        s.add(f'<line x1="{x}" y1="56" x2="{x}" y2="{64 + len(data) * rh}" stroke="{ORANGE}" stroke-width="1.8" stroke-dasharray="6,4"/>')
        s.text(x, 82 + len(data) * rh, tlabel, 13.5, color=INK)
    for i, (lab, v, *extra) in enumerate(data):
        y = 62 + i * rh
        s.text(x0 - 12, y + 18, lab, 14.5, anchor="end")
        s.add(f'<rect x="{x0}" y="{y + 3}" width="{v * sc:.1f}" height="21" rx="3" fill="{BLUE}"/>')
        if inside:
            s.text(x0 + v * sc - 8, y + 18, f"{num(v)} {unit}", 14, bold=True, color="#fff", anchor="end")
        else:
            s.text(x0 + v * sc + 8, y + 18, f"{num(v)} {unit}", 14.5, bold=True, anchor="start")
        if extra:
            s.text(x0 + v * sc + 78, y + 18, extra[0], 13, color=MUTE, anchor="start")
    s.add(f'<line x1="{x0}" y1="58" x2="{x0}" y2="{62 + len(data) * rh}" stroke="{INK}" stroke-width="1.2"/>')
    s.save(name)


def lines(name, title, xs, series, xlab, ylab, ymax, ystep, fmt=num, h=400, dash=None):
    s = SVG(1000, h, title)
    x0, x1, y0, y1 = 80, 850, h - 62, 74
    px = lambda v: x0 + v / max(xs) * (x1 - x0)
    py = lambda v: y0 - v / ymax * (y0 - y1)
    v = 0
    while v <= ymax:
        s.add(f'<line x1="{x0}" y1="{py(v):.1f}" x2="{x1}" y2="{py(v):.1f}" stroke="#E4E2DC" stroke-width="1"/>')
        s.text(x0 - 10, py(v) + 5, fmt(v), 13, color=MUTE, anchor="end")
        v += ystep
    s.text(24, 60, ylab, 13.5, color=MUTE, anchor="start")
    for x in xs:
        s.text(px(x), y0 + 22, num(x), 13.5, color=MUTE)
    s.text((x0 + x1) / 2, h - 12, xlab, 14, color=MUTE)
    for lab, vals, col, da, lx, ly in series:
        d = " ".join(f"{'M' if i == 0 else 'L'}{px(x):.1f},{py(v):.1f}" for i, (x, v) in enumerate(zip(xs, vals)))
        s.add(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2.6"{" stroke-dasharray=" + chr(34) + da + chr(34) if da else ""}/>')
        for x, v in zip(xs, vals):
            s.add(f'<circle cx="{px(x):.1f}" cy="{py(v):.1f}" r="4.6" fill="{col}" stroke="white" stroke-width="1.8"/>')
            if x:
                s.text(px(x) + lx, py(v) + ly, fmt(v), 13.5, bold=True)
        s.text(x1 + 14, py(vals[-1]) + 5, lab, 14, anchor="start")
        s.add(f'<circle cx="{x1 + 5}" cy="{py(vals[-1]):.1f}" r="0.1" fill="{col}"/>')
    s.save(name)


def columns(name, title, data, ymax, ystep, h=330, every=1, hl=(), labels=True, ylab=""):
    s = SVG(1000, h, title)
    x0, x1, y0, y1 = 64, 985, h - 42, 74
    w = (x1 - x0) / len(data)
    py = lambda v: y0 - v / ymax * (y0 - y1)
    v = 0
    while v <= ymax:
        s.add(f'<line x1="{x0}" y1="{py(v):.1f}" x2="{x1}" y2="{py(v):.1f}" stroke="#E4E2DC" stroke-width="1"/>')
        s.text(x0 - 9, py(v) + 5, num(v), 13, color=MUTE, anchor="end")
        v += ystep
    s.text(20, 58, ylab, 13.5, color=MUTE, anchor="start")
    for i, (lab, v) in enumerate(data):
        x = x0 + i * w
        s.add(f'<rect x="{x + w * 0.14:.1f}" y="{py(v):.1f}" width="{w * 0.72:.1f}" height="{y0 - py(v):.1f}" rx="3" fill="{NAVY if i in hl else BLUE}"/>')
        if labels:
            s.text(x + w / 2, py(v) - 7, num(v), 13.5, bold=True)
        if i % every == 0:
            s.text(x + w / 2, y0 + 20, lab, 13.5, color=MUTE)
    s.save(name)


def charts():
    hbars("fig_perf.svg", "Temps de réponse médian du serveur, avec 1 323 courses en base",
          [("Liste de 80 courses", 21, "95 % sous 27 ms"), ("Créer une course", 35, "95 % sous 44 ms"), ("Terminer une course", 39, "95 % sous 43 ms"),
           ("Tableau de bord, 7 jours", 49, "95 % sous 67 ms"), ("Tableau de bord, 12 mois", 62, "95 % sous 84 ms"), ("Trouver un chauffeur", 66, "95 % sous 72 ms")], "ms", 110, 100, "100 ms : réponse perçue comme instantanée")
    lines("fig_load.svg", "La médiane reste sous 40 ms, de 1 à 40 utilisateurs", [1, 5, 10, 20, 30, 40],
          [("95e centile", [46, 72, 78, 96, 154, 139], ORANGE, "7,5", 0, -13), ("médiane", [26, 23, 27, 24, 39, 35], BLUE, None, 0, 21)],
          "utilisateurs simultanés, une action par seconde chacun", "ms", 200, 50)
    hbars("fig_coverage.svg", "Part du code Python exécutée par les tests, par fichier",
          [("tableau de bord", 100), ("portefeuille", 100), ("fonctions communes", 100), ("assistants (4 fichiers)", 93), ("versement", 92), ("course", 91), ("réclamation", 90),
           ("véhicule", 88), ("zone", 87), ("entretien", 83), ("catégorie", 81), ("client", 81), ("chauffeur", 78), ("code promo", 73)], "%", 104, 88, "ensemble du module : 88 %", inside=True, lw=230)
    columns("fig_months.svg", "Chiffre d'affaires mensuel des courses terminées (TND, données fictives)",
            list(zip(["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc. *"], [447, 628, 788, 970, 1376, 1644, 1723, 1862, 2044, 1942, 2241, 2177])), 2500, 500)
    hours = [15, 10, 12, 20, 10, 15, 41, 81, 100, 69, 58, 52, 52, 51, 45, 45, 68, 116, 110, 78, 44, 41, 29, 27]
    columns("fig_hours.svg", "Courses terminées par heure de départ (données fictives)", [(f"{i} h", v) for i, v in enumerate(hours)], 120, 40, every=2, hl=(7, 8, 17, 18), labels=False, h=300, ylab="courses")
    lines("fig_gain.svg", "Heures de saisie et de suivi par mois, selon l'activité (estimation)", [0, 20, 50, 100],
          [("à la main", [0, 52, 130, 260], ORANGE, "7,5", -4, -13), ("avec le module", [0, 13, 32.5, 65], BLUE, None, 0, -12)],
          "courses par jour", "heures par mois", 300, 100, fmt=lambda v: num(v, 1 if v % 1 else 0))


if __name__ == "__main__":
    for f in (principe, pipeline, gantt, mvc, usecase, layers, deployment, classes, states, sequences, funnel, booking, settlement, charts):
        f()
    print("SVG générés dans", OUT)
