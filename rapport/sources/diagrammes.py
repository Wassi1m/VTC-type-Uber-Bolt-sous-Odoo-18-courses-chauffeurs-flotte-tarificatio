"""Génère toutes les figures UML / architecture du rapport dans ../figures/.

Usage : python3 diagrammes.py
Dépendances : graphviz (commande `dot`), matplotlib.
"""
import os
import subprocess
from datetime import date

from uml_mpl import gantt, sequence_diagram, usecase_diagram, LINE

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'figures')
os.makedirs(OUT, exist_ok=True)
FONT = 'DejaVu Sans'


def out(name):
    return os.path.join(OUT, name)


def dot(name, src, engine='dot'):
    """Rend un source Graphviz en PNG (et conserve le .dot)."""
    with open(out(name + '.dot'), 'w', encoding='utf-8') as f:
        f.write(src)
    subprocess.run([engine, '-Tpng', '-Gdpi=200', '-o', out(name + '.png'), out(name + '.dot')], check=True)


# =============================================================================
# Chapitre 1
# =============================================================================
def fig_principe_vtc():
    dot('principe_vtc', f'''digraph G {{
  rankdir=LR; bgcolor="white"; nodesep=0.5; ranksep=1.1;
  node [fontname="{FONT}", fontsize=11, shape=box, style="rounded,filled", penwidth=1.3];
  edge [fontname="{FONT}", fontsize=9, color="#34495e"];
  client  [label="Client\\n(passager)", fillcolor="#d6eaf8"];
  plat    [label="Plateforme VTC\\n─────────────\\nRéception des demandes\\nTarification\\nAffectation (dispatch)\\nSuivi et paiement", fillcolor="#fdebd0", width=2.6];
  driver  [label="Chauffeur\\n+ véhicule", fillcolor="#d5f5e3"];
  admin   [label="Exploitant\\n(administration)", fillcolor="#ebdef0"];
  client -> plat  [label="1. demande de course"];
  plat -> driver  [label="2. affectation"];
  driver -> client [label="3. prise en charge\\net trajet", style=dashed];
  client -> plat  [label="4. paiement + note", constraint=false];
  plat -> driver  [label="5. reversement\\n(prix − commission)", constraint=false, style=dotted];
  admin -> plat   [label="tarifs, flotte,\\nchauffeurs", dir=both, arrowtail=none];
  {{rank=same; plat; admin}}
}}''')


def fig_scrum():
    dot('scrum', f'''digraph G {{
  rankdir=LR; nodesep=0.4; ranksep=0.55;
  node [fontname="{FONT}", fontsize=10, shape=box, style="rounded,filled", fillcolor="#eaf2f8", penwidth=1.2];
  edge [fontname="{FONT}", fontsize=9, color="#2c3e50"];
  pb [label="Backlog\\nproduit", shape=folder, fillcolor="#fdebd0"];
  sp [label="Planification\\ndu sprint"];
  sb [label="Backlog\\ndu sprint", shape=folder, fillcolor="#fdebd0"];
  run [label="Sprint\\n(2 semaines)", shape=circle, fillcolor="#d5f5e3", width=1.3, fixedsize=true];
  daily [label="Point\\nquotidien", shape=ellipse, fillcolor="#fef9e7"];
  inc [label="Incrément\\nfonctionnel", shape=box3d, fillcolor="#d6eaf8"];
  rev [label="Revue avec\\nl'encadrante"];
  retro [label="Rétrospective"];
  pb -> sp -> sb -> run -> inc -> rev -> retro;
  run -> daily [dir=both, style=dashed, arrowhead=normal, arrowtail=normal];
  retro -> pb [label="ajustement du backlog", constraint=false, style=dashed];
}}''')


def fig_gantt():
    tasks = [
        ('Étude préalable et cadrage', date(2026, 10, 12), date(2026, 10, 18), '#aed6f1'),
        ('Installation Docker / Odoo 18', date(2026, 10, 19), date(2026, 10, 25), '#aed6f1'),
        ('Analyse et conception UML', date(2026, 10, 19), date(2026, 11, 1), '#f9e79f'),
        ('Sprint 1 : flotte et tarifs', date(2026, 10, 26), date(2026, 11, 8), '#abebc6'),
        ('Sprint 2 : clients et courses', date(2026, 11, 9), date(2026, 11, 22), '#abebc6'),
        ('Sprint 3 : dispatch, tableau de bord,\nsécurité', date(2026, 11, 23), date(2026, 12, 6), '#abebc6'),
        ('Tests et validation', date(2026, 11, 30), date(2026, 12, 9), '#f5b7b1'),
        ('Rédaction du rapport', date(2026, 11, 16), date(2026, 12, 13), '#d7bde2'),
    ]
    gantt(out('gantt.png'), tasks, milestones=[('Soutenance', date(2026, 12, 15))])


