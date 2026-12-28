"""last touches of the feature-animation look per shot: light, warmth, framing. Called by make2 after a shot is built."""
import bpy, math
from stage import *
def soft(st, loc, tgt, e, size, col, only=None):
    l = st.area(loc, tgt, e, size, col); l.visible_glossy = False
    if only: c = bpy.data.collections.new('Only'); [c.objects.link(o) for a in only for o in a.obs]; l.light_linking.receiver_collection = c
    return l
def glow(name, strength, col=None):
    m = bpy.data.materials.get(name)
    for n in (m.node_tree.nodes if m and m.node_tree else ()):
        q = n.inputs.get('Emission Strength') or (n.inputs.get('Strength') if n.type == 'EMISSION' else None)
        if q and q.default_value > 0:
            q.default_value = strength; c = n.inputs.get('Emission Color') or n.inputs.get('Color')
            if col and c and not c.is_linked: c.default_value = (*col, 1)
def polish(st, id):
    cols = {c.name.split('.')[0] for c in bpy.data.collections}; H = [a for a in st.actors.values() if a.kind == 'human']; man = st.actors.get('Man') or st.actors.get('Young')
    if 'Ext' in cols and 'Lab' not in cols and 'Lounge' not in cols:          # deck and coast: the house glows like a home, not like an office
        glow('LedWhite', 1.5, (1, .62, .30))
        for x in (-5, -1.2, 2.4, 6): p = st.point((x, 1.6, 1.7), 46, (1, .56, .24), .25); p.visible_glossy = False
    if 'Room26' in cols: glow('NightWin', .62)
    if id[:2] == '14':          # the lamp inside the hologram mirrored in the visor looked like a tear
        for o in bpy.data.objects:
            if o.type == 'LIGHT' and o.data.type == 'POINT': o.visible_glossy = False
    if id == '05b':
        a = soft(st, (.75, -2.6, 1.9), (.2, -.5, .8), 0, .7, (.42, .60, 1)); animate(a.data, 'energy', 0, lambda t: 16 * ease((t - 1.15) / .5), st.dur); b = st.point((.62, -.62, 1.0), 0, (.45, .95, 1), .08); animate(b.data, 'energy', 0, lambda t: 1.6 * ease((t - 1.15) / .4) * (1 - .8 * ease((t - 4.4) / .3)), st.dur)
    if id == '04a': soft(st, (.35, -.35, 1.9), (1.12, -1.0, 1.5), 5, .9, (1, .72, .44), H)
    if id == '12a':
        for y in (-13, -9.5, -6): soft(st, (-8.6, y, 3.6), (-10.5, y, .6), 60, .5, (1, .50, .18))
