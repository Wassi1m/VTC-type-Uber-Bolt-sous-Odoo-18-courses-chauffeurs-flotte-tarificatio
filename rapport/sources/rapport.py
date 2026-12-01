"""Génère le rapport Word + PDF du projet « Plateforme VTC sous Odoo 18 ».

Usage : python3 rapport.py
Sortie : ../Rapport_Projet_VTC_Odoo.docx et ../Rapport_Projet_VTC_Odoo.pdf
Deux passes : la première sert à relever les numéros de page (via LibreOffice),
la seconde remplit la table des matières et les listes des figures / tableaux.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from docx_helpers import BLUE, FONT, Report, _set_font, _shade

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
FIG = os.path.join(ROOT, 'figures')
OUT_NAME = 'Rapport_Projet_VTC_Odoo'

ETUDIANTS = ['Wassim MAY', 'Omar TORKI']
ENCADRANTE = 'Mme Dalel'
ANNEE = '2026 – 2027'
TITRE = "Conception et réalisation d'une plateforme de gestion VTC (type Uber) sous Odoo 18"

J = WD_ALIGN_PARAGRAPH


def fig(name):
    return os.path.join(FIG, name)


# =============================================================================
def page_de_garde(R):
    d = R.doc
    t = d.add_table(rows=1, cols=3)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    R._fix_widths(t, (3.6, 8.3, 3.6))
    for i in (0, 2):
        c = t.rows[0].cells[i]
        _shade(c, 'F2F2F2')
        par = c.paragraphs[0]
        par.alignment = J.CENTER
        r = par.add_run('\n[Logo\nuniversité]\n' if i == 0 else '\n[Logo\nétablissement]\n')
        _set_font(r, FONT, 9, italic=True, color=RGBColor(0x80, 0x80, 0x80))
    c = t.rows[0].cells[1]
    lines = [("République Tunisienne", 12, True),
             ("Ministère de l'Enseignement Supérieur\net de la Recherche Scientifique", 11, False),
             ("Université [Nom de l'université]", 11, False),
             ("[Nom de l'établissement]", 12, True)]
    for i, (txt, size, bold) in enumerate(lines):
        par = c.paragraphs[0] if i == 0 else c.add_paragraph()
        par.alignment = J.CENTER
        par.paragraph_format.line_spacing = 1.1
        par.paragraph_format.space_after = Pt(2)
        r = par.add_run(txt)
        _set_font(r, FONT, size, bold=bold)

    def line(txt, size, bold=False, italic=False, before=0, after=4, color=None):
        par = d.add_paragraph()
        par.alignment = J.CENTER
        par.paragraph_format.space_before = Pt(before)
        par.paragraph_format.space_after = Pt(after)
        par.paragraph_format.line_spacing = 1.15
        r = par.add_run(txt)
        _set_font(r, FONT, size, bold=bold, italic=italic, color=color)
        return par

    line('RAPPORT DE PROJET', 24, bold=True, before=40, after=6, color=BLUE)
    line('Module : Progiciels de Gestion Intégrés (ERP)', 14, after=2)
    line("Cycle de formation des ingénieurs — 3ème année", 13, after=2)
    line('Spécialité : [Spécialité / filière]', 12, italic=True, after=26)

    tt = d.add_table(rows=1, cols=1)
    tt.alignment = WD_TABLE_ALIGNMENT.CENTER
    tt.style = 'Table Grid'
    R._fix_widths(tt, [14.5])
    cell = tt.rows[0].cells[0]
    _shade(cell, 'EAF0F8')
    par = cell.paragraphs[0]
    par.alignment = J.CENTER
    par.paragraph_format.space_before = Pt(12)
    par.paragraph_format.space_after = Pt(4)
    par.paragraph_format.line_spacing = 1.2
    r = par.add_run('Sujet')
    _set_font(r, FONT, 12, italic=True, color=RGBColor(0x40, 0x40, 0x40))
    par = cell.add_paragraph()
    par.alignment = J.CENTER
    par.paragraph_format.space_after = Pt(14)
    par.paragraph_format.line_spacing = 1.2
    r = par.add_run(TITRE)
    _set_font(r, FONT, 19, bold=True, color=BLUE)

    sig = d.add_table(rows=1, cols=2)
    sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    R._fix_widths(sig, [7.75, 7.75])
    for i, (head, names) in enumerate((('Réalisé par :', ETUDIANTS), ('Encadré par :', [ENCADRANTE]))):
        c = sig.rows[0].cells[i]
        c.width = Cm(7.7)
        par = c.paragraphs[0]
        par.paragraph_format.space_before = Pt(46)
        par.alignment = J.LEFT if i == 0 else J.RIGHT
        r = par.add_run(head)
        _set_font(r, FONT, 13, bold=True, italic=True)
        for n in names:
            par = c.add_paragraph()
            par.alignment = J.LEFT if i == 0 else J.RIGHT
            par.paragraph_format.space_after = Pt(0)
            r = par.add_run(('M. ' if i == 0 else '') + n)
            _set_font(r, FONT, 13)

    line(f'Année universitaire : {ANNEE}', 13, bold=True, before=80)


# =============================================================================
def pages_preliminaires(R, toc, figs, tabs):
    # Les pages préliminaires sont numérotées en chiffres romains.
    R.new_section(numbering='lowerRoman', start=1, footer='page')
    d = R.doc
    d.add_paragraph('Dédicaces', style='Titre preliminaire')
    for author, text in (
        ('Wassim', "À mes chers parents, pour leur amour, leurs sacrifices et leur soutien inconditionnel "
                   "tout au long de mon parcours. À mes frères et sœurs, à toute ma famille, "
                   "et à mes amis qui m'ont toujours encouragé. Que ce travail soit le témoignage "
                   "de ma profonde reconnaissance."),
        ('Omar', "À mes parents, source inépuisable de tendresse, de patience et d'encouragements. "
                 "À ma famille et à tous mes amis, pour leur présence dans les moments difficiles "
                 "comme dans les plus heureux. Je vous dédie ce modeste travail."),
    ):
        par = d.add_paragraph()
        par.paragraph_format.space_before = Pt(30)
        par.alignment = J.JUSTIFY
        r = par.add_run(text)
        _set_font(r, FONT, 13, italic=True)
        par = d.add_paragraph()
        par.alignment = J.RIGHT
        r = par.add_run(author)
        _set_font(r, FONT, 13, bold=True, italic=True)
    R.page_break()

    d.add_paragraph('Remerciements', style='Titre preliminaire')
    R.p(f"Avant d'entamer ce rapport, nous tenons à exprimer notre profonde gratitude à notre encadrante, "
        f"**{ENCADRANTE}**, pour la qualité de son encadrement, la pertinence de ses conseils, sa disponibilité "
        "et la confiance qu'elle nous a accordée tout au long de la réalisation de ce projet.")
    R.p("Nous remercions également l'ensemble du corps enseignant de notre établissement pour la formation "
        "de qualité dont nous bénéficions durant notre cycle d'ingénieur, ainsi que les membres du jury "
        "qui ont accepté d'évaluer ce travail.")
    R.p("Enfin, nous adressons nos sincères remerciements à nos familles et à nos camarades pour leur soutien "
        "et leurs encouragements constants.")
    R.page_break()

    d.add_paragraph('Table des matières', style='Titre preliminaire')
    R.toc_field(toc)
    R.page_break()
    d.add_paragraph('Liste des figures', style='Titre preliminaire')
    R.list_field('fig', figs)
    R.page_break()
    d.add_paragraph('Liste des tableaux', style='Titre preliminaire')
    R.list_field('tab', tabs)
    R.page_break()
    d.add_paragraph('Liste des abréviations', style='Titre preliminaire')
    abbr = [('API', 'Application Programming Interface'), ('CA', "Chiffre d'Affaires"),
            ('CIN', "Carte d'Identité Nationale"), ('CRUD', 'Create, Read, Update, Delete'),
            ('DSS', 'Diagramme de Séquence Système'), ('ERP', 'Enterprise Resource Planning'),
            ('GPS', 'Global Positioning System'), ('HTTP', 'HyperText Transfer Protocol'),
            ('JSON-RPC', 'JavaScript Object Notation – Remote Procedure Call'),
            ('KPI', 'Key Performance Indicator'), ('LGPL', 'GNU Lesser General Public License'),
            ('MVC', 'Modèle – Vue – Contrôleur'), ('ORM', 'Object-Relational Mapping'),
            ('OWL', 'Odoo Web Library'), ('PGI', 'Progiciel de Gestion Intégré'),
            ('RG', 'Règle de Gestion'), ('SGBD', 'Système de Gestion de Bases de Données'),
            ('SQL', 'Structured Query Language'), ('TND', 'Dinar tunisien'),
            ('UML', 'Unified Modeling Language'), ('VTC', 'Véhicule de Transport avec Chauffeur'),
            ('XML', 'eXtensible Markup Language')]
    t = d.add_table(rows=0, cols=2)
    for a, b in abbr:
        cells = t.add_row().cells
        cells[0].width, cells[1].width = Cm(3.5), Cm(12)
        for c, txt, bold in ((cells[0], a, True), (cells[1], b, False)):
            par = c.paragraphs[0]
            par.paragraph_format.space_after = Pt(1)
            par.paragraph_format.line_spacing = 1.2
            r = par.add_run(txt)
            _set_font(r, FONT, 12, bold=bold)


# =============================================================================
def introduction_generale(R):
    R.new_section(header_text='Introduction générale', numbering='decimal', start=1)
    R.doc.add_heading('Introduction générale', level=1)
    R.toc.append((1, 'Introduction générale'))
    R.p("La mobilité urbaine connaît depuis une quinzaine d'années une transformation profonde. "
        "L'apparition de plateformes numériques de réservation de véhicules avec chauffeur (VTC), "
        "popularisées par **Uber** puis par des acteurs comme **Bolt** ou **inDrive**, a modifié la manière "
        "dont les citoyens se déplacent : la course se commande en quelques secondes, son prix est connu "
        "à l'avance, le chauffeur est choisi automatiquement et la qualité du service est évaluée "
        "après chaque trajet.")
    R.p("En Tunisie, le transport de personnes par taxi reste encore largement géré de manière traditionnelle : "
        "prise en charge dans la rue ou par téléphone, suivi manuel des véhicules et des chauffeurs, "
        "absence d'historique fiable et de statistiques. Les sociétés de taxi et les exploitants de flottes "
        "ont pourtant besoin d'outils pour centraliser l'information, réduire le temps d'attente des clients, "
        "répartir équitablement les courses entre les chauffeurs et suivre leur chiffre d'affaires.")
    R.p("C'est dans ce contexte que s'inscrit notre projet, réalisé dans le cadre du module "
        "**Progiciels de Gestion Intégrés (ERP)** de la troisième année du cycle de formation des ingénieurs. "
        "Il consiste à **concevoir et réaliser un module Odoo 18, nommé `vtc_management`, permettant de gérer "
        "une plateforme de transport de type Uber** : les véhicules et leurs documents, les chauffeurs, "
        "les clients, les catégories de service et leurs tarifs, ainsi que l'ensemble du cycle de vie d'une "
        "course, depuis la demande jusqu'au paiement et à l'évaluation, avec une affectation automatique "
        "du meilleur chauffeur disponible.")
    R.p("Le présent rapport est organisé en cinq chapitres :")
    R.bullets([
        "le **premier chapitre** présente le contexte général du projet, l'étude de l'existant, la solution "
        "proposée ainsi que la méthodologie de travail et la planification adoptées ;",
        "le **deuxième chapitre** introduit les notions d'ERP et présente la plateforme Odoo, son architecture "
        "et les raisons de son choix ;",
        "le **troisième chapitre** est consacré à l'analyse et à la spécification des besoins fonctionnels et "
        "non fonctionnels, modélisés par des diagrammes de cas d'utilisation et de séquence système ;",
        "le **quatrième chapitre** détaille la conception : architecture, diagramme de classes, modèle "
        "relationnel, règles de gestion, algorithmes, diagrammes de séquence, d'états et d'activité ;",
        "le **cinquième chapitre** décrit la réalisation : environnement de travail, déploiement, code "
        "significatif, interfaces de l'application et tests.",
    ])
    R.p("Nous clôturons ce rapport par une conclusion générale qui dresse le bilan du travail réalisé et "
        "présente les perspectives d'évolution de la solution.")


# =============================================================================
def chapitre1(R):
    R.h1('Contexte général du projet')
    R.h2('1.1 Introduction')
    R.p("Ce premier chapitre a pour objectif de situer le projet dans son cadre. Nous présentons d'abord le "
        "cadre du travail et le domaine du transport VTC, puis nous formulons la problématique. Nous menons "
        "ensuite une étude de l'existant afin d'en dégager les limites et de justifier la solution proposée. "
        "Nous terminons par la méthodologie de travail et la planification du projet.")

    R.h2('1.2 Cadre du projet')
    R.p("Ce projet est réalisé par **Wassim MAY** et **Omar TORKI**, élèves ingénieurs en troisième année, "
        f"sous l'encadrement de **{ENCADRANTE}**, dans le cadre du module « Progiciels de Gestion Intégrés "
        f"(ERP) » de l'année universitaire {ANNEE}. Il vise à mettre en pratique les connaissances acquises "
        "sur les ERP, et plus particulièrement sur le développement de modules métiers spécifiques sous Odoo, "
        "à travers un cas concret et actuel : la gestion d'une plateforme de transport avec chauffeur.")

    R.h2('1.3 Présentation du domaine : le transport VTC')
    R.h3('1.3.1 Définition')
    R.p("Un **VTC (Véhicule de Transport avec Chauffeur)** désigne un service de transport de personnes "
        "assuré par un chauffeur professionnel, sur réservation préalable, généralement via une application "
        "ou une centrale de réservation. Contrairement au taxi classique hélé dans la rue, la course VTC est "
        "commandée à l'avance, son prix est calculé selon une grille tarifaire connue (prise en charge, "
        "distance, durée) et le chauffeur est affecté par la plateforme.")
    R.h3('1.3.2 Fonctionnement d\'une plateforme VTC')
    R.p("Une plateforme VTC joue le rôle d'intermédiaire entre trois parties : le **client** (passager), "
        "le **chauffeur** (avec son véhicule) et l'**exploitant** de la plateforme, qui fixe les tarifs, "
        "gère la flotte et perçoit une commission sur chaque course. La figure 1.1 résume ce fonctionnement.")
    R.figure(fig('principe_vtc.png'), 'Principe de fonctionnement d\'une plateforme VTC', 15)
    R.p("Le cycle de vie type d'une course comporte les étapes suivantes : la demande du client, le calcul du "
        "prix estimé, l'affectation d'un chauffeur disponible (le « dispatch »), la prise en charge, le trajet, "
        "la fin de course avec le calcul du prix définitif, le paiement, puis l'évaluation mutuelle.")
    R.h3('1.3.3 Le contexte tunisien')
    R.p("En Tunisie, le transport urbain de personnes repose principalement sur les taxis individuels, "
        "dont la tarification réglementée prévoit notamment une majoration de nuit, et sur les « louages » pour "
        "les trajets interurbains. Des applications de réservation comme Bolt ou inDrive sont présentes dans "
        "le Grand Tunis, ce qui montre l'intérêt du public pour la commande de courses par voie numérique. "
        "En revanche, de nombreuses sociétés de taxi et exploitants de flottes ne disposent pas d'un outil "
        "de gestion interne : la planification se fait par téléphone, sur papier ou sur des tableurs.")

    R.h2('1.4 Problématique')
    R.p("Un exploitant qui souhaite gérer une flotte de véhicules et de chauffeurs sur le modèle d'Uber "
        "se heurte à plusieurs difficultés :")
    R.bullets([
        "**dispersion de l'information** : les données sur les véhicules, les chauffeurs, les clients et les "
        "courses sont réparties entre plusieurs supports, sans historique centralisé ;",
        "**affectation manuelle des courses** : l'opérateur doit savoir quels chauffeurs sont disponibles, "
        "où ils se trouvent et quel véhicule ils conduisent, ce qui allonge le temps d'attente du client ;",
        "**tarification non homogène** : le prix dépend de l'opérateur, sans règles claires (tarif minimum, "
        "majoration de nuit, catégorie de véhicule) ;",
        "**absence de contrôle réglementaire** : un chauffeur au permis expiré ou un véhicule dont "
        "l'assurance ou la visite technique est échue peut être envoyé chez un client ;",
        "**pilotage difficile** : il n'existe pas d'indicateurs fiables (chiffre d'affaires, commissions, "
        "note des chauffeurs, activité par catégorie et par jour).",
    ])
    R.p("La question à laquelle répond ce projet est donc la suivante : **comment fournir à un exploitant de "
        "taxis/VTC un outil intégré, fiable et évolutif, qui centralise la gestion de la flotte, des chauffeurs, "
        "des clients et des courses, automatise la tarification et l'affectation des chauffeurs, et offre des "
        "tableaux de bord de pilotage ?**")

    R.h2("1.5 Étude de l'existant")
    R.p("L'étude de l'existant consiste à analyser les solutions déjà disponibles afin d'en retenir les bonnes "
        "pratiques et d'en identifier les limites par rapport à notre besoin.")
    R.h3('1.5.1 Gestion traditionnelle des taxis')
    R.p("Dans une centrale de taxis traditionnelle, l'opérateur reçoit les appels, note la demande et contacte "
        "par radio ou par téléphone un chauffeur supposé disponible. Le suivi des véhicules (assurance, "
        "visite technique) et des chauffeurs se fait sur des registres ou des tableurs. Cette organisation est "
        "simple à mettre en place, mais elle ne permet ni traçabilité, ni statistiques, ni contrôle "
        "automatique des règles de gestion.")
    R.h3('1.5.2 Les applications VTC grand public')
    R.p("**Uber**, fondée en 2009 à San Francisco, est la référence mondiale du secteur : commande par "
        "application mobile, géolocalisation en temps réel, prix calculé à l'avance et modulé selon la demande, "
        "paiement intégré et notation réciproque. **Bolt**, d'origine estonienne, propose un modèle proche avec "
        "des commissions généralement plus faibles pour les chauffeurs. **inDrive** se distingue par un "
        "principe de prix négocié : le passager propose un prix que les chauffeurs acceptent ou contre-proposent.")
    R.p("Ces solutions sont très abouties, mais ce sont des **services fermés** : un exploitant local ne peut ni "
        "les adapter à ses propres règles, ni les intégrer à sa gestion (comptabilité, ressources humaines), "
        "et il dépend entièrement de la plateforme et de ses commissions.")
    R.h3('1.5.3 Le module « Flotte » d\'Odoo')
    R.p("Odoo propose en standard une application **Flotte** (`fleet`) qui gère les véhicules d'une entreprise : "
        "contrats, coûts, kilométrage, services. Elle est orientée gestion du parc automobile interne et ne "
        "couvre pas la notion de course, de client, de tarification ou d'affectation des chauffeurs.")
    R.h3('1.5.4 Synthèse comparative')
    R.table('Comparaison des solutions existantes',
            ['Critère', 'Centrale traditionnelle', 'Uber / Bolt', 'inDrive', 'Odoo Flotte', 'Solution proposée'],
            [['Gestion des véhicules', 'Manuelle', 'Oui', 'Oui', 'Oui', 'Oui'],
             ['Gestion des chauffeurs', 'Manuelle', 'Oui', 'Oui', 'Partielle', 'Oui'],
             ['Cycle de vie des courses', 'Non', 'Oui', 'Oui', 'Non', 'Oui'],
             ['Tarification automatique', 'Non', 'Oui', 'Négociée', 'Non', 'Oui'],
             ['Affectation automatique', 'Non', 'Oui', 'Par enchères', 'Non', 'Oui'],
             ['Contrôle des documents', 'Manuel', 'Oui', 'Oui', 'Partiel', 'Oui'],
             ['Tableaux de bord', 'Non', 'Interne', 'Interne', 'Oui', 'Oui'],
             ['Personnalisable par l\'exploitant', '—', 'Non', 'Non', 'Oui', 'Oui'],
             ['Intégration ERP', 'Non', 'Non', 'Non', 'Oui', 'Oui'],
             ['Coût de licence', 'Faible', 'Commission', 'Commission', 'Libre (Community)', 'Libre (LGPL-3)']],
            widths=[3.4, 2.4, 2.1, 2.0, 2.3, 2.6], size=9.5, align_center_cols=(1, 2, 3, 4, 5), first_col_bold=True)
    R.h3('1.5.5 Critique de l\'existant')
    R.p("Il ressort de cette étude que les solutions grand public sont fonctionnellement riches mais fermées, "
        "et que les outils de gestion génériques ne couvrent pas le métier du transport à la demande. "
        "Aucune ne permet à un exploitant tunisien de disposer, à moindre coût, d'un outil **adapté à ses "
        "règles** (tarifs en dinars au millime près, majoration de nuit, zones du Grand Tunis, contrôle de "
        "la CIN, du permis, de l'assurance et de la visite technique) et **intégré à un ERP**.")

    R.h2('1.6 Solution proposée')
    R.p("Nous proposons de développer un module Odoo 18 spécifique, `vtc_management`, qui transforme Odoo en "
        "back-office d'une plateforme VTC. Ses principales fonctionnalités sont :")
    R.bullets([
        "la gestion des **catégories de service** (Eco, Confort, Van) et de leurs **grilles tarifaires** ;",
        "la gestion de la **flotte** : véhicules, immatriculation, documents (assurance, visite technique), statut ;",
        "la gestion des **chauffeurs** : CIN, permis, zone, disponibilité, commission, statistiques et note ;",
        "la gestion des **clients** et de leur historique de courses ;",
        "la gestion du **cycle de vie des courses** avec calcul automatique du prix (tarif minimum, "
        "majoration de nuit) et de la commission de la plateforme ;",
        "l'**affectation automatique** du meilleur chauffeur disponible (zone, note, charge de travail) ;",
        "un **tableau de bord**, des **analyses** (graphiques, tableaux croisés) et deux **rôles** d'utilisateurs.",
    ])
    R.p("S'appuyer sur Odoo permet de bénéficier d'un socle éprouvé (authentification, droits d'accès, "
        "interface web, historique des modifications, base PostgreSQL) et d'ouvrir la voie à une intégration "
        "avec les autres applications de l'ERP (facturation, comptabilité, ressources humaines).")

    R.h2('1.7 Méthodologie de travail')
    R.h3('1.7.1 Choix de la méthodologie')
    R.p("Le choix d'une méthodologie de développement conditionne l'organisation du travail. Le tableau 1.2 "
        "compare trois approches couramment utilisées.")
    R.table('Comparaison des méthodologies de développement',
            ['Méthodologie', 'Principe', 'Avantages', 'Limites'],
            [['Cascade', 'Phases séquentielles : analyse, conception, codage, tests',
              'Simple, documentation complète', 'Peu de retours avant la fin ; changements coûteux'],
             ['2TUP', 'Processus unifié en Y : branches fonctionnelle et technique',
              'Bonne séparation métier/technique', 'Lourd pour une petite équipe'],
             ['Scrum', 'Itérations courtes (sprints) produisant un incrément utilisable',
              'Adaptabilité, retours fréquents, visibilité', 'Exige de la discipline et des réunions régulières']],
            widths=[2.6, 4.6, 4.2, 4.2], size=10, first_col_bold=True)
    R.p("Nous avons retenu **Scrum**, adapté à une équipe de deux personnes : les besoins ont été affinés au fil "
        "des séances avec l'encadrante, et chaque sprint de deux semaines a produit une version installable "
        "du module. La figure 1.2 illustre le processus suivi.")
    R.figure(fig('scrum.png'), 'Processus Scrum adopté', 15.5)
    R.h3('1.7.2 Répartition des rôles')
    R.table('Rôles Scrum dans le projet',
            ['Rôle', 'Personne', 'Responsabilités'],
            [['Product Owner', ENCADRANTE, 'Exprime le besoin, valide les incréments lors des revues'],
             ['Scrum Master', 'Wassim MAY', 'Organise les sprints, lève les obstacles, suit l\'avancement'],
             ['Équipe de développement', 'Wassim MAY, Omar TORKI',
              'Analyse, conception UML, développement Odoo, tests, rédaction']],
            widths=[3.8, 4.0, 7.7], size=10.5, first_col_bold=True)
    R.h3('1.7.3 Langage de modélisation')
    R.p("Pour la modélisation, nous utilisons **UML (Unified Modeling Language)**, langage standard de l'OMG. "
        "Nous mobilisons les diagrammes de cas d'utilisation et de séquence système pour l'analyse, et les "
        "diagrammes de classes, de séquence détaillés, d'états-transitions, d'activité et de déploiement pour "
        "la conception.")

    R.h2('1.8 Planification du projet')
    R.p("Le projet s'est déroulé sur environ neuf semaines. Le diagramme de Gantt de la figure 1.3 présente "
        "l'enchaînement des tâches et des sprints.")
    R.figure(fig('gantt.png'), 'Diagramme de Gantt du projet', 15.5)
    R.h2('1.9 Conclusion')
    R.p("Dans ce chapitre, nous avons présenté le cadre du projet et le domaine du transport VTC, formulé la "
        "problématique, analysé les solutions existantes et proposé une solution sous la forme d'un module Odoo "
        "dédié. Nous avons enfin justifié le choix de la méthodologie Scrum et présenté la planification. "
        "Le chapitre suivant présente les ERP et la plateforme Odoo sur laquelle repose notre solution.")


# =============================================================================
def chapitre2(R):
    R.h1('Les ERP et la plateforme Odoo')
    R.h2('2.1 Introduction')
    R.p("Notre solution étant un module d'ERP, il est nécessaire de rappeler ce qu'est un progiciel de gestion "
        "intégré, de comparer les principales solutions du marché, puis de présenter Odoo, son architecture "
        "technique et la structure d'un module.")
    R.h2('2.2 Les progiciels de gestion intégrés (ERP)')
    R.h3('2.2.1 Définition')
    R.p("Un **ERP (Enterprise Resource Planning)**, ou **PGI (Progiciel de Gestion Intégré)** en français, est "
        "un logiciel qui intègre dans un même système l'ensemble des fonctions de gestion d'une entreprise : "
        "ventes, achats, stocks, comptabilité, ressources humaines, production, relation client, etc. "
        "Toutes les applications partagent une **base de données unique**, ce qui garantit la cohérence des "
        "informations et supprime les ressaisies.")
    R.h3('2.2.2 Caractéristiques')
    R.bullets([
        "**unicité de la base de données** : une information n'est saisie qu'une seule fois ;",
        "**modularité** : l'entreprise installe uniquement les modules dont elle a besoin ;",
        "**intégration** : les modules communiquent entre eux (une vente génère une facture, une écriture comptable…) ;",
        "**paramétrage et extensibilité** : le progiciel s'adapte aux processus métiers, par configuration ou "
        "par développement de modules spécifiques ;",
        "**gestion des droits** : chaque utilisateur accède uniquement aux fonctions de son rôle.",
    ])
    R.h3('2.2.3 Avantages et limites')
    R.table('Avantages et limites des ERP',
            ['Avantages', 'Limites'],
            [['Cohérence et unicité des données', 'Coût et durée de mise en œuvre parfois élevés'],
             ['Meilleure traçabilité et pilotage (tableaux de bord)', 'Nécessité de former les utilisateurs'],
             ['Automatisation des processus', 'Adaptation des processus de l\'entreprise au progiciel'],
             ['Réduction des ressaisies et des erreurs', 'Dépendance vis-à-vis de l\'éditeur ou de l\'intégrateur'],
             ['Évolutivité par ajout de modules', 'Complexité des développements spécifiques']],
            widths=[7.75, 7.75], size=10.5)
    R.h2('2.3 Comparaison de quelques ERP')
    R.table('Comparaison de quelques ERP du marché',
            ['ERP', 'Éditeur / licence', 'Technologies', 'Cible', 'Personnalisation'],
            [['Odoo', 'Odoo S.A. — Community (LGPL-3) / Enterprise', 'Python, PostgreSQL, JavaScript (OWL)',
              'TPE à grandes entreprises', 'Très forte (modules)'],
             ['SAP S/4HANA', 'SAP — propriétaire', 'ABAP, base SAP HANA', 'Grandes entreprises',
              'Forte mais coûteuse'],
             ['Microsoft Dynamics 365', 'Microsoft — propriétaire (SaaS)', '.NET, Azure', 'PME et grands comptes',
              'Forte'],
             ['ERPNext', 'Frappe — GPL-3', 'Python (Frappe), MariaDB', 'PME', 'Forte'],
             ['Dolibarr', 'Association — GPL-3', 'PHP, MySQL', 'TPE / PME', 'Moyenne']],
            widths=[2.6, 3.9, 3.4, 2.9, 2.7], size=9.5, first_col_bold=True)
    R.h2('2.4 Présentation d\'Odoo')
    R.h3('2.4.1 Historique et éditions')
    R.p("Odoo a été créé en 2005 par Fabien Pinckaers sous le nom de **TinyERP**, devenu **OpenERP** en 2009, "
        "puis **Odoo** en 2014. Il est édité par la société belge Odoo S.A. et existe en deux éditions : "
        "**Community**, libre et gratuite (licence LGPL-3), et **Enterprise**, payante, qui ajoute des modules "
        "et services supplémentaires. Une nouvelle version majeure paraît chaque année ; nous utilisons la "
        "**version 18**, sortie en octobre 2024.")
    R.h3('2.4.2 Architecture technique')
    R.p("Odoo repose sur une architecture **trois tiers** (figure 2.1) : la couche présentation est le client "
        "web exécuté dans le navigateur (framework JavaScript OWL), la couche application est le serveur "
        "Odoo écrit en Python, et la couche données est le SGBD **PostgreSQL**, complété par un « filestore » "
        "pour les fichiers.")
    R.figure(fig('architecture_odoo.png'), 'Architecture trois tiers d\'Odoo', 11.5)
    R.h3('2.4.3 Le modèle MVC et l\'ORM')
    R.p("Le développement sous Odoo suit le patron **Modèle – Vue – Contrôleur** (figure 2.2) :")
    R.bullets([
        "le **modèle** est une classe Python héritant de `models.Model` ; l'**ORM** d'Odoo la transforme "
        "automatiquement en table PostgreSQL et génère les requêtes SQL ;",
        "la **vue** est décrite en XML (liste, formulaire, kanban, recherche, graphique, pivot) ;",
        "le **contrôleur** regroupe les actions, les menus et les méthodes métier déclenchées par les boutons.",
    ])
    R.figure(fig('mvc_odoo.png'), 'Le patron MVC appliqué à Odoo', 15.5)
    R.p("L'ORM offre des mécanismes puissants que nous exploitons largement : **champs calculés** "
        "(`compute`, stockés ou non), **contraintes** Python (`@api.constrains`) et SQL (`_sql_constraints`), "
        "**héritage** de modèles (`_inherit`), **séquences**, **suivi des modifications** (`mail.thread`) et "
        "**droits d'accès** par groupe d'utilisateurs.")
    R.h3('2.4.4 Structure d\'un module Odoo')
    R.p("Un module Odoo est un paquet Python décrit par un fichier manifeste `__manifest__.py` (nom, version, "
        "dépendances, fichiers de données) et organisé en dossiers conventionnels : `models` (logique métier), "
        "`views` (interfaces XML), `security` (groupes et droits), `data` (données initiales et de "
        "démonstration), `static` (icône, ressources web) et `tests` (tests automatisés).")
    R.h2('2.5 Justification du choix d\'Odoo')
    R.bullets([
        "**licence libre** (édition Community) : aucun coût de licence pour l'exploitant ;",
        "**framework de développement rapide** : l'ORM et les vues XML réduisent fortement la quantité de code ;",
        "**richesse fonctionnelle** : facturation, comptabilité, RH, site web… intégrables à terme ;",
        "**interface web moderne et responsive**, utilisable sur ordinateur comme sur tablette ;",
        "**communauté active** et documentation officielle complète ;",
        "**adéquation pédagogique** : Odoo est l'ERP étudié dans le cadre du module.",
    ])
    R.h2('2.6 Conclusion')
    R.p("Ce chapitre a présenté les concepts fondamentaux des ERP, comparé plusieurs solutions et décrit "
        "l'architecture d'Odoo ainsi que la structure de ses modules. Ces éléments justifient notre choix "
        "technologique. Le chapitre suivant spécifie les besoins de notre plateforme VTC.")


# =============================================================================
def desc_uc(R, caption, rows):
    R.table(caption, ['Rubrique', 'Description'], rows, widths=[3.6, 11.9], size=10, first_col_bold=True,
            header_fill='1F3864')


def chapitre3(R):
    R.h1('Analyse et spécification des besoins')
    R.h2('3.1 Introduction')
    R.p("L'analyse des besoins est une étape déterminante : elle définit précisément ce que le système doit "
        "faire et sous quelles contraintes. Dans ce chapitre, nous identifions les acteurs, nous exprimons les "
        "besoins fonctionnels et non fonctionnels, nous présentons le backlog produit, puis nous modélisons les "
        "besoins à l'aide des diagrammes de cas d'utilisation et de séquence système.")
    R.h2('3.2 Identification des acteurs')
    R.p("Un acteur représente un rôle joué par une entité externe (personne ou système) qui interagit "
        "directement avec le système. Le tableau 3.1 présente les acteurs de notre application.")
    R.table('Acteurs du système',
            ['Acteur', 'Type', 'Description'],
            [['Opérateur', 'Principal', 'Agent d\'exploitation (dispatcher) : enregistre les clients et les courses, '
              'affecte les chauffeurs, suit le déroulement des courses et consulte le tableau de bord.'],
             ['Administrateur', 'Principal', 'Responsable de la plateforme : hérite des droits de l\'opérateur et gère '
              'en plus les véhicules, les chauffeurs, les catégories et tarifs, les zones, les commissions et '
              'les utilisateurs.'],
             ['Google Maps', 'Secondaire', 'Service externe utilisé pour afficher l\'itinéraire entre le point de '
              'départ et la destination.']],
            widths=[3.0, 2.3, 10.2], size=10.5, first_col_bold=True)
    R.p("Le client et le chauffeur ne sont pas des utilisateurs directs du back-office dans cette version : "
        "leurs données sont gérées par l'opérateur et l'administrateur. Les applications mobiles qui leur "
        "seront destinées constituent une perspective du projet.")
    R.h2('3.3 Besoins fonctionnels')
    R.p("Les besoins fonctionnels expriment les services que le système doit offrir. Notre module doit permettre :")
    for title, items in (
        ("**BF1 – Gestion des catégories et des tarifs** :", [
            "créer, modifier et ordonner les catégories de service (Eco, Confort, Van…) ;",
            "définir pour chacune la prise en charge, le prix au kilomètre, le prix à la minute, le tarif minimum, "
            "la majoration de nuit (en %) et le nombre de places."]),
        ("**BF2 – Gestion des véhicules** :", [
            "enregistrer un véhicule (immatriculation unique, marque, modèle, année, couleur, photo, catégorie) ;",
            "suivre les dates de fin d'assurance et de visite technique et signaler les documents expirés ;",
            "affecter le véhicule à un chauffeur, le mettre en maintenance ou le remettre en service, l'archiver."]),
        ("**BF3 – Gestion des chauffeurs** :", [
            "enregistrer un chauffeur (CIN, téléphone, permis et date d'expiration, zone, taux de commission) ;",
            "gérer sa disponibilité (en ligne, hors ligne, en course) et le suspendre ou le réactiver ;",
            "consulter ses statistiques : nombre de courses, chiffre d'affaires, gains nets et note moyenne."]),
        ("**BF4 – Gestion des clients** :", [
            "enregistrer un client (nom, téléphone unique, email, adresse favorite) ;",
            "consulter son historique, le total dépensé et la date de sa dernière course."]),
        ("**BF5 – Gestion des courses** :", [
            "créer une course (client, départ, destination, zones, catégorie, passagers, distance, durée) ;",
            "calculer automatiquement le prix (tarif minimum et majoration de nuit) ;",
            "affecter un chauffeur manuellement ou automatiquement ;",
            "démarrer, terminer ou annuler une course, enregistrer la note et le commentaire du client ;",
            "calculer la commission de la plateforme et la part du chauffeur ;",
            "afficher l'itinéraire dans Google Maps."]),
        ("**BF6 – Pilotage** :", [
            "consulter un tableau de bord par catégorie (courses en attente, en cours, terminées, véhicules "
            "disponibles, chiffre d'affaires, commissions) ;",
            "analyser les courses par graphique et tableau croisé dynamique (par jour, chauffeur, catégorie, zone)."]),
        ("**BF7 – Sécurité** :", [
            "s'authentifier et accéder uniquement aux fonctions autorisées par son rôle (Opérateur ou Administrateur)."]),
    ):
        R.p(title, indent=False, space_after=0)
        R.bullets(items)
    R.h2('3.4 Besoins non fonctionnels')
    R.bullets([
        "**Ergonomie** : interface en français, claire et homogène, respectant les standards d'Odoo (vues liste, "
        "formulaire, kanban), avec codes couleur selon les statuts ;",
        "**Fiabilité et intégrité** : les règles de gestion sont vérifiées par des contraintes côté serveur et "
        "côté base de données (unicité, valeurs positives) ;",
        "**Sécurité** : authentification obligatoire et droits d'accès différenciés par groupe ;",
        "**Traçabilité** : historique des changements de statut et des affectations (chatter Odoo) ;",
        "**Performance** : agrégations réalisées en base (`_read_group`) pour le tableau de bord ;",
        "**Portabilité et déploiement** : application conteneurisée avec Docker Compose, accessible depuis "
        "n'importe quel navigateur récent ;",
        "**Maintenabilité** : code structuré selon les conventions Odoo, commenté et couvert par des tests "
        "automatisés.",
    ])
    R.h2('3.5 Backlog produit')
    R.p("Le backlog produit regroupe les fonctionnalités sous forme de récits utilisateurs (« user stories »), "
        "priorisés selon la méthode MoSCoW et répartis sur trois sprints.")
    R.table('Backlog produit',
            ['ID', 'En tant que…', 'je veux…', 'Priorité', 'Sprint'],
            [['US1', 'Administrateur', 'gérer les catégories et leurs tarifs', 'Must', '1'],
             ['US2', 'Administrateur', 'gérer les véhicules et leurs documents', 'Must', '1'],
             ['US3', 'Administrateur', 'gérer les chauffeurs (CIN, permis, commission)', 'Must', '1'],
             ['US4', 'Opérateur', 'mettre un chauffeur en ligne / hors ligne', 'Must', '1'],
             ['US5', 'Opérateur', 'gérer les clients et consulter leur historique', 'Must', '2'],
             ['US6', 'Opérateur', 'créer une course et connaître son prix', 'Must', '2'],
             ['US7', 'Opérateur', 'faire avancer une course (accepter, démarrer, terminer, annuler)', 'Must', '2'],
             ['US8', 'Opérateur', 'enregistrer la note et l\'avis du client', 'Should', '2'],
             ['US9', 'Opérateur', 'affecter automatiquement le meilleur chauffeur', 'Must', '3'],
             ['US10', 'Opérateur', 'consulter un tableau de bord par catégorie', 'Should', '3'],
             ['US11', 'Administrateur', 'analyser le chiffre d\'affaires et les commissions', 'Should', '3'],
             ['US12', 'Administrateur', 'définir les rôles Opérateur / Administrateur', 'Must', '3'],
             ['US13', 'Opérateur', 'visualiser l\'itinéraire sur une carte', 'Could', '3'],
             ['US14', 'Administrateur', 'gérer les zones géographiques', 'Could', '3']],
            widths=[1.3, 3.0, 7.7, 1.8, 1.4], size=10, align_center_cols=(0, 3, 4))
    R.h2("3.6 Diagramme de cas d'utilisation global")
    R.p("La figure 3.1 présente la vue d'ensemble des fonctionnalités offertes à chaque acteur. "
        "L'administrateur hérite de tous les cas d'utilisation de l'opérateur (relation de généralisation), "
        "et tous les cas d'utilisation nécessitent une authentification préalable.")
    R.figure(fig('uc_global.png'), "Diagramme de cas d'utilisation global", 15.5)
    R.h2("3.7 Raffinement des cas d'utilisation")
    R.h3("3.7.1 Cas d'utilisation « Gérer les courses »")
    R.figure(fig('uc_courses.png'), "Diagramme de cas d'utilisation « Gérer les courses »", 15.5)
    desc_uc(R, 'Description textuelle du cas « Créer une course et affecter un chauffeur »', [
        ['Acteur', 'Opérateur'],
        ['Objectif', 'Enregistrer la demande d\'un client et lui affecter le chauffeur le plus adapté.'],
        ['Pré-conditions', 'L\'opérateur est authentifié ; le client et la catégorie existent.'],
        ['Post-conditions', 'La course est à l\'état « Acceptée » ; le chauffeur est « En course ».'],
        ['Scénario nominal', ['1. L\'opérateur clique sur « Nouvelle course ».',
                              '2. Il saisit le client, le départ, la destination, les zones, la catégorie, '
                              'le nombre de passagers, la distance et la durée estimées.',
                              '3. Le système calcule et affiche le prix (tarif minimum, majoration de nuit).',
                              '4. L\'opérateur enregistre ; le système attribue une référence RIDE/AAAA/NNNNN.',
                              '5. L\'opérateur clique sur « Affectation automatique ».',
                              '6. Le système sélectionne le meilleur véhicule disponible et son chauffeur, '
                              'passe la course à « Acceptée » et le chauffeur à « En course ».']],
        ['Scénarios alternatifs', ['5a. L\'opérateur choisit lui-même le chauffeur et le véhicule puis clique sur '
                                   '« Accepter » ; le système vérifie le permis, les documents et la disponibilité.']],
        ['Exceptions', ['E1. Aucun chauffeur disponible : message « Aucun chauffeur disponible pour la catégorie… ».',
                        'E2. Passagers supérieurs au nombre de places : message d\'erreur, enregistrement refusé.',
                        'E3. Véhicule n\'appartenant pas au chauffeur ou d\'une autre catégorie : enregistrement refusé.']],
    ])
    desc_uc(R, 'Description textuelle du cas « Terminer une course »', [
        ['Acteur', 'Opérateur'],
        ['Objectif', 'Clôturer une course et calculer les montants définitifs.'],
        ['Pré-conditions', 'La course est à l\'état « En cours ».'],
        ['Post-conditions', 'Course « Terminée » ; véhicule « Disponible » ; chauffeur « En ligne » dans la zone '
                            'd\'arrivée ; statistiques mises à jour.'],
        ['Scénario nominal', ['1. L\'opérateur ouvre la course et clique sur « Terminer ».',
                              '2. Le système enregistre l\'heure de fin et, si la durée n\'était pas saisie, '
                              'calcule la durée réelle.',
                              '3. Le système recalcule le prix, la commission et la part du chauffeur.',
                              '4. Le système libère le véhicule et le chauffeur.',
                              '5. L\'opérateur saisit la note (1 à 5 étoiles) et le commentaire du client.']],
        ['Exceptions', ['E1. La course n\'est pas « En cours » : message « Action impossible… ».']],
    ])
    R.h3("3.7.2 Cas d'utilisation « Gérer la flotte »")
    R.figure(fig('uc_flotte.png'), "Diagramme de cas d'utilisation « Gérer la flotte »", 14.5)
    desc_uc(R, 'Description textuelle du cas « Suspendre / réactiver un chauffeur »', [
        ['Acteur', 'Administrateur'],
        ['Objectif', 'Empêcher temporairement un chauffeur de recevoir des courses (sanction, documents…).'],
        ['Pré-conditions', 'L\'administrateur est authentifié ; le chauffeur n\'est pas « En course ».'],
        ['Post-conditions', 'Le chauffeur est « Suspendu » et n\'apparaît plus dans les candidats à l\'affectation.'],
        ['Scénario nominal', ['1. L\'administrateur ouvre la fiche du chauffeur.',
                              '2. Il clique sur « Suspendre » et confirme.',
                              '3. Le système passe le chauffeur à l\'état « Suspendu » et historise l\'action.',
                              '4. Pour lever la sanction, il clique sur « Réactiver » : le chauffeur passe '
                              '« Hors ligne ».']],
        ['Exceptions', ['E1. Le chauffeur est en course : message demandant de terminer ou d\'annuler la course.',
                        'E2. L\'utilisateur n\'est pas administrateur : le bouton n\'est pas affiché.']],
    ])
    R.h2('3.8 Diagrammes de séquence système')
    R.p("Le diagramme de séquence système (DSS) représente les échanges entre un acteur et le système, "
        "considéré comme une boîte noire, dans l'ordre chronologique.")
    R.h3('3.8.1 DSS « S\'authentifier »')
    R.figure(fig('ssd_auth.png'), 'Diagramme de séquence système « S\'authentifier »', 13)
    R.h3('3.8.2 DSS « Créer une course et l\'affecter automatiquement »')
    R.figure(fig('ssd_course.png'), 'Diagramme de séquence système « Créer et affecter une course »', 15.5)
    R.h3('3.8.3 DSS « Démarrer et terminer une course »')
    R.figure(fig('ssd_terminer.png'), 'Diagramme de séquence système « Démarrer et terminer une course »', 15.5)
    R.h2('3.9 Conclusion')
    R.p("Ce chapitre nous a permis de formaliser les besoins : acteurs, besoins fonctionnels et non "
        "fonctionnels, backlog produit et modélisation UML par les cas d'utilisation et les séquences système. "
        "Ces éléments constituent l'entrée de la phase de conception présentée au chapitre suivant.")


# =============================================================================
def chapitre4(R):
    R.h1('Conception')
    R.h2('4.1 Introduction')
    R.p("Après la spécification des besoins, la conception décrit **comment** le système sera construit. "
        "Nous présentons l'architecture générale et le déploiement, l'organisation du module, le diagramme de "
        "classes et le modèle relationnel, les règles de gestion et les algorithmes, puis la dynamique du "
        "système à travers les diagrammes de séquence, d'états-transitions et d'activité.")
    R.h2('4.2 Architecture générale et déploiement')
    R.p("L'application suit l'architecture trois tiers d'Odoo décrite au chapitre 2. Le déploiement repose sur "
        "**Docker Compose** : un conteneur exécute le serveur Odoo 18, un second exécute PostgreSQL 16 ; le code "
        "du module est monté dans le conteneur Odoo depuis le dépôt Git (dossier `/mnt/extra-addons`) et les "
        "données sont persistées dans des volumes Docker. La figure 4.1 présente le diagramme de déploiement.")
    R.figure(fig('deploiement.png'), 'Diagramme de déploiement', 15.5)
    R.h2('4.3 Organisation du module')
    R.p("Le module `vtc_management` respecte la structure standard d'un module Odoo. La figure 4.2 présente "
        "ses paquetages et leurs dépendances : les vues, la sécurité et les tests s'appuient sur les modèles, "
        "lesquels dépendent des modules standards `base` et `mail`.")
    R.figure(fig('paquetages.png'), 'Diagramme de paquetages du module vtc_management', 15.5)
    R.h2('4.4 Diagramme de classes')
    R.p("La figure 4.3 présente le diagramme de classes. Chaque classe correspond à un modèle Odoo (nom "
        "technique indiqué entre guillemets) ; les attributs précédés de « / » sont des attributs dérivés "
        "(champs calculés). Les classes Course, Chauffeur, Véhicule et Client héritent du mixin `mail.thread` "
        "qui fournit l'historique des modifications.")
    R.figure(fig('classes.png'), 'Diagramme de classes', 15.5)
    R.table('Description des classes',
            ['Classe', 'Rôle'],
            [['Zone (vtc.zone)', 'Zone géographique du Grand Tunis ; position courante des chauffeurs et zones '
              'de départ / d\'arrivée des courses.'],
             ['Catégorie (vtc.category)', 'Niveau de service et grille tarifaire ; porte la méthode '
              '`compute_fare()` et les indicateurs du tableau de bord.'],
             ['Véhicule (vtc.vehicle)', 'Véhicule de la flotte, rattaché à une catégorie et à un chauffeur ; '
              'suivi des documents et du statut.'],
             ['Chauffeur (vtc.driver)', 'Chauffeur professionnel : identité, permis, zone, disponibilité, '
              'commission et statistiques.'],
             ['Client (vtc.client)', 'Passager ; historique et montant total dépensé.'],
             ['Course (vtc.ride)', 'Classe centrale : trajet, affectation, prix, commission, avis et cycle '
              'de vie ; porte l\'algorithme d\'affectation automatique.']],
            widths=[4.3, 11.2], size=10.5, first_col_bold=True)
    R.h2('4.5 Modèle relationnel')
    R.p("L'ORM d'Odoo traduit chaque classe en une table PostgreSQL. En appliquant les règles de passage "
        "classique (chaque association « 1..* » devient une clé étrangère du côté « plusieurs »), nous obtenons "
        "le modèle logique suivant (clés primaires soulignées par convention, clés étrangères précédées de #) :")
    for line in [
        "**vtc_zone** (id, name, code, active)",
        "**vtc_category** (id, name, sequence, color, description, base_fare, price_per_km, price_per_min, "
        "min_fare, night_surcharge, seats, active)",
        "**vtc_driver** (id, name, phone, email, cin, license_number, license_expiry, #zone_id, state, "
        "commission_rate, active)",
        "**vtc_vehicle** (id, plate, brand, model, year, color, #category_id, #driver_id, insurance_expiry, "
        "inspection_expiry, state, active, display_label)",
        "**vtc_client** (id, name, phone, email, favorite_address, active)",
        "**vtc_ride** (id, name, #client_id, #category_id, #driver_id, #vehicle_id, #zone_id, #dropoff_zone_id, "
        "passenger_count, pickup, destination, distance_km, duration_min, request_date, start_date, end_date, "
        "is_night, price, commission_rate, commission_amount, driver_amount, payment_method, rating, feedback, "
        "cancel_reason, state)",
    ]:
        R.bullets([line])
    R.p("Le tableau 4.2 détaille le dictionnaire de données de la table centrale `vtc_ride`.")
    R.table('Dictionnaire de données de la table vtc_ride',
            ['Champ', 'Type', 'Contrainte / calcul', 'Description'],
            [['name', 'Char', 'séquence', 'Référence RIDE/AAAA/NNNNN'],
             ['client_id', 'Many2one', 'obligatoire', 'Client demandeur'],
             ['category_id', 'Many2one', 'obligatoire', 'Catégorie de service'],
             ['driver_id / vehicle_id', 'Many2one', 'cohérence chauffeur ↔ véhicule ↔ catégorie', 'Affectation'],
             ['zone_id / dropoff_zone_id', 'Many2one', '—', 'Zones de départ et d\'arrivée'],
             ['passenger_count', 'Integer', '1 ≤ n ≤ places', 'Nombre de passagers'],
             ['pickup / destination', 'Char', 'obligatoire', 'Adresses'],
             ['distance_km / duration_min', 'Float', '≥ 0', 'Distance et durée'],
             ['request_date', 'Datetime', 'défaut : maintenant', 'Date de la demande'],
             ['start_date / end_date', 'Datetime', 'lecture seule', 'Début et fin réels'],
             ['is_night', 'Boolean', 'calculé, stocké', 'Demande entre 21 h et 5 h (heure de Tunis)'],
             ['price', 'Float (3 déc.)', 'calculé, stocké', 'Prix en dinars'],
             ['commission_rate', 'Float', 'calculé, modifiable', 'Taux repris du chauffeur'],
             ['commission_amount / driver_amount', 'Float', 'calculés, stockés', 'Répartition du prix'],
             ['payment_method', 'Selection', 'espèces, carte, portefeuille', 'Mode de paiement'],
             ['rating / feedback', 'Selection / Text', 'course terminée', 'Avis du client'],
             ['state', 'Selection', 'demandée … terminée / annulée', 'Statut de la course']],
            widths=[4.2, 2.4, 4.3, 4.6], size=9.5)
    R.h2('4.6 Règles de gestion')
    R.table('Règles de gestion implémentées',
            ['Réf.', 'Règle', 'Mise en œuvre'],
            [['RG1', 'Prix = max(prise en charge + distance × prix/km + durée × prix/min, tarif minimum), '
              'majoré du pourcentage de nuit entre 21 h et 5 h (heure de Tunis).', '`compute_fare()`'],
             ['RG2', 'Une modification de la grille tarifaire ne modifie pas le prix des courses existantes.',
              'dépendances de `_compute_price`'],
             ['RG3', 'Un chauffeur ne peut passer « En ligne » que si son permis est valide, qu\'il n\'est pas '
              'suspendu et qu\'il dispose d\'un véhicule disponible.', '`action_go_online()`'],
             ['RG4', 'Un chauffeur ne peut avoir qu\'une seule course active (acceptée ou en cours).',
              'contrainte + statut « En course »'],
             ['RG5', 'Le véhicule d\'une course appartient au chauffeur et à la catégorie demandée.', 'contrainte'],
             ['RG6', 'Une course ne peut être acceptée si l\'assurance ou la visite technique est expirée.',
              '`action_accept()`'],
             ['RG7', 'Le nombre de passagers ne dépasse pas le nombre de places de la catégorie.', 'contrainte'],
             ['RG8', 'Seule une course terminée peut être notée (1 à 5).', 'contrainte'],
             ['RG9', 'Une course terminée ne peut pas être annulée ; l\'annulation libère chauffeur et véhicule.',
              '`action_cancel()`'],
             ['RG10', 'Commission = prix × taux ; part chauffeur = prix − commission.', '`_compute_amounts()`'],
             ['RG11', 'Immatriculation unique (normalisée en majuscules), CIN unique à 8 chiffres, téléphone '
              'client unique d\'au moins 8 chiffres, email valide.', 'contraintes SQL et Python'],
             ['RG12', 'À la fin d\'une course, le chauffeur se trouve dans la zone d\'arrivée.', '`action_finish()`'],
             ['RG13', 'Les transitions respectent l\'ordre Demandée → Acceptée → En cours → Terminée.',
              '`_ensure_state()`']],
            widths=[1.3, 10.0, 4.2], size=9.5, align_center_cols=(0,))
    R.h2('4.7 Algorithmes principaux')
    R.h3('4.7.1 Calcul du prix d\'une course')
    R.p("Le prix est calculé par la catégorie de la course selon la formule suivante, arrondie au millime "
        "(le dinar tunisien comptant 1 000 millimes) :")
    R.p("**Prix = max(PEC + d × P_km + t × P_min ; Tarif_min) × (1 + M_nuit / 100 si nuit)**", align=J.CENTER)
    R.p("où PEC est la prise en charge, d la distance en km, t la durée en minutes et M_nuit le pourcentage de "
        "majoration de nuit. Le tableau 4.4 donne quelques exemples avec les tarifs par défaut.")
    R.table('Exemples de calcul de prix (tarifs par défaut)',
            ['Catégorie', 'Distance', 'Durée', 'Période', 'Calcul', 'Prix (TND)'],
            [['Eco', '10 km', '20 min', 'Jour', '1 + 10 × 0,7 + 20 × 0,1 = 10,000', '10,000'],
             ['Eco', '1 km', '2 min', 'Jour', '1 + 0,7 + 0,2 = 1,900 < minimum 3,000', '3,000'],
             ['Eco', '10 km', '20 min', 'Nuit', '10,000 × 1,5', '15,000'],
             ['Confort', '18 km', '30 min', 'Jour', '2 + 18 × 1,0 + 30 × 0,15', '24,500'],
             ['Van', '14 km', '22 min', 'Jour', '3 + 14 × 1,3 + 22 × 0,2', '25,600']],
            widths=[2.0, 1.8, 1.7, 1.6, 6.0, 2.4], size=10, align_center_cols=(0, 1, 2, 3, 5))
    R.p("Avec un taux de commission de 20 %, une course Confort de 24,500 TND rapporte 4,900 TND à la plateforme "
        "et 19,600 TND au chauffeur.")
    R.h3('4.7.2 Affectation automatique du chauffeur (dispatch)')
    R.p("En l'absence de géolocalisation en temps réel, la proximité est approchée par la notion de **zone**. "
        "L'algorithme retenu est le suivant :")
    R.code("""