# =============================================================================
# Chapitre 2 : ERP / Odoo
# =============================================================================
def fig_architecture_odoo():
    dot('architecture_odoo', f'''digraph G {{
  rankdir=TB; nodesep=0.35; ranksep=0.45; compound=true;
  node [fontname="{FONT}", fontsize=10, shape=box, style="rounded,filled", penwidth=1.1];
  edge [fontname="{FONT}", fontsize=9, color="#2c3e50"];
  subgraph cluster_p {{ label="Couche présentation (navigateur)"; style="rounded,filled"; fillcolor="#eaf2f8"; fontname="{FONT}"; fontsize=11;
     web [label="Client web Odoo\\n(framework OWL, JavaScript)", fillcolor="white"];
     vues [label="Vues XML : liste, formulaire,\\nkanban, graphique, pivot", fillcolor="white"]; }}
  subgraph cluster_a {{ label="Couche application (serveur Odoo 18 – Python 3)"; style="rounded,filled"; fillcolor="#fef5e7"; fontname="{FONT}"; fontsize=11;
     ctrl [label="Contrôleurs HTTP / JSON-RPC", fillcolor="white"];
     orm [label="ORM Odoo\\n(modèles, champs calculés,\\ncontraintes, droits d'accès)", fillcolor="white"];
     mods [label="Modules : base, mail, …\\n+ vtc_management", fillcolor="#fdebd0"]; }}
  subgraph cluster_d {{ label="Couche données"; style="rounded,filled"; fillcolor="#e9f7ef"; fontname="{FONT}"; fontsize=11;
     pg [label="PostgreSQL 16", shape=cylinder, fillcolor="white"];
     fs [label="Filestore\\n(pièces jointes, images)", shape=folder, fillcolor="white"]; }}
  web -> ctrl [label="HTTP(S) / JSON-RPC"];
  vues -> web [style=dashed, arrowhead=none];
  ctrl -> orm; orm -> mods [dir=both, style=dashed];
  orm -> pg [label="SQL"]; orm -> fs;
}}''')


def fig_mvc():
    dot('mvc_odoo', f'''digraph G {{
  rankdir=LR; nodesep=0.6; ranksep=1.0;
  node [fontname="{FONT}", fontsize=10, shape=box, style="rounded,filled", penwidth=1.2];
  edge [fontname="{FONT}", fontsize=9, color="#2c3e50"];
  user [label="Utilisateur", shape=ellipse, fillcolor="#f2f3f4"];
  v [label="VUE\\nviews/*.xml\\n(list, form, kanban,\\ngraph, pivot, search)", fillcolor="#d6eaf8"];
  c [label="CONTRÔLEUR\\nactions, menus,\\nméthodes action_*()", fillcolor="#fdebd0"];
  m [label="MODÈLE\\nmodels/*.py\\n(classes ORM, champs,\\ncontraintes, calculs)", fillcolor="#d5f5e3"];
  db [label="PostgreSQL", shape=cylinder, fillcolor="white"];
  user -> v [label="interagit"];
  v -> c [label="événement\\n(clic, saisie)"];
  c -> m [label="appel de méthode"];
  m -> db [label="requêtes SQL\\n(générées)", dir=both];
  m -> v [label="données", style=dashed, constraint=false];
}}''')


