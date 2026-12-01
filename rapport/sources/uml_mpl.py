"""Petits moteurs de rendu UML (cas d'utilisation, séquence, Gantt) basés sur matplotlib."""
import math
from datetime import date

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.dates as mdates  # noqa: E402
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon, Rectangle, Circle  # noqa: E402

plt.rcParams['font.family'] = 'DejaVu Sans'
LINE = '#1f2a44'
UC_FILL = '#e8f0fe'
UC_EDGE = '#3c5a99'
OBJ_FILL = '#fff6d5'
OBJ_EDGE = '#8a6d00'
ACT_FILL = '#dfe9f7'
DPI = 200


# ----------------------------------------------------------------------------
# Diagramme de cas d'utilisation
# ----------------------------------------------------------------------------
def _stick(ax, x, y, label, scale=1.0):
    """Bonhomme UML centré en x ; y = haut de la tête."""
    s = scale
    ax.add_patch(Circle((x, y - 0.18 * s), 0.16 * s, fill=False, lw=1.6, ec=LINE))
    ax.plot([x, x], [y - 0.34 * s, y - 0.85 * s], color=LINE, lw=1.6)
    ax.plot([x - 0.3 * s, x + 0.3 * s], [y - 0.5 * s, y - 0.5 * s], color=LINE, lw=1.6)
    ax.plot([x, x - 0.24 * s], [y - 0.85 * s, y - 1.2 * s], color=LINE, lw=1.6)
    ax.plot([x, x + 0.24 * s], [y - 0.85 * s, y - 1.2 * s], color=LINE, lw=1.6)
    ax.text(x, y - 1.38 * s, label, ha='center', va='top', fontsize=10, fontweight='bold', color=LINE)


def _ellipse_point(cx, cy, a, b, tx, ty):
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    t = 1.0 / math.sqrt((dx / a) ** 2 + (dy / b) ** 2)
    return cx + t * dx, cy + t * dy


def usecase_diagram(path, width, height, system, actors, usecases, links=(), rels=(), gens=(), notes=(),
                    extra=None):
    """
    system   : (x0, y0, x1, y1, titre)
    actors   : {id: (x, y_haut, libellé)}
    usecases : {id: (cx, cy, libellé, a, b)}   a, b = demi-axes
    links    : [(actor_id, uc_id)]
    rels     : [(uc_source, uc_cible, 'include'|'extend')]
    gens     : [(acteur_enfant, acteur_parent)]
    """
    fig, ax = plt.subplots(figsize=(width, height))
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.axis('off')
    x0, y0, x1, y1, title = system
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=True, fc='#fbfcfe', ec=LINE, lw=1.4))
    ax.text((x0 + x1) / 2, y1 - 0.15, title, ha='center', va='top', fontsize=11, fontweight='bold', color=LINE)

    for uid, (cx, cy, label, a, b) in usecases.items():
        ax.add_patch(Ellipse((cx, cy), 2 * a, 2 * b, fc=UC_FILL, ec=UC_EDGE, lw=1.3, zorder=3))
        ax.text(cx, cy, label, ha='center', va='center', fontsize=8.6, zorder=4, linespacing=1.15)

    def actor_anchor(aid, toward_x):
        x, y, _l = actors[aid]
        return (x + (0.32 if toward_x > x else -0.32), y - 0.55)

    for aid, uid in links:
        cx, cy, _l, a, b = usecases[uid]
        ax_, ay_ = actor_anchor(aid, cx)
        px, py = _ellipse_point(cx, cy, a, b, ax_, ay_)
        ax.plot([ax_, px], [ay_, py], color=LINE, lw=1.0, zorder=2)

    for src, dst, kind in rels:
        sx, sy, _l, sa, sb = usecases[src]
        dx, dy, _l2, da, db = usecases[dst]
        p0 = _ellipse_point(sx, sy, sa, sb, dx, dy)
        p1 = _ellipse_point(dx, dy, da, db, sx, sy)
        if kind == 'gen':
            ax.annotate('', xy=p1, xytext=p0, zorder=2,
                        arrowprops=dict(arrowstyle='-|>', color=LINE, lw=1.1, fc='white', mutation_scale=16))
        else:
            ax.annotate('', xy=p1, xytext=p0, zorder=2,
                        arrowprops=dict(arrowstyle='->', ls=(0, (4, 3)), color=UC_EDGE, lw=1.0,
                                        mutation_scale=12))
        if kind == 'gen':
            continue
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        ax.text(mx, my, f'«{kind}»', fontsize=7.8, color=UC_EDGE, ha='center', va='center', style='italic',
                bbox=dict(fc='white', ec='none', pad=0.5), zorder=5)

    for child, parent in gens:
        cx_, cy_, _l = actors[child]
        px_, py_, _l2 = actors[parent]
        start = (cx_, cy_ - 1.65 if py_ < cy_ else cy_ + 0.05)
        end = (px_, py_ + 0.05 if py_ < cy_ else py_ - 1.65)
        ax.annotate('', xy=end, xytext=start,
                    arrowprops=dict(arrowstyle='-|>', color=LINE, lw=1.2, fc='white', mutation_scale=18))

    for (nx, ny, text) in notes:
        ax.text(nx, ny, text, fontsize=8, ha='left', va='top', color='#444',
                bbox=dict(boxstyle='round,pad=0.4', fc='#fffbe6', ec='#c9b458'))

    for aid, (x, y, label) in actors.items():
        _stick(ax, x, y, label)
    if extra:
        extra(ax)

    fig.savefig(path, dpi=DPI, bbox_inches='tight', facecolor='white')
    plt.close(fig)