Algorithme AffectationAutomatique(course)
  Si course.statut ≠ « Demandée » Alors Erreur("Action impossible")
  candidats ← véhicules tels que
                 catégorie = course.catégorie  ET  statut = « Disponible »
                 ET chauffeur.statut = « En ligne »
                 ET documents du véhicule valides  ET  permis du chauffeur valide
  Si candidats est vide Alors Erreur("Aucun chauffeur disponible")
  Trier candidats selon la clé (croissante) :
        ( 0 si chauffeur.zone = course.zone_départ sinon 1,     -- proximité
          − chauffeur.note_moyenne,                             -- qualité
          chauffeur.nombre_courses,                             -- équité
          véhicule.id )                                         -- départage
  meilleur ← premier(candidats)
  course.chauffeur ← meilleur.chauffeur ; course.véhicule ← meilleur
  Accepter(course)     -- statut « Acceptée », chauffeur « En course »
Fin
""")
    R.p("Ce tri multicritère privilégie la proximité (temps d'attente du client), puis la qualité de service "
        "(note moyenne) et enfin l'équité entre chauffeurs (le moins sollicité est favorisé).")
    R.h2('4.8 Diagrammes de séquence détaillés')
    R.p("Contrairement aux DSS, les diagrammes de séquence détaillés montrent les interactions entre les "
        "objets internes du système : vue, modèles Odoo et base de données.")
    R.h3('4.8.1 Affectation automatique')
    R.figure(fig('seq_dispatch.png'), 'Diagramme de séquence détaillé « Affectation automatique »', 15.5)
    R.h3('4.8.2 Terminer une course')
    R.figure(fig('seq_terminer.png'), 'Diagramme de séquence détaillé « Terminer une course »', 15.5)
    R.h2("4.9 Diagrammes d'états-transitions")
    R.p("Les objets Course, Chauffeur et Véhicule possèdent un cycle de vie que nous modélisons par des "
        "diagrammes d'états-transitions. Les gardes entre crochets correspondent aux règles de gestion vérifiées "
        "avant chaque transition.")
    R.figure(fig('etats_course.png'), "Diagramme d'états-transitions d'une course", 15.5)
    R.figure(fig('etats_chauffeur.png'), "Diagramme d'états-transitions d'un chauffeur", 15.5)
    R.figure(fig('etats_vehicule.png'), "Diagramme d'états-transitions d'un véhicule", 13)
    R.h2("4.10 Diagramme d'activité")
    R.p("Le diagramme d'activité de la figure 4.9 décrit le processus métier complet de traitement d'une "
        "demande de course, en précisant entre crochets l'intervenant de chaque action.")
    R.figure(fig('activite_course.png'), "Diagramme d'activité du traitement d'une course", 12, max_h_cm=19)
    R.h2('4.11 Conclusion')
    R.p("Ce chapitre a présenté la conception de notre solution sous ses aspects statiques (architecture, "
        "classes, modèle relationnel, règles de gestion) et dynamiques (algorithmes, séquences, états, "
        "activité). Le chapitre suivant décrit la réalisation de ce modèle sous Odoo 18.")


# =============================================================================
def chapitre5(R):
    R.h1('Réalisation')
    R.h2('5.1 Introduction')
    R.p("Ce dernier chapitre présente la mise en œuvre de la solution : l'environnement matériel et logiciel, "
        "le déploiement, la structure du module et des extraits de code significatifs, les principales "
        "interfaces de l'application et enfin la stratégie de tests.")
    R.h2('5.2 Environnement de travail')
    R.h3('5.2.1 Environnement matériel')
    R.table('Environnement matériel',
            ['Élément', 'Caractéristiques'],
            [['Ordinateur', 'Ordinateur portable'],
             ['Processeur', 'Intel Core i7-1355U (13e génération), 12 threads'],
             ['Mémoire vive', '16 Go'],
             ['Système d\'exploitation', 'Ubuntu 24.04 LTS (64 bits)']],
            widths=[5, 10.5], size=10.5, first_col_bold=True)
    R.h3('5.2.2 Environnement logiciel')
    R.table('Environnement logiciel et technologies',
            ['Outil / technologie', 'Version', 'Utilisation'],
            [['Odoo (Community)', '18.0', 'ERP et framework de développement'],
             ['Python', '3', 'Langage des modèles et de la logique métier'],
             ['PostgreSQL', '16', 'Système de gestion de base de données'],
             ['XML', '—', 'Description des vues, menus, actions, données et sécurité'],
             ['Docker / Docker Compose', '—', 'Conteneurisation et déploiement d\'Odoo et de PostgreSQL'],
             ['Visual Studio Code', '—', 'Environnement de développement (IDE)'],
             ['Git / GitHub', '—', 'Gestion de versions et travail collaboratif'],
             ['Graphviz, Matplotlib', '—', 'Génération des diagrammes UML du rapport'],
             ['Navigateur web', 'Chrome / Firefox', 'Client de l\'application']],
            widths=[4.6, 2.6, 8.3], size=10.5, first_col_bold=True, align_center_cols=(1,))
    R.h2('5.3 Déploiement avec Docker Compose')
    R.p("Le fichier `docker-compose.yml` ci-dessous décrit les deux services. Le dossier local `./odoo/addons` "
        "est monté dans le conteneur ; il suffit ensuite d'activer le mode développeur, de mettre à jour la liste "
        "des applications et d'installer le module « Gestion VTC ».")
    R.code("""