# =============================================================================
# Chapitre 3 : analyse
# =============================================================================
def fig_uc_global():
    actors = {'op': (1.3, 8.3, 'Opérateur'), 'ad': (14.2, 8.3, 'Administrateur')}
    a, b = 1.55, 0.36
    ucs = {
        'courses': (5.5, 8.9, 'Gérer les courses', a, b),
        'clients': (5.5, 7.9, 'Gérer les clients', a, b),
        'dispo': (5.5, 6.9, 'Gérer la disponibilité\ndes chauffeurs', a, b),
        'flotte': (5.5, 5.9, 'Consulter la flotte', a, b),
        'dash': (5.5, 4.9, 'Consulter le\ntableau de bord', a, b),
        'stats': (5.5, 3.9, 'Consulter les analyses', a, b),
        'auth': (7.75, 1.45, "S'authentifier", 1.3, 0.36),
        'veh': (10.0, 8.9, 'Gérer les véhicules', a, b),
        'drv': (10.0, 7.9, 'Gérer les chauffeurs', a, b),
        'tarifs': (10.0, 6.9, 'Gérer les catégories\net les tarifs', a, b),
        'zones': (10.0, 5.9, 'Gérer les zones', a, b),
        'users': (10.0, 4.9, 'Gérer les utilisateurs\net les droits', a, b),
        'comm': (10.0, 3.9, 'Suivre les commissions', a, b),
    }
    links = [('op', k) for k in ('courses', 'clients', 'dispo', 'flotte', 'dash', 'stats')]
    links += [('ad', k) for k in ('veh', 'drv', 'tarifs', 'zones', 'users', 'comm')]

    def extra(ax):
        # généralisation Administrateur -> Opérateur (sous le système)
        ax.plot([14.2, 14.2, 1.3], [6.6, 0.35, 0.35], color=LINE, lw=1.2)
        ax.annotate('', xy=(1.3, 6.6), xytext=(1.3, 0.35),
                    arrowprops=dict(arrowstyle='-|>', color=LINE, lw=1.2, fc='white', mutation_scale=18))
        # tous les cas incluent l'authentification
        ax.annotate('', xy=(7.75, 1.82), xytext=(7.75, 3.0),
                    arrowprops=dict(arrowstyle='->', ls=(0, (4, 3)), color='#3c5a99', lw=1.0))
        ax.text(7.75, 2.45, '«include»', fontsize=7.8, color='#3c5a99', style='italic', ha='center',
                bbox=dict(fc='white', ec='none', pad=0.5))
        ax.text(7.75, 3.12, 'tous les cas d\'utilisation', fontsize=7.8, color='#3c5a99', ha='center',
                style='italic')
    usecase_diagram(out('uc_global.png'), 15.5, 10.2, (3.0, 0.9, 12.6, 9.9, 'Plateforme VTC — module Odoo'),
                    actors, ucs, links, extra=extra)


def fig_uc_courses():
    a, b = 1.6, 0.38
    ucs = {
        'create': (5.4, 8.6, 'Créer une course', a, b),
        'assign': (5.4, 7.3, 'Affecter un chauffeur', a, b),
        'start': (5.4, 6.0, 'Démarrer une course', a, b),
        'finish': (5.4, 4.7, 'Terminer une course', a, b),
        'cancel': (5.4, 3.4, 'Annuler une course', a, b),
        'rate': (5.4, 2.1, 'Enregistrer l\'avis\ndu client', a, b),
        'route': (5.4, 0.9, "Consulter l'itinéraire", a, b),
        'price': (10.2, 8.6, 'Calculer le prix\n(tarif min., nuit)', a, b),
        'auto': (10.2, 7.65, 'Affectation\nautomatique', a, b),
        'manual': (10.2, 6.6, 'Affectation\nmanuelle', a, b),
        'comm': (10.2, 4.5, 'Calculer la commission\net la part chauffeur', 1.75, b),
        'check': (10.2, 5.6, 'Vérifier permis,\ndocuments, disponibilité', 1.75, 0.42),
    }
    actors = {'op': (1.2, 5.9, 'Opérateur'), 'gm': (14.0, 1.9, 'Google Maps')}
    links = [('op', k) for k in ('create', 'assign', 'start', 'finish', 'cancel', 'rate', 'route')] + [('gm', 'route')]
    rels = [('create', 'price', 'include'), ('auto', 'assign', 'gen'), ('manual', 'assign', 'gen'),
            ('finish', 'comm', 'include'), ('manual', 'check', 'include')]
    usecase_diagram(out('uc_courses.png'), 15, 9.6, (3.0, 0.3, 12.3, 9.5, 'Gestion des courses'),
                    actors, ucs, links, rels)