# ----------------------------------------------------------------------------
# Diagramme de séquence
# ----------------------------------------------------------------------------
def sequence_diagram(path, participants, steps, spacing=3.0, step_h=0.55, width=None):
    """
    participants : [(id, libellé, 'actor'|'object')]
    steps        : liste de tuples
        ('msg', src, dst, texte)          appel synchrone
        ('ret', src, dst, texte)          retour (pointillés)
        ('self', p, texte)                appel réflexif
        ('act', p) / ('deact', p)         barre d'activation
        ('frag', 'alt'|'loop'|'opt', '[cond]', p_first, p_last)
        ('else', '[cond]')
        ('end',)
        ('gap', h)
    """
    xs = {pid: 1.2 + i * spacing for i, (pid, _l, _k) in enumerate(participants)}
    W = width or (xs[participants[-1][0]] + 1.6)
    # pré-calcul de la hauteur
    y = 1.6
    for st in steps:
        k = st[0]
        y += {'msg': step_h, 'ret': step_h, 'self': step_h + 0.35, 'frag': 0.55, 'else': 0.45,
              'end': 0.3, 'act': 0, 'deact': 0.05, 'gap': st[1] if k == 'gap' else 0}.get(k, 0)
    H = y + 0.5
    fig, ax = plt.subplots(figsize=(W, H))
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis('off')

    # en-têtes
    for pid, label, kind in participants:
        x = xs[pid]
        if kind == 'actor':
            ax.add_patch(Circle((x, 0.22), 0.13, fill=False, lw=1.4, ec=LINE))
            ax.plot([x, x], [0.35, 0.72], color=LINE, lw=1.4)
            ax.plot([x - 0.22, x + 0.22], [0.47, 0.47], color=LINE, lw=1.4)
            ax.plot([x, x - 0.18], [0.72, 0.98], color=LINE, lw=1.4)
            ax.plot([x, x + 0.18], [0.72, 0.98], color=LINE, lw=1.4)
            ax.text(x, 1.08, label, ha='center', va='top', fontsize=9, fontweight='bold')
        else:
            w = max(1.5, 0.083 * len(label) + 0.4)
            ax.add_patch(FancyBboxPatch((x - w / 2, 0.45), w, 0.7, boxstyle='round,pad=0.02',
                                        fc=OBJ_FILL, ec=OBJ_EDGE, lw=1.2))
            ax.text(x, 0.8, label, ha='center', va='center', fontsize=9, fontweight='bold')

    active = {pid: [] for pid, _l, _k in participants}
    bars = []
    frags = []
    y = 1.6

    def edge_x(pid, toward):
        x = xs[pid]
        if active[pid]:
            off = 0.07 + 0.05 * (len(active[pid]) - 1)
            return x + (off if toward > x else -off)
        return x

    for st in steps:
        k = st[0]
        if k == 'act':
            active[st[1]].append(y - 0.15)
        elif k == 'deact':
            y += 0.05
            start = active[st[1]].pop()
            bars.append((st[1], start, y, len(active[st[1]])))
        elif k in ('msg', 'ret'):
            y += step_h
            _k, src, dst, text = st
            x0 = edge_x(src, xs[dst])
            x1 = edge_x(dst, xs[src])
            if k == 'msg':
                ax.annotate('', xy=(x1, y), xytext=(x0, y),
                            arrowprops=dict(arrowstyle='-|>', color=LINE, lw=1.1, mutation_scale=12))
            else:
                ax.annotate('', xy=(x1, y), xytext=(x0, y),
                            arrowprops=dict(arrowstyle='->', color=LINE, lw=1.0, ls=(0, (4, 3)),
                                            mutation_scale=11))
            ax.text((x0 + x1) / 2, y - 0.06, text, ha='center', va='bottom', fontsize=8.2,
                    style='italic' if k == 'ret' else 'normal')
        elif k == 'self':
            y += step_h
            _k, p, text = st
            x = edge_x(p, xs[p] + 1)
            ax.plot([x, x + 0.45, x + 0.45], [y, y, y + 0.3], color=LINE, lw=1.1)
            ax.annotate('', xy=(x + 0.02, y + 0.3), xytext=(x + 0.45, y + 0.3),
                        arrowprops=dict(arrowstyle='-|>', color=LINE, lw=1.1, mutation_scale=11))
            ax.text(x + 0.55, y + 0.15, text, ha='left', va='center', fontsize=8.2)
            y += 0.35
        elif k == 'frag':
            y += 0.3
            _k, op, cond, pf, pl = st
            frags.append([op, cond, xs[pf] - 0.75 - 0.12 * len(frags), xs[pl] + 0.9 + 0.12 * len(frags), y, []])
            ax.text(frags[-1][2] + 0.75, y + 0.12, cond, fontsize=8, ha='left', va='center',
                    color='#7a4b00', fontweight='bold')
            y += 0.25
        elif k == 'else':
            y += 0.25
            f = frags[-1]
            f[5].append(y)
            ax.plot([f[2], f[3]], [y, y], color='#7a4b00', lw=0.9, ls=(0, (5, 3)))
            ax.text(f[2] + 0.75, y + 0.13, st[1], fontsize=8, ha='left', va='center', color='#7a4b00',
                    fontweight='bold')
            y += 0.2
        elif k == 'end':
            y += 0.3
            op, cond, fx0, fx1, fy0, _el = frags.pop()
            ax.add_patch(Rectangle((fx0, fy0), fx1 - fx0, y - fy0, fill=False, ec='#7a4b00', lw=1.0))
            ax.add_patch(Polygon([(fx0, fy0), (fx0 + 0.62, fy0), (fx0 + 0.62, fy0 + 0.17),
                                  (fx0 + 0.52, fy0 + 0.27), (fx0, fy0 + 0.27)],
                                 closed=True, fc='#fdebd0', ec='#7a4b00', lw=1.0))
            ax.text(fx0 + 0.07, fy0 + 0.135, op, fontsize=8, fontweight='bold', va='center', color='#7a4b00')
        elif k == 'gap':
            y += st[1]

    for pid, _l, _k in participants:
        ax.plot([xs[pid], xs[pid]], [1.25, H - 0.2], color='#888', lw=0.9, ls=(0, (5, 4)), zorder=0)
    for pid, y0, y1, lvl in bars:
        x = xs[pid] + 0.05 * lvl
        ax.add_patch(Rectangle((x - 0.07, y0), 0.14, y1 - y0, fc='white', ec=LINE, lw=1.0, zorder=1))

    fig.savefig(path, dpi=DPI, bbox_inches='tight', facecolor='white')
    plt.close(fig)