services:
  odoo-db:
    image: postgres:16
    environment:
      POSTGRES_DB: postgres
      POSTGRES_USER: odoo
      POSTGRES_PASSWORD: odoo
    volumes:
      - odoo-db-data:/var/lib/postgresql/data
  odoo:
    image: odoo:18
    depends_on: [odoo-db]
    ports: ["8069:8069"]
    environment:
      HOST: odoo-db
      USER: odoo
      PASSWORD: odoo
    volumes:
      - odoo-data:/var/lib/odoo
      - ./odoo/addons:/mnt/extra-addons
volumes:
  odoo-db-data:
  odoo-data:
""", 'Extrait 5.1 : fichier docker-compose.yml')
    R.h2('5.4 Structure du module')
    R.code("""
vtc_management/
├── __init__.py
├── __manifest__.py              # nom, version 18.0.1.1.0, dépendances (base, mail)
├── models/
│   ├── zone.py                  # vtc.zone
│   ├── category.py              # vtc.category  (tarifs, compute_fare, tableau de bord)
│   ├── vehicle.py               # vtc.vehicle   (documents, statut)
│   ├── driver.py                # vtc.driver    (permis, disponibilité, statistiques)
│   ├── client.py                # vtc.client
│   └── ride.py                  # vtc.ride      (cycle de vie, prix, dispatch)
├── views/                       # zone, category, vehicle, driver, client, ride,
│                                # dashboard (kanban), menus
├── security/
│   ├── vtc_security.xml         # groupes Opérateur / Administrateur
│   └── ir.model.access.csv      # droits CRUD par modèle et par groupe
├── data/                        # séquence RIDE/, zones, catégories, démonstration
├── static/description/icon.png
└── tests/test_vtc.py            # 21 tests automatisés
""", 'Extrait 5.2 : arborescence du module vtc_management')
    R.h2('5.5 Extraits de code significatifs')
    R.h3('5.5.1 Calcul du prix')
    R.code("""