def fig_uc_flotte():
    a, b = 1.55, 0.36
    ucs = {
        'veh': (5.3, 7.0, 'Gérer les véhicules', a, b),
        'drv': (5.3, 2.9, 'Gérer les chauffeurs', a, b),
        'v_add': (10.2, 8.9, 'Ajouter un véhicule', a, b),
        'v_edit': (10.2, 7.9, 'Modifier un véhicule', a, b),
        'v_maint': (10.2, 6.9, 'Mettre en maintenance /\nremettre en service', 1.75, b),
        'v_arch': (10.2, 5.9, 'Archiver un véhicule', a, b),
        'd_add': (10.2, 4.5, 'Ajouter un chauffeur', a, b),
        'd_edit': (10.2, 3.5, 'Modifier un chauffeur\n(permis, CIN, commission)', 1.75, b),
        'd_susp': (10.2, 2.5, 'Suspendre /\nréactiver un chauffeur', a, b),
        'd_veh': (10.2, 1.5, 'Affecter un véhicule\nà un chauffeur', a, b),
    }
    actors = {'ad': (1.2, 5.7, 'Administrateur')}
    links = [('ad', 'veh'), ('ad', 'drv')]
    rels = [(k, 'veh', 'extend') for k in ('v_add', 'v_edit', 'v_maint', 'v_arch')]
    rels += [(k, 'drv', 'extend') for k in ('d_add', 'd_edit', 'd_susp', 'd_veh')]
    usecase_diagram(out('uc_flotte.png'), 14, 10, (3.0, 0.8, 12.4, 9.8, 'Gestion de la flotte'),
                    actors, ucs, links, rels)


def fig_ssd():
    sequence_diagram(out('ssd_auth.png'), [('u', 'Utilisateur', 'actor'), ('s', ':Système', 'object')], [
        ('msg', 'u', 's', "1 : accéder à l'application"),
        ('ret', 's', 'u', '2 : formulaire de connexion'),
        ('msg', 'u', 's', '3 : saisir identifiant et mot de passe'),
        ('act', 's'),
        ('self', 's', '4 : vérifier les identifiants'),
        ('frag', 'alt', '[identifiants valides]', 'u', 's'),
        ('self', 's', '5 : charger les droits (Opérateur / Administrateur)'),
        ('ret', 's', 'u', '6 : afficher le menu VTC et le tableau de bord'),
        ('else', '[identifiants invalides]'),
        ('ret', 's', 'u', '7 : « identifiant ou mot de passe incorrect »'),
        ('end',),
        ('deact', 's'),
    ], spacing=5.2, width=10.5)

    sequence_diagram(out('ssd_course.png'), [('o', 'Opérateur', 'actor'), ('s', ':Système', 'object')], [
        ('msg', 'o', 's', '1 : nouvelle course'),
        ('ret', 's', 'o', '2 : formulaire vide'),
        ('msg', 'o', 's', '3 : saisir client, départ, destination, catégorie, distance, durée'),
        ('act', 's'),
        ('self', 's', '4 : calculer le prix (tarif minimum, majoration de nuit)'),
        ('ret', 's', 'o', '5 : prix estimé'),
        ('msg', 'o', 's', '6 : enregistrer'),
        ('self', 's', '7 : vérifier les contraintes, générer la référence RIDE/AAAA/NNNNN'),
        ('ret', 's', 'o', '8 : course « Demandée »'),
        ('msg', 'o', 's', '9 : affectation automatique'),
        ('self', 's', '10 : rechercher le meilleur chauffeur disponible'),
        ('frag', 'alt', '[chauffeur trouvé]', 'o', 's'),
        ('self', 's', '11 : affecter chauffeur et véhicule ; chauffeur « En course »'),
        ('ret', 's', 'o', '12 : course « Acceptée »'),
        ('else', '[aucun chauffeur disponible]'),
        ('ret', 's', 'o', '13 : message « Aucun chauffeur disponible »'),
        ('end',),
        ('deact', 's'),
    ], spacing=6.0, width=13)

    sequence_diagram(out('ssd_terminer.png'), [('o', 'Opérateur', 'actor'), ('s', ':Système', 'object')], [
        ('msg', 'o', 's', '1 : démarrer la course'),
        ('act', 's'),
        ('self', 's', "2 : enregistrer l'heure de début ; véhicule « En course »"),
        ('ret', 's', 'o', '3 : course « En cours »'),
        ('msg', 'o', 's', '4 : terminer la course'),
        ('self', 's', '5 : calculer la durée réelle, le prix et la commission'),
        ('self', 's', '6 : libérer le véhicule ; chauffeur « En ligne » dans la zone d\'arrivée'),
        ('ret', 's', 'o', '7 : course « Terminée »'),
        ('frag', 'opt', "[le client donne son avis]", 'o', 's'),
        ('msg', 'o', 's', '8 : saisir la note (1 à 5) et le commentaire'),
        ('self', 's', '9 : recalculer la note moyenne du chauffeur'),
        ('end',),
        ('deact', 's'),
    ], spacing=6.0, width=13)