# ----------------------------------------------------------------------------
# Diagramme de Gantt
# ----------------------------------------------------------------------------
def gantt(path, tasks, milestones=()):
    """tasks : [(libellé, date_début, date_fin, couleur)]"""
    fig, ax = plt.subplots(figsize=(10, 0.45 * len(tasks) + 1.4))
    for i, (label, d0, d1, color) in enumerate(tasks):
        ax.barh(i, (d1 - d0).days + 1, left=mdates.date2num(d0), height=0.55, color=color,
                edgecolor='#333', lw=0.6)
        ax.text(mdates.date2num(d1) + 1.2, i, f"{(d1 - d0).days + 1} j", va='center', fontsize=8, color='#333')
    for label, d in milestones:
        ax.axvline(mdates.date2num(d), color='#c0392b', ls='--', lw=1)
        ax.text(mdates.date2num(d), -0.9, label, color='#c0392b', fontsize=8, ha='center')
    ax.set_yticks(range(len(tasks)))
    ax.set_yticklabels([t[0] for t in tasks], fontsize=9)
    ax.invert_yaxis()
    ax.xaxis_date()
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m'))
    ax.tick_params(axis='x', labelsize=8)
    ax.grid(axis='x', color='#ddd', lw=0.6)
    ax.set_axisbelow(True)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.set_xlabel('Semaines (année universitaire 2026–2027)', fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=DPI, facecolor='white')
    plt.close(fig)


__all__ = ['usecase_diagram', 'sequence_diagram', 'gantt', 'date']