def compute_fare(self, distance_km, duration_min, night=False):
    self.ensure_one()
    price = self.base_fare + distance_km * self.price_per_km \\
            + duration_min * self.price_per_min
    price = max(price, self.min_fare)
    if night:
        price *= 1 + self.night_surcharge / 100.0
    return round(price, 3)

# vtc.ride : le prix ne dépend PAS des champs tarifaires (historique figé)
@api.depends('category_id', 'distance_km', 'duration_min', 'is_night')
def _compute_price(self):
    for r in self:
        r.price = r.category_id.compute_fare(r.distance_km, r.duration_min,
                                             r.is_night) if r.category_id else 0.0
""", 'Extrait 5.3 : calcul du prix (models/category.py et models/ride.py)')
    R.h3('5.5.2 Affectation automatique')
    R.code("""
def _find_best_vehicle(self):
    self.ensure_one()
    candidates = self.env['vtc.vehicle'].search([
        ('category_id', '=', self.category_id.id),
        ('state', '=', 'available'),
        ('driver_id.state', '=', 'online'),
    ]).filtered(lambda v: v.documents_valid and v.driver_id.license_valid)

    def priority(vehicle):
        driver = vehicle.driver_id
        same_zone = bool(self.zone_id) and driver.zone_id == self.zone_id
        return (0 if same_zone else 1, -driver.rating, driver.ride_count, vehicle.id)

    return candidates.sorted(key=priority)[:1]