# =============================================================================
# Chapitre 4 : conception
# =============================================================================
def _cls(name, tech, attrs, methods, color='#fef9e7', head='#f9e79f'):
    a = '<BR ALIGN="LEFT"/>'.join(attrs) + '<BR ALIGN="LEFT"/>'
    m = '<BR ALIGN="LEFT"/>'.join(methods) + '<BR ALIGN="LEFT"/>' if methods else ' '
    return (f'<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="5" BGCOLOR="{color}">'
            f'<TR><TD BGCOLOR="{head}"><B>{name}</B><BR/><FONT POINT-SIZE="8">« {tech} »</FONT></TD></TR>'
            f'<TR><TD ALIGN="LEFT" BALIGN="LEFT">{a}</TD></TR>'
            f'<TR><TD ALIGN="LEFT" BALIGN="LEFT">{m}</TD></TR></TABLE>>')


def fig_classes():
    ride = _cls('Course', 'vtc.ride', [
        '- name : Char', '- pickup / destination : Char', '- distance_km : Float',
        '- duration_min : Float', '- passenger_count : Integer', '- request_date : Datetime',
        '- start_date / end_date : Datetime', '- is_night : Boolean', '- price : Float',
        '- commission_rate : Float', '- commission_amount : Float', '- driver_amount : Float',
        '- payment_method : Selection', '- rating : Selection', '- feedback : Text',
        '- cancel_reason : Char', '- state : Selection'], [
        '+ action_auto_assign()', '+ action_accept()', '+ action_start()', '+ action_finish()',
        '+ action_cancel()', '+ action_open_route()', '- _find_best_vehicle()', '- _compute_price()',
        '- _compute_amounts()'])
    client = _cls('Client', 'vtc.client', [
        '- name : Char', '- phone : Char {unique}', '- email : Char', '- favorite_address : Char',
        '- /ride_count : Integer', '- /total_spent : Float', '- /last_ride_date : Datetime'],
        ['+ action_view_rides()'])
    driver = _cls('Chauffeur', 'vtc.driver', [
        '- name : Char', '- phone, email : Char', '- cin : Char(8) {unique}', '- license_number : Char',
        '- license_expiry : Date', '- /license_valid : Boolean', '- state : Selection',
        '- commission_rate : Float', '- /rating : Float', '- /ride_count : Integer',
        '- /total_revenue : Float', '- /driver_earnings : Float'],
        ['+ action_go_online()', '+ action_go_offline()', '+ action_suspend()', '+ action_reactivate()',
         '- _check_can_work()'])
    vehicle = _cls('Véhicule', 'vtc.vehicle', [
        '- plate : Char {unique}', '- brand, model : Char', '- year : Integer', '- color : Char',
        '- insurance_expiry : Date', '- inspection_expiry : Date', '- /documents_valid : Boolean',
        '- state : Selection'], ['+ action_set_maintenance()', '+ action_set_available()'])
    cat = _cls('Catégorie', 'vtc.category', [
        '- name : Char', '- base_fare : Float', '- price_per_km : Float', '- price_per_min : Float',
        '- min_fare : Float', '- night_surcharge : Float', '- seats : Integer',
        '- /pending_ride_count, … : Integer', '- /revenue_total : Float'],
        ['+ compute_fare(distance, durée, nuit) : Float', '+ action_new_ride()'])
    zone = _cls('Zone', 'vtc.zone', ['- name : Char {unique}', '- code : Char',
                                     '- /online_driver_count : Integer'], [])
    mail = ('<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="5" BGCOLOR="#f2f3f4">'
            '<TR><TD BGCOLOR="#d5d8dc"><I>MailThread</I><BR/><FONT POINT-SIZE="8">« mail.thread » (Odoo)</FONT></TD></TR>'
            '<TR><TD ALIGN="LEFT" BALIGN="LEFT">+ message_post()<BR ALIGN="LEFT"/>+ suivi des champs (tracking)<BR ALIGN="LEFT"/></TD></TR></TABLE>>')
    dot('classes', f'''digraph G {{
  rankdir=LR; nodesep=0.55; ranksep=1.25; splines=true;
  node [shape=plain, fontname="{FONT}", fontsize=9];
  edge [fontname="{FONT}", fontsize=9, dir=none, color="#2c3e50", labelfontsize=9, labeldistance=1.6];
  Client [label={client}];
  Course [label={ride}];
  Chauffeur [label={driver}];
  Vehicule [label={vehicle}];
  Categorie [label={cat}];
  Zone [label={zone}];
  Mail [label={mail}];
  Client -> Course [taillabel="1", headlabel="0..*", label="demande"];
  Course -> Chauffeur [taillabel="0..*", headlabel="0..1", label="effectuée par"];
  Course -> Vehicule [taillabel="0..*", headlabel="0..1", label="utilise"];
  Course -> Categorie [taillabel="0..*", headlabel="1", label="relève de"];
  Chauffeur -> Vehicule [taillabel="0..1", headlabel="0..*", label="conduit"];
  Vehicule -> Categorie [taillabel="0..*", headlabel="1", label="classé dans"];
  Chauffeur -> Zone [taillabel="0..*", headlabel="0..1", label="se trouve dans"];
  Course -> Zone [taillabel="0..*", headlabel="0..1", label="départ / arrivée"];
  Mail -> Client [dir=back, arrowtail=empty, style=solid, color="#7f8c8d"];
  Mail -> Course [dir=back, arrowtail=empty, color="#7f8c8d"];
  {{rank=same; Mail; Client}}
  {{rank=same; Chauffeur; Categorie}}
}}''')


def fig_states():
    common = f'''node [fontname="{FONT}", fontsize=10, shape=box, style="rounded,filled", fillcolor="#eaf2f8", penwidth=1.2];
  edge [fontname="{FONT}", fontsize=8.5, color="#2c3e50"];
  init [shape=circle, style=filled, fillcolor=black, label="", width=0.22, fixedsize=true];
  fin [shape=doublecircle, style=filled, fillcolor=black, label="", width=0.16, fixedsize=true];'''
    dot('etats_course', f'''digraph G {{ rankdir=LR; nodesep=0.6; ranksep=0.9; {common}
  req [label="Demandée"]; acc [label="Acceptée"]; prog [label="En cours"];
  done [label="Terminée", fillcolor="#d5f5e3"]; canc [label="Annulée", fillcolor="#fadbd8"];
  init -> req [label="créer / enregistrer"];
  req -> acc [label="accepter [chauffeur en ligne,\\npermis et documents valides]\\nou affectation automatique"];
  acc -> prog [label="démarrer"];
  prog -> done [label="terminer /\\ncalcul prix, commission"];
  req -> canc [label="annuler"]; acc -> canc [label="annuler"]; prog -> canc [label="annuler /\\nlibérer véhicule"];
  done -> fin; canc -> fin;
  {{rank=same; done; canc}}
}}''')
    dot('etats_chauffeur', f'''digraph G {{ rankdir=LR; nodesep=0.7; ranksep=1.0; {common}
  off [label="Hors ligne"]; on [label="En ligne", fillcolor="#d5f5e3"]; busy [label="En course", fillcolor="#fdebd0"];
  susp [label="Suspendu", fillcolor="#fadbd8"];
  init -> off [label="création"];
  off -> on [label="mettre en ligne [permis valide,\\nvéhicule disponible]"];
  on -> off [label="mettre hors ligne"];
  on -> busy [label="course acceptée"];
  busy -> on [label="course terminée\\nou annulée"];
  off -> susp [label="suspendre (admin)"]; on -> susp [label="suspendre (admin)"];
  susp -> off [label="réactiver (admin)"];
  off -> fin [label="archiver"];
}}''')
    dot('etats_vehicule', f'''digraph G {{ rankdir=LR; nodesep=0.6; ranksep=1.1; {common}
  av [label="Disponible", fillcolor="#d5f5e3"]; ride [label="En course", fillcolor="#fdebd0"];
  mt [label="Maintenance", fillcolor="#fadbd8"];
  init -> av; av -> ride [label="course démarrée"]; ride -> av [label="course terminée / annulée"];
  av -> mt [label="mettre en maintenance"]; mt -> av [label="remettre en service"];
}}''')