""", 'Extrait 5.4 : sélection du meilleur véhicule (models/ride.py)')
    R.h3('5.5.3 Contraintes et cycle de vie')
    R.code("""
@api.constrains('driver_id', 'state')
def _check_driver_single_active_ride(self):
    for r in self.filtered(lambda x: x.driver_id and x.state in ACTIVE_STATES):
        if self.search_count([('driver_id', '=', r.driver_id.id),
                              ('state', 'in', ACTIVE_STATES), ('id', '!=', r.id)]):
            raise ValidationError(_('%s a déjà une course en cours.', r.driver_id.name))

def action_finish(self):
    self._ensure_state('in_progress')
    now = fields.Datetime.now()
    for r in self:
        vals = {'state': 'done', 'end_date': now}
        if not r.duration_min and r.start_date:
            vals['duration_min'] = round((now - r.start_date).total_seconds() / 60.0, 1)
        r.write(vals)
        r.vehicle_id.state = 'available'
        r.driver_id.write({'state': 'online',
                           'zone_id': (r.dropoff_zone_id or r.driver_id.zone_id).id})
""", 'Extrait 5.5 : contrainte « une seule course active » et fin de course')
    R.h3('5.5.4 Sécurité : groupes et droits d\'accès')
    R.p("Deux groupes sont définis dans la catégorie « Gestion VTC ». Le groupe **Administrateur** implique "
        "le groupe **Opérateur** ; le tableau 5.3 résume les droits CRUD (Lecture, Écriture, Création, "
        "Suppression) déclarés dans `ir.model.access.csv`. Les champs sensibles (commission) et le menu "
        "Configuration ne sont visibles que par l'administrateur.")
    R.table('Matrice des droits d\'accès',
            ['Modèle', 'Opérateur', 'Administrateur'],
            [['vtc.ride (courses)', 'L, É, C', 'L, É, C, S'],
             ['vtc.client (clients)', 'L, É, C', 'L, É, C, S'],
             ['vtc.driver (chauffeurs)', 'L, É', 'L, É, C, S'],
             ['vtc.vehicle (véhicules)', 'L, É', 'L, É, C, S'],
             ['vtc.category (catégories, tarifs)', 'L', 'L, É, C, S'],
             ['vtc.zone (zones)', 'L', 'L, É, C, S']],
            widths=[6.5, 4.5, 4.5], size=10.5, align_center_cols=(1, 2))

    R.h2("5.6 Interfaces de l'application")
    R.p("Cette section présente les principales interfaces du module, illustrées avec les données de "
        "démonstration livrées (5 chauffeurs, 6 véhicules, 6 clients, 17 courses dans le Grand Tunis).")
    shots = [
        ("Interface d'authentification", "Page /web/login d'Odoo",
         "L'accès à l'application nécessite une authentification. Selon son groupe (Opérateur ou "
         "Administrateur), l'utilisateur voit les menus et les boutons correspondant à ses droits."),
        ('Tableau de bord VTC', 'Menu VTC > Tableau de bord : une carte par catégorie (Eco, Confort, Van)',
         "Le tableau de bord affiche pour chaque catégorie le nombre de courses en attente, en cours et "
         "terminées, les véhicules disponibles, le chiffre d'affaires et la commission. Chaque compteur est "
         "cliquable et le bouton « Nouvelle course » pré-remplit la catégorie."),
        ('Vue kanban des courses', 'Menu Courses : colonnes Demandée, Acceptée, En cours, Terminée, Annulée',
         "Les courses sont regroupées par statut. Chaque carte rappelle la référence, le prix, le client, "
         "l'itinéraire, la catégorie, le chauffeur et un badge « Nuit » le cas échéant."),
        ("Formulaire d'une course en attente", 'Course RIDE/… à l\'état « Demandée » avec le bouton '
         '« Affectation automatique »',
         "Le formulaire regroupe le trajet, l'affectation, le paiement et les horaires. Le prix est calculé en "
         "temps réel lors de la saisie de la distance et de la durée."),
        ('Course après affectation automatique', 'Même course à l\'état « Acceptée », chauffeur et véhicule '
         'renseignés, historique dans le chatter',
         "Après un clic sur « Affectation automatique », le système choisit le chauffeur le mieux placé ; "
         "l'historique (chatter) trace le changement de statut et l'affectation."),
        ('Message « Aucun chauffeur disponible »', 'Course de catégorie Van : fenêtre d\'erreur',
         "Lorsque aucun véhicule de la catégorie n'est disponible avec un chauffeur en ligne, un message "
         "explicite est affiché à l'opérateur."),
        ('Course terminée au tarif de nuit', 'Course terminée avec ruban « Tarif de nuit », note en étoiles '
         'et commission',
         "Une course demandée après 21 h est signalée par un ruban ; la note du client est saisie sous forme "
         "d'étoiles et la répartition prix / commission / part chauffeur est visible par l'administrateur."),
        ('Liste des chauffeurs', 'Menu Flotte > Chauffeurs (vue liste)',
         "La liste affiche la zone, le nombre de courses, la note moyenne, le chiffre d'affaires, les gains et "
         "le statut coloré de chaque chauffeur."),
        ('Fiche chauffeur avec permis expiré', 'Fiche de Karim Bouazizi : ruban « Permis expiré »',
         "La fiche chauffeur regroupe ses coordonnées, son permis, ses performances, ses véhicules et ses "
         "courses. Un ruban rouge signale un permis expiré, ce qui bloque sa mise en ligne."),
        ('Vue kanban des véhicules', 'Menu Flotte > Véhicules : colonnes Disponible, En course, Maintenance',
         "Les véhicules sont regroupés par statut ; un badge signale ceux dont les documents sont expirés."),
        ('Fiche véhicule', 'Dacia Logan en maintenance : ruban « Documents expirés »',
         "La fiche véhicule permet de suivre l'assurance et la visite technique, de mettre le véhicule en "
         "maintenance et de consulter l'historique de ses courses."),
        ('Fiche client', 'Fiche d\'un client avec bouton « Courses » et historique',
         "La fiche client présente le total dépensé, la date de la dernière course et l'historique complet."),
        ('Configuration des catégories et des tarifs', 'Menu Configuration > Catégories & tarifs',
         "L'administrateur modifie directement dans la liste les tarifs de chaque catégorie : prise en charge, "
         "prix au kilomètre et à la minute, tarif minimum, majoration de nuit et nombre de places."),
        ("Analyse graphique du chiffre d'affaires", 'Menu Rapports : graphique en barres par jour et catégorie',
         "Le graphique présente le chiffre d'affaires des courses terminées, par jour et par catégorie."),
        ('Tableau croisé dynamique', 'Vue pivot : chauffeurs × catégories, prix et commissions',
         "Le tableau croisé permet d'analyser le chiffre d'affaires et les commissions par chauffeur et par "
         "catégorie, avec export vers un tableur."),
        ("Attribution des droits d'accès", 'Paramètres > Utilisateurs : section « Gestion VTC »',
         "L'administrateur attribue à chaque utilisateur le rôle Opérateur ou Administrateur."),
    ]
    for i, (cap, hint, text) in enumerate(shots, 1):
        R.h3(f'5.6.{i} {cap}')
        R.p(text)
        R.placeholder(cap, hint, height_cm=5.6)
    R.h2('5.7 Tests et validation')
    R.h3('5.7.1 Tests unitaires automatisés')
    R.p("Le module embarque 21 tests automatisés (`tests/test_vtc.py`) écrits avec le framework de tests "
        "d'Odoo (`TransactionCase`). Chaque test s'exécute dans une transaction annulée à la fin, ce qui garantit "
        "l'indépendance des tests. Ils sont lancés avec la commande suivante :")
    R.code("docker compose exec odoo odoo -d test_vtc -i vtc_management --test-tags /vtc_management "
           "--stop-after-init \\\n    --db_host odoo-db --db_user odoo --db_password odoo")
    R.table('Tests unitaires du module',
            ['N°', 'Test', 'Scénario', 'Résultat attendu'],
            [['01', 'Prix de jour', 'Eco, 10 km, 20 min, 12 h', 'Prix = 10,000 TND ; référence RIDE/…'],
             ['02', 'Tarif minimum', 'Eco, 1 km, 2 min', 'Prix = 3,000 TND'],
             ['03', 'Majoration de nuit', 'Eco, 10 km, 20 min, 23 h 30', 'Tarif de nuit ; prix = 15,000 TND'],
             ['04', 'Historique figé', 'Modifier le prix/km après création', 'Prix de la course inchangé'],
             ['10', 'Cycle complet', 'Accepter, démarrer, terminer', 'Statuts, commission 2,000, part 8,000, '
              'zone mise à jour, statistiques'],
             ['11', 'Ordre des étapes', 'Terminer une course « Demandée »', 'Erreur'],
             ['12', 'Annulation', 'Annuler une course en cours', 'Chauffeur et véhicule libérés'],
             ['13', 'Annulation interdite', 'Annuler une course terminée', 'Erreur'],
             ['20', 'Permis expiré', 'Accepter avec un permis échu', 'Erreur'],
             ['21', 'Documents expirés', 'Accepter avec une visite technique échue', 'Erreur'],
             ['22', 'Chauffeur occupé', 'Deuxième course pour le même chauffeur', 'Erreur'],
             ['23', 'Cohérence véhicule', 'Véhicule d\'un autre chauffeur', 'Erreur de validation'],
             ['24', 'Places', '5 passagers en Eco (4 places)', 'Erreur de validation'],
             ['25', 'Note', 'Noter une course non terminée', 'Erreur de validation'],
             ['26', 'Mise en ligne', 'Chauffeur sans véhicule', 'Erreur'],
             ['27', 'Format CIN', 'CIN « 12AB »', 'Erreur de validation'],
             ['28', 'Immatriculation', 'Saisie « 100 tu 1000 »', 'Normalisée en « 100 TU 1000 »'],
             ['30', 'Dispatch : zone', 'Deux chauffeurs, course à La Marsa', 'Chauffeur de La Marsa choisi'],
             ['31', 'Dispatch : occupé', 'Chauffeur de la zone déjà en course', 'L\'autre chauffeur est choisi'],
             ['32', 'Dispatch : aucun', 'Tous les chauffeurs hors ligne', 'Erreur « Aucun chauffeur disponible »'],
             ['40', 'Tableau de bord', '1 course en attente, 1 terminée', 'Compteurs et CA corrects']],
            widths=[1.0, 3.2, 5.6, 5.7], size=9.5, align_center_cols=(0,))
    R.h3('5.7.2 Tests fonctionnels')
    R.p("En complément, nous avons défini des scénarios de recette qui reprennent les cas d'utilisation du "
        "chapitre 3 : connexion avec chacun des deux rôles et vérification des menus visibles, création d'une "
        "course puis affectation automatique, déroulement complet jusqu'à la notation, annulation, tentative de "
        "mise en ligne d'un chauffeur au permis expiré, et contrôle des indicateurs du tableau de bord. "
        "Ces scénarios sont à dérouler sur la base de démonstration avant la soutenance.")
    R.h2('5.8 Conclusion')
    R.p("Ce chapitre a présenté la réalisation du module `vtc_management` : environnement de travail, "
        "déploiement conteneurisé, structure du code, extraits significatifs, interfaces et tests. "
        "Le module couvre l'ensemble des besoins exprimés au chapitre 3.")


# =============================================================================
def conclusion_et_fin(R):
    R.new_section(header_text='Conclusion générale et perspectives')
    R.doc.add_heading('Conclusion générale et perspectives', level=1)
    R.toc.append((1, 'Conclusion générale et perspectives'))
    R.p("Ce projet, réalisé dans le cadre du module « Progiciels de Gestion Intégrés », avait pour objectif "
        "de concevoir et de réaliser un module Odoo 18 permettant de gérer une plateforme de transport avec "
        "chauffeur à la manière d'Uber : véhicules, chauffeurs, clients, catégories et tarifs, et surtout le "
        "cycle de vie complet des courses.")
    R.p("Après avoir étudié le contexte et les solutions existantes, nous avons spécifié les besoins à l'aide "
        "d'UML, conçu un modèle de données centré sur la course et formalisé treize règles de gestion. Nous "
        "avons ensuite développé le module `vtc_management`, qui offre notamment un calcul automatique du prix "
        "(tarif minimum, majoration de nuit, montants au millime), une affectation automatique du chauffeur selon "
        "la zone, la note et la charge de travail, le contrôle du permis, de l'assurance et de la visite "
        "technique, la répartition des recettes entre la plateforme et le chauffeur, un tableau de bord, des "
        "analyses et deux rôles d'utilisateurs. Le tout est déployé avec Docker et accompagné de tests automatisés.")
    R.p("Sur le plan personnel, ce projet nous a permis d'approfondir nos connaissances du framework Odoo "
        "(ORM, champs calculés, contraintes, vues, sécurité), de pratiquer la modélisation UML sur un cas réel, "
        "de travailler en mode agile et d'utiliser des outils professionnels comme Git et Docker.")
    R.p("Plusieurs perspectives d'évolution sont envisageables :")
    R.bullets([
        "développer des **applications mobiles** pour les clients et les chauffeurs, communiquant avec Odoo "
        "via une API REST ou JSON-RPC ;",
        "intégrer la **géolocalisation en temps réel** et une API cartographique pour calculer automatiquement "
        "distance et durée et affiner l'affectation selon la position réelle ;",
        "intégrer le **paiement en ligne** via une passerelle de paiement locale et générer les factures avec "
        "le module Comptabilité d'Odoo ;",
        "mettre en place une **tarification dynamique** selon la demande et les heures de pointe ;",
        "ajouter la **notation réciproque** (le chauffeur note le client) et un programme de fidélité ;",
        "envoyer des **notifications** (SMS, email) au client lors de l'affectation et de l'arrivée du chauffeur.",
    ])

    R.new_section(header_text='Bibliographie et webographie')
    R.doc.add_heading('Bibliographie et webographie', level=1)
    R.toc.append((1, 'Bibliographie et webographie'))
    refs = [
        "Odoo S.A., *Documentation officielle Odoo 18.0*, https://www.odoo.com/documentation/18.0/",
        "Odoo S.A., *Server framework 101 (tutoriel développeur)*, "
        "https://www.odoo.com/documentation/18.0/developer/tutorials/server_framework_101.html",
        "Odoo S.A., *ORM API reference*, https://www.odoo.com/documentation/18.0/developer/reference/backend/orm.html",
        "Odoo S.A., *Code source d'Odoo*, https://github.com/odoo/odoo",
        "The PostgreSQL Global Development Group, *PostgreSQL 16 Documentation*, https://www.postgresql.org/docs/16/",
        "Docker Inc., *Docker Compose documentation*, https://docs.docker.com/compose/",
        "Docker Hub, *Image officielle Odoo*, https://hub.docker.com/_/odoo",
        "K. Schwaber et J. Sutherland, *The Scrum Guide*, 2020, https://scrumguides.org/",
        "Object Management Group, *Unified Modeling Language Specification, version 2.5.1*, "
        "https://www.omg.org/spec/UML/2.5.1/",
        "P. Roques, *UML 2 par la pratique : études de cas et exercices corrigés*, Eyrolles.",
        "D. Reis, *Odoo Development Essentials*, Packt Publishing.",
        "Python Software Foundation, *Python 3 Documentation*, https://docs.python.org/3/",
    ]
    for i, ref in enumerate(refs, 1):
        par = R.doc.add_paragraph()
        par.paragraph_format.left_indent = Cm(0.9)
        par.paragraph_format.first_line_indent = Cm(-0.9)
        par.alignment = J.LEFT
        R.rich(par, f'[{i}]  ' + ref)

    R.new_section(header_text='Annexes')
    R.doc.add_heading('Annexes', level=1)
    R.toc.append((1, 'Annexes'))
    R.doc.add_heading("Annexe A : Guide d'installation", level=2)
    R.toc.append((2, "Annexe A : Guide d'installation"))
    for step in [
        "Installer Docker et Docker Compose sur la machine hôte.",
        "Cloner le dépôt Git du projet puis se placer à sa racine.",
        "Lancer les conteneurs : `docker compose up -d`.",
        "Ouvrir http://localhost:8069, créer une base de données (cocher « données de démonstration » pour "
        "disposer du jeu d'essai).",
        "Activer le mode développeur (Paramètres > Activer le mode développeur).",
        "Menu Applications > « Mettre à jour la liste des applications », rechercher « Gestion VTC » et cliquer "
        "sur « Activer ».",
        "Dans Paramètres > Utilisateurs, attribuer à chaque utilisateur le rôle Opérateur ou Administrateur "
        "(section « Gestion VTC »).",
        "Après une modification du code : `docker compose restart odoo` puis mise à jour du module "
        "(Applications > Gestion VTC > Mettre à jour).",
    ]:
        R.bullets([step])
    R.doc.add_heading('Annexe B : Fichier manifeste du module', level=2)
    R.toc.append((2, 'Annexe B : Fichier manifeste du module'))
    R.code("""
{
    'name': 'Gestion VTC (type Uber / Bolt)',
    'version': '18.0.1.1.0',
    'summary': 'Plateforme VTC : véhicules, chauffeurs, clients, courses, '
               'tarification et dispatch',
    'category': 'Services',
    'author': 'Wassim MAY, Omar TORKI',
    'license': 'LGPL-3',
    'depends': ['base', 'mail'],
    'data': [
        'security/vtc_security.xml', 'security/ir.model.access.csv',
        'data/sequence.xml', 'data/zone_data.xml', 'data/category_data.xml',
        'views/zone_views.xml', 'views/category_views.xml', 'views/vehicle_views.xml',
        'views/driver_views.xml', 'views/client_views.xml', 'views/ride_views.xml',
        'views/dashboard_views.xml', 'views/menus.xml',
    ],
    'demo': ['data/demo.xml'],
    'application': True,
    'installable': True,
}
""")
    R.doc.add_heading('Annexe C : Données de démonstration', level=2)
    R.toc.append((2, 'Annexe C : Données de démonstration'))
    R.p("Le module est livré avec un jeu de données réaliste couvrant le Grand Tunis : neuf zones (Tunis "
        "Centre, Les Berges du Lac, La Marsa, Carthage, Ariana, El Menzah, Ben Arous, La Manouba, Aéroport "
        "Tunis-Carthage), trois catégories (Eco, Confort, Van), cinq chauffeurs dans des situations variées "
        "(en ligne, en course, hors ligne avec permis expiré), six véhicules (dont un en maintenance avec une "
        "visite technique échue), six clients et dix-sept courses réparties sur les sept derniers jours dans "
        "tous les statuts, dont des courses de nuit.")

    # ---------------- 4e de couverture : résumés ----------------
    R.new_section(header_text=None, footer='none')
    d = R.doc
    for title, text, kw_title, kw in (
        ('Résumé',
         "Ce travail s'inscrit dans le cadre du module « Progiciels de Gestion Intégrés (ERP) » de la troisième "
         "année du cycle de formation des ingénieurs. Il consiste à concevoir et à réaliser, sur la plateforme "
         "Odoo 18, un module de gestion d'une plateforme de transport avec chauffeur (VTC) inspirée d'Uber. "
         "Le module gère les véhicules et leurs documents, les chauffeurs, les clients, les catégories de service "
         "et leurs tarifs, ainsi que le cycle de vie des courses, avec un calcul automatique du prix (tarif "
         "minimum, majoration de nuit), une affectation automatique du meilleur chauffeur disponible, un tableau "
         "de bord, des analyses et des droits d'accès par rôle. Le projet a été mené selon la méthodologie Scrum, "
         "modélisé avec UML et déployé avec Docker.",
         'Mots-clés : ', 'ERP, Odoo, VTC, taxi, affectation automatique, UML, Scrum, Python, PostgreSQL, Docker.'),
        ('Abstract',
         "This work was carried out as part of the Enterprise Resource Planning (ERP) course in the third year of "
         "the engineering program. It consists in designing and developing an Odoo 18 module that manages a "
         "ride-hailing (VTC) platform inspired by Uber. The module handles vehicles and their documents, drivers, "
         "customers, service categories and fares, and the full ride life cycle, with automatic pricing (minimum "
         "fare, night surcharge), automatic assignment of the best available driver, a dashboard, analytics and "
         "role-based access rights. The project followed the Scrum methodology, was modeled with UML and is "
         "deployed with Docker.",
         'Keywords: ', 'ERP, Odoo, ride-hailing, taxi, automatic dispatch, UML, Scrum, Python, PostgreSQL, Docker.'),
    ):
        par = d.add_paragraph()
        par.paragraph_format.space_before = Pt(10)
        par.paragraph_format.space_after = Pt(4)
        r = par.add_run(title)
        _set_font(r, FONT, 14, bold=True, color=BLUE)
        par = d.add_paragraph()
        par.paragraph_format.line_spacing = 1.15
        par.alignment = J.JUSTIFY
        r = par.add_run(text)
        _set_font(r, FONT, 11)
        par = d.add_paragraph()
        par.paragraph_format.line_spacing = 1.15
        par.paragraph_format.space_after = Pt(10)
        r = par.add_run(kw_title)
        _set_font(r, FONT, 11, bold=True)
        r = par.add_run(kw)
        _set_font(r, FONT, 11, italic=True)



# =============================================================================
def build(toc=(), figs=(), tabs=(), pages=None):
    R = Report(pages)
    page_de_garde(R)
    pages_preliminaires(R, list(toc), list(figs), list(tabs))
    introduction_generale(R)
    chapitre1(R)
    chapitre2(R)
    chapitre3(R)
    chapitre4(R)
    chapitre5(R)
    conclusion_et_fin(R)
    return R


def to_pdf(docx_path, outdir):
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', outdir, docx_path],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return os.path.join(outdir, os.path.splitext(os.path.basename(docx_path))[0] + '.pdf')


def norm(s):
    return re.sub(r'\s+', ' ', s.replace(' ', ' ').replace('’', "'")).strip()


def find_pages(pdf, R):
    txt = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True, check=True).stdout
    pages = [norm(p) for p in txt.split('\f')]
    start = next(i for i, p in enumerate(pages) if 'La mobilité urbaine connaît' in p)
    found = {}
    keys = [('h', t, t) for _l, t in R.toc]
    cur = start
    for kind, key, text in keys:
        probe = norm(text)[:45]
        for i in range(cur, len(pages)):
            if probe in pages[i]:
                found[(kind, key)] = str(i - start + 1)
                cur = i
                break
    for kind, labels in (('fig', R.figures), ('tab', R.tables)):
        cur = start
        for lab in labels:
            probe = norm(lab)[:22]   # « Figure 3.2 : Diagramme… »
            for i in range(cur, len(pages)):
                if probe in pages[i]:
                    found[(kind, lab)] = str(i - start + 1)
                    cur = i
                    break
    return found, len(pages)


def main():
    tmp = tempfile.mkdtemp(prefix='rapport_')
    # Passe 1 : structure + pagination du corps (la numérotation arabe repart à 1)
    R1 = build()
    p1 = os.path.join(tmp, OUT_NAME + '.docx')
    R1.save(p1)
    pages, _n = find_pages(to_pdf(p1, tmp), R1)
    missing = [k for k in [('h', t) for _l, t in R1.toc] + [('fig', f) for f in R1.figures] +
               [('tab', t) for t in R1.tables] if k not in pages]
    if missing:
        print('ATTENTION, entrées sans numéro de page :', missing[:10], file=sys.stderr)
    # Passe 2 : version finale avec table des matières et listes renseignées
    R2 = build(R1.toc, R1.figures, R1.tables, pages)
    final = os.path.join(ROOT, OUT_NAME + '.docx')
    R2.save(final)
    pdf = to_pdf(final, ROOT)
    _p2, n = find_pages(pdf, R2)
    print(f'{final}\n{pdf}\n{n - 1} pages, {len(R2.figures)} figures, {len(R2.tables)} tableaux')
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