def fig_activite():
    dot('activite_course', f'''digraph G {{
  rankdir=TB; nodesep=0.45; ranksep=0.32;
  node [fontname="{FONT}", fontsize=9.5, shape=box, style="rounded,filled", fillcolor="#eaf2f8", penwidth=1.1];
  edge [fontname="{FONT}", fontsize=8.5, color="#2c3e50"];
  start [shape=circle, style=filled, fillcolor=black, label="", width=0.22, fixedsize=true];
  end1 [shape=doublecircle, style=filled, fillcolor=black, label="", width=0.16, fixedsize=true];
  end2 [shape=doublecircle, style=filled, fillcolor=black, label="", width=0.16, fixedsize=true];
  a1 [label="[Client] Demander une course\\n(téléphone / application)"];
  a2 [label="[Opérateur] Saisir la course : client,\\ndépart, destination, catégorie"];
  a3 [label="[Système] Calculer le prix estimé\\n(tarif minimum, majoration de nuit)", fillcolor="#fef9e7"];
  a4 [label="[Opérateur] Lancer l'affectation automatique"];
  a5 [label="[Système] Rechercher les véhicules disponibles\\net trier les chauffeurs (zone, note, charge)", fillcolor="#fef9e7"];
  d1 [shape=diamond, label="chauffeur\\ntrouvé ?", fillcolor="white", width=1.4, height=0.9];
  a6 [label="[Opérateur] Proposer une autre catégorie\\nou annuler la course", fillcolor="#fadbd8"];
  a7 [label="[Système] Affecter chauffeur + véhicule,\\ncourse « Acceptée », chauffeur « En course »", fillcolor="#fef9e7"];
  a8 [label="[Chauffeur] Rejoindre le client ;\\n[Opérateur] Démarrer la course"];
  a9 [label="[Chauffeur] Effectuer le trajet"];
  a10 [label="[Opérateur] Terminer la course"];
  a11 [label="[Système] Calculer durée, prix final, commission ;\\nlibérer le véhicule et le chauffeur", fillcolor="#fef9e7"];
  a12 [label="[Client] Payer et noter la course"];
  start -> a1 -> a2 -> a3 -> a4 -> a5 -> d1;
  d1 -> a6 [label="non"]; a6 -> end2;
  d1 -> a7 [label="oui"]; a7 -> a8 -> a9 -> a10 -> a11 -> a12 -> end1;
}}''')


def fig_sequences_detail():
    sequence_diagram(out('seq_dispatch.png'), [
        ('op', 'Opérateur', 'actor'), ('v', ':VueFormulaire', 'object'), ('r', ':vtc.ride', 'object'),
        ('vh', ':vtc.vehicle', 'object'), ('d', ':vtc.driver', 'object'), ('db', ':PostgreSQL', 'object')], [
        ('msg', 'op', 'v', '1 : clic « Affectation automatique »'),
        ('act', 'v'),
        ('msg', 'v', 'r', '2 : action_auto_assign()'),
        ('act', 'r'),
        ('self', 'r', "3 : _ensure_state('requested')"),
        ('msg', 'r', 'vh', '4 : search(catégorie, disponible, en ligne)'),
        ('act', 'vh'),
        ('msg', 'vh', 'db', '5 : SELECT … JOIN vtc_driver'),
        ('ret', 'db', 'vh', '6 : lignes'),
        ('ret', 'vh', 'r', '7 : véhicules candidats'),
        ('deact', 'vh'),
        ('self', 'r', '8 : filtrer (documents, permis) puis trier (zone, note, charge)'),
        ('frag', 'alt', '[aucun candidat]', 'v', 'db'),
        ('ret', 'r', 'v', '9 : UserError « Aucun chauffeur disponible »'),
        ('else', '[meilleur candidat trouvé]'),
        ('self', 'r', '10 : write(driver_id, vehicle_id)'),
        ('self', 'r', '11 : action_accept()'),
        ('msg', 'r', 'd', '12 : _check_can_work()'),
        ('msg', 'r', 'd', "13 : state = 'busy'"),
        ('msg', 'r', 'db', '14 : UPDATE vtc_ride, vtc_driver'),
        ('ret', 'r', 'v', '15 : True'),
        ('end',),
        ('deact', 'r'),
        ('ret', 'v', 'op', '16 : course « Acceptée »'),
        ('deact', 'v'),
    ], spacing=2.75)

    sequence_diagram(out('seq_terminer.png'), [
        ('op', 'Opérateur', 'actor'), ('v', ':VueFormulaire', 'object'), ('r', ':vtc.ride', 'object'),
        ('c', ':vtc.category', 'object'), ('vh', ':vtc.vehicle', 'object'), ('d', ':vtc.driver', 'object')], [
        ('msg', 'op', 'v', '1 : clic « Terminer »'),
        ('act', 'v'),
        ('msg', 'v', 'r', '2 : action_finish()'),
        ('act', 'r'),
        ('self', 'r', "3 : _ensure_state('in_progress')"),
        ('self', 'r', '4 : duration_min = fin − début'),
        ('msg', 'r', 'c', '5 : compute_fare(distance, durée, nuit)'),
        ('ret', 'c', 'r', '6 : prix'),
        ('self', 'r', '7 : _compute_amounts() : commission, part chauffeur'),
        ('msg', 'r', 'vh', "8 : state = 'available'"),
        ('msg', 'r', 'd', "9 : write(state='online', zone_id)"),
        ('ret', 'r', 'v', '10 : True'),
        ('deact', 'r'),
        ('ret', 'v', 'op', '11 : course « Terminée »'),
        ('deact', 'v'),
    ], spacing=2.75)


def fig_deploiement():
    dot('deploiement', f'''digraph G {{
  rankdir=LR; nodesep=0.5; ranksep=0.9; compound=true;
  node [fontname="{FONT}", fontsize=10, penwidth=1.2];
  edge [fontname="{FONT}", fontsize=9, color="#2c3e50"];
  pc [shape=box3d, style=filled, fillcolor="#eaf2f8", label="«device»\\nPoste utilisateur\\n────────────\\nNavigateur web\\n(Chrome, Firefox)"];
  subgraph cluster_host {{
    label="«device» Serveur hôte — Ubuntu 24.04 + Docker Engine"; fontname="{FONT}"; fontsize=10;
    style="filled"; fillcolor="#fbfcfc"; color="#566573";
    subgraph cluster_odoo {{ label="«container» odoo (image odoo:18)"; style="rounded,filled"; fillcolor="#fef5e7"; fontsize=10;
      srv [shape=component, style=filled, fillcolor="white", label="Serveur Odoo 18\\n(Python 3)"];
      mod [shape=component, style=filled, fillcolor="#fdebd0", label="vtc_management\\n/mnt/extra-addons"]; }}
    subgraph cluster_db {{ label="«container» odoo-db (image postgres:16)"; style="rounded,filled"; fillcolor="#e9f7ef"; fontsize=10;
      pg [shape=cylinder, style=filled, fillcolor="white", label="PostgreSQL 16"]; }}
    v1 [shape=folder, style=filled, fillcolor="#f4f6f6", label="volume\\nodoo-data"];
    v2 [shape=folder, style=filled, fillcolor="#f4f6f6", label="volume\\nodoo-db-data"];
    src [shape=folder, style=filled, fillcolor="#f4f6f6", label="./odoo/addons\\n(code source Git)"];
  }}
  pc -> srv [label="HTTP :8069", lhead=cluster_odoo];
  srv -> pg [label="TCP :5432", ltail=cluster_odoo, lhead=cluster_db];
  srv -> mod [style=dashed, arrowhead=none];
  src -> mod [style=dotted, label="montage"];
  srv -> v1 [style=dotted]; pg -> v2 [style=dotted];
}}''')


def fig_paquetages():
    dot('paquetages', f'''digraph G {{
  rankdir=TB; nodesep=0.3; ranksep=0.5;
  node [fontname="{FONT}", fontsize=9.5, shape=tab, style=filled, fillcolor="#fef9e7", penwidth=1.1];
  edge [fontname="{FONT}", fontsize=8, style=dashed, arrowhead=vee, color="#2c3e50"];
  root [label="vtc_management\\n__manifest__.py", fillcolor="#fdebd0"];
  models [label="models\\nzone, category, vehicle,\\ndriver, client, ride"];
  views [label="views\\nlist, form, kanban, search,\\ngraph, pivot, menus"];
  security [label="security\\ngroupes + ir.model.access.csv"];
  data [label="data\\nséquence, zones, catégories,\\ndonnées de démonstration"];
  tests [label="tests\\ntest_vtc.py (21 tests)"];
  static [label="static/description\\nicon.png"];
  base [label="base (Odoo)", fillcolor="#eaecee"]; mail [label="mail (Odoo)", fillcolor="#eaecee"];
  root -> models [arrowhead=none, style=solid]; root -> views [arrowhead=none, style=solid];
  root -> security [arrowhead=none, style=solid]; root -> data [arrowhead=none, style=solid];
  root -> tests [arrowhead=none, style=solid]; root -> static [arrowhead=none, style=solid];
  views -> models [label="«use»", constraint=false]; security -> models [label="«use»", constraint=false];
  tests -> models [label="«test»", constraint=false];
  models -> base [label="«import»"]; models -> mail [label="«import»"];
}}''')


if __name__ == '__main__':
    for fn in (fig_principe_vtc, fig_scrum, fig_gantt, fig_architecture_odoo, fig_mvc, fig_uc_global,
               fig_uc_courses, fig_uc_flotte, fig_ssd, fig_classes, fig_states, fig_activite,
               fig_sequences_detail, fig_deploiement, fig_paquetages):
        fn()
        print('ok', fn.__name__)
