import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/lib')
import bpy, math, random, numpy as np
from mathutils import Vector, Matrix, noise
import kit; from kit import *
OUT = os.environ.get('FILM_ASSETS', '/tmp/claude-0/s/888709046656/scratchpad/assets')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; M = kit.mats()
for n in ('code', 'dash1', 'dash2', 'dash3', 'poster', 'win'): i = bpy.data.images.load(f'{OUT}/screens/{n}.png'); i.name = n; i.pack()
def coll(name, fn):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[name]; fn()
woodchip = noise_mat('Woodchip', (.70, .71, .71), (.76, .76, .75), 5, (.85, .92), 1.0, 85, 3, bdist=.006, spec=.25)
# ================================================================= 2026: the small room
def room26():
    """mirror wall at y=0 (camera looks +y); room spans x -1.7..1.7, y -2.8..0, z 0..2.5"""
    W = woodchip
    part('Walls', lambda r: (r.box((0, .06, 1.25), (3.6, .1, 2.5), W, '', 0), r.box((1.75, -1.4, 1.25), (.1, 2.9, 2.5), W, '', 0), r.box((-1.75, -1.4, 1.25), (.1, 2.9, 2.5), W, '', 0), r.box((0, -2.85, 1.25), (3.6, .1, 2.5), W, '', 0), r.box((0, -1.4, 2.55), (3.6, 3, .1), W, '', 0)))
    part('Floor', lambda r: [r.box((-1.7 + .1 + i * .2, -1.4, -.02), (.196, 3, .04), M['wood'], '', .002) for i in range(18)]); part('Base', lambda r: (r.box((0, .0, .04), (3.4, .02, .08), M['white'], '', .002), r.box((0, -2.79, .04), (3.4, .02, .08), M['white'], '', .002)))
    # mirror
    mm, nt, b = nodes('Mirror'); setp(b, color=(.90, .92, .91), rough=.0, metal=1); part('MirrorG', lambda r: r.box((-.35, .004, 1.45), (.62, .004, 1.10), mm, '', 0)); part('MirrorF', lambda r: (r.box((-.35 - .325, .0, 1.45), (.03, .03, 1.16), M['black'], '', .003), r.box((-.35 + .325, .0, 1.45), (.03, .03, 1.16), M['black'], '', .003), r.box((-.35, .0, 2.015), (.68, .03, .03), M['black'], '', .003), r.box((-.35, .0, .885), (.68, .03, .03), M['black'], '', .003)))
    # desk right of the mirror, against the +y wall
    part('Desk', lambda r: (r.box((.95, -.36, .74), (1.35, .66, .035), M['wood'], '', .004), *[r.box((.95 + x * .63, -.36 + y * .28, .36), (.045, .045, .72), M['black'], '', .003) for x in (1, -1) for y in (1, -1)]))
    lp = empty('Laptop', (1.18, -.26, .76)); lp.rotation_euler.z = math.radians(-14); part('LapB', lambda r: (r.box((0, 0, .008), (.34, .24, .016), M['grey'], '', .004), *[r.box((-.13 + i * .0215, -.01 + j * .022, .0175), (.018, .018, .003), M['black'], '', .001) for i in range(13) for j in range(4)]), lp); l2 = empty('LapL', (0, .12, .015), lp); l2.rotation_euler.x = math.radians(-16); part('LapS', lambda r: r.box((0, .006, .115), (.34, .008, .23), M['grey'], '', .003), l2); q = screen_quad(.32, .20, bpy.data.images['code'], 1.6, 'Lap'); q.parent = l2; q.location = (0, .001, .118)
    lamp = empty('Lamp', (.42, -.15, .757)); part('LampM', lambda r: (r.cyl((0, 0, 0), (0, 0, .02), .075, M['black'], ''), r.limb((0, 0, .02), (.03, .0, .27), [(0, .007), (1, .007)], M['steel'], '', 12), r.limb((.03, 0, .27), (.14, -.05, .44), [(0, .007), (1, .007)], M['steel'], '', 12), r.limb((.13, -.045, .46), (.20, -.09, .36), [(0, .025), (.3, .032), (1, .07)], M['orange'], '', 28)), lamp); part('LampB', lambda r: r.ball((.195, -.087, .372), .026, M['warm'], ''), lamp)
    rnd = random.Random(3)
    def clutter(r):
        for i in range(26):
            x, y = .45 + rnd.random() * 1.1, -.62 + rnd.random() * .30; k = rnd.random()
            if k < .35: r.cyl((x, y, .758), (x, y, .764), .006 + rnd.random() * .004, M['steel'], '', 8)
            elif k < .6: r.box((x, y, .762), (.012 + .02 * rnd.random(), .008, .006), rnd.choice([M['blue'], M['pcb'], M['black'], M['copper']]), '', .001)
            else: a = V((x, y, .761)); r.limb(a, a + V((rnd.uniform(-.08, .08), rnd.uniform(-.04, .04), 0)), [(0, .0016), (1, .0016)], rnd.choice([M['orange'], M['blue'], M['black']]), '', 6)
        r.box((1.42, -.50, .775), (.20, .13, .035), M['pcb'], '', .003); r.box((1.40, -.30, .80), (.16, .12, .085), simple('BoxBlue', color=(.02, .09, .22), rough=.5), '', .004); r.box((.62, -.52, .7605), (.21, .297, .002), M['paper'], '', 0, Matrix.Rotation(.3, 3, 'Z')); r.box((.60, -.50, .762), (.21, .297, .002), M['paper'], '', 0, Matrix.Rotation(-.12, 3, 'Z'))
        r.cyl((.66, -.56, .77), (.50, -.44, .77), .009, M['yellow'], '', 12); r.cyl((.50, -.44, .77), (.46, -.41, .77), .004, M['steel'], '', 8)
    part('Clutter', clutter); mg = mug(M['blue'], 'Mug26'); mg.location = (1.50, -.16, .757)
    books((.95, -.13, 1.45), .9, .24, .17, 0, 5); part('Shelf', lambda r: r.box((.95, -.11, 1.435), (1.0, .22, .025), M['wood'], '', .003)); po = screen_quad(.42, .595, bpy.data.images['poster'], 0, 'Pos'); po.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .7
    nt = po.data.materials[0].node_tree; nt.links.new(nt.nodes['Image Texture'].outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0; po.location = (-1.695, -1.0, 1.55); po.rotation_euler.z = math.radians(90)
    # behind him (seen in the mirror): bed, window at night, shelf
    part('Bed', lambda r: (r.box((-.95, -2.25, .24), (1.4, .95, .30), M['walnut'], '', .01), r.box((-.95, -2.25, .47), (1.36, .92, .20), M['paper'], '', .06), r.box((-.75, -2.25, .55), (1.0, .96, .14), simple('Blanket', color=(.05, .10, .17), rough=.95), '', .06), r.box((-1.42, -2.25, .62), (.34, .60, .14), M['paper'], '', .06)))
    nm = emissive('NightWin', (.05, .09, .20), 1.2); part('Win', lambda r: (r.box((.75, -2.795, 1.55), (.95, .01, 1.1), nm, '', 0), *[r.box((.75 + x, -2.78, 1.55), (.05, .04, 1.2), M['white'], '', .004) for x in (-.5, 0, .5)], *[r.box((.75, -2.78, 1.55 + z), (1.05, .04, .05), M['white'], '', .004) for z in (-.57, .57)], *[r.box((.36 + rnd.random() * .8, -2.788, 1.1 + rnd.random() * .5), (.016, .002, .012), M['warm'], '', 0) for _ in range(14)]))
# ================================================================= lab
def lab():
    W, H, Y0, Y1 = 9.5, 6.6, -17, 17
    part('LFloor', lambda r: (r.box((0, 0, -.05), (2 * W, 34, .1), M['floor'], '', 0), *[r.box((0, y, .0005), (2 * W, .012, .001), M['graph'], '', 0) for y in range(-16, 17, 4)], *[r.box((s * 1.75, 0, .0012), (.07, 32, .0012), M['yellow'], '', 0) for s in (1, -1)], r.box((0, 3.8, .001), (.0, 0, 0), M['graph'], '', 0)))
    part('LWalls', lambda r: (r.box((-W - .1, 0, H / 2), (.2, 34, H), M['conc'], '', 0), r.box((W + .1, 0, H / 2), (.2, 34, H), M['conc'], '', 0), r.box((0, 0, H + .1), (2 * W, 34, .2), M['grey'], '', 0), *[r.box((s * (W - .02), y, 3.3), (.05, 3.9, .012), M['graph'], '', 0) for s in (1, -1) for y in range(-14, 16, 4)]))
    # structure: ribs + trusses + ducts
    def ribs(r):
        for y in range(-16, 17, 4):
            for s in (1, -1): r.box((s * (W - .18), y, H / 2), (.36, .30, H), M['graph'], '', .02); r.box((s * (W - .8), y, H - .5), (1.4, .16, .16), M['graph'], '', .01, Matrix.Rotation(s * -.7, 3, 'Y'))
            r.box((0, y, H - .16), (2 * W, .26, .30), M['graph'], '', .02); r.box((0, y, H - .85), (2 * W - 2, .09, .09), M['graph'], '', .01)
            for k in range(-8, 8): r.limb((k, y, H - .85), (k + .5, y, H - .3), [(0, .022), (1, .022)], M['graph'], '', 6); r.limb((k + .5, y, H - .3), (k + 1, y, H - .85), [(0, .022), (1, .022)], M['graph'], '', 6)
        for x, rd, m in ((-6.6, .26, M['alu']), (7.2, .20, M['alu']), (6.6, .07, M['orange']), (6.4, .07, M['blue'])): r.cyl((x, -16.8, H - 1.15), (x, 16.8, H - 1.15), rd, m, '', 24, .02)
        for y in range(-15, 16, 3): r.cyl((-6.6, y - .04, H - 1.15), (-6.6, y + .04, H - 1.15), .285, M['graph'], '', 24, .02)
        for x in (-3.2, 3.2): r.box((x, 0, H - 1.0), (.30, 33, .05), M['graph'], '', 0)
    part('LRibs', ribs)
    for i, y in enumerate(range(-14, 16, 4)): 
        for s in (-1, 1): part(f'Strip_{i}_{"L" if s < 0 else "R"}', lambda r: (r.box((0, 0, 0), (.11, 3.1, .035), M['graph'], '', .004)), None, (s * 3.2, y, H - 1.42)); part(f'StripE_{i}_{"L" if s < 0 else "R"}', lambda r: r.box((0, 0, -.022), (.075, 3.0, .012), emissive(f'StripMat{i}', (.90, .95, 1.0), 9), '', 0), None, (s * 3.2, y, H - 1.42))
    # north window wall
    def win(r):
        for x in np.linspace(-W, W, 9): r.box((x, 17, H / 2), (.09, .22, H), M['graph'], '', .008)
        for z in (.05, 2.6, H - .05): r.box((0, 17, z), (2 * W, .18, .10), M['graph'], '', .008)
    part('LWin', win); g = part('LGlass', lambda r: r.box((0, 17, H / 2), (2 * W, .01, H), M['glass'], '', 0)); g.visible_shadow = False
    # south wall with the big sliding door opening (x -1.9..1.9, z 0..3.4)
    part('LSouth', lambda r: (r.box((-5.7, -17.1, H / 2), (7.6, .2, H), M['conc'], '', 0), r.box((5.7, -17.1, H / 2), (7.6, .2, H), M['conc'], '', 0), r.box((0, -17.1, 5.0), (3.8, .2, 3.2), M['conc'], '', 0), *[r.box((s * 1.95, -17, 1.72), (.14, .34, 3.5), M['orange'], '', .01) for s in (1, -1)], r.box((0, -17, 3.45), (4.04, .34, .14), M['orange'], '', .01)))
    for s, n in ((-1, 'DoorL'), (1, 'DoorR')): part(n, lambda r: (r.box((0, 0, 0), (1.88, .10, 3.34), M['white'], '', .02), r.box((0, -.055, 0), (1.5, .012, 2.7), M['grey'], '', .02), r.box((-s * .80, -.06, 0), (.05, .02, 3.2), M['teal'], '', 0), r.box((0, .055, 0), (1.5, .012, 2.7), M['grey'], '', .02)), None, (s * .95, -17.12, 1.70))
    # robot cells (left)
    def cell(r):
        for y in (-12, -7, -2): r.box((-5.4, y, .04), (3.4, 3.6, .08), M['grey'], '', .02); [r.box((-5.4 + sx * 1.72, y, .55), (.03, 3.5, .03), M['yellow'], '', 0) for sx in (1,)]; [r.cyl((-3.68, y + k * 1.7, .08), (-3.68, y + k * 1.7, 1.0), .03, M['yellow'], '', 12) for k in (1, -1)]; r.box((-3.68, y, .98), (.04, 3.4, .04), M['yellow'], '', .005)
    part('Cells', cell); 
    def belt(r):
        r.box((-7.4, -7, .72), (.80, 13.6, .06), M['rub'], '', .02); [r.box((-7.4 + s * .43, -7, .74), (.07, 13.7, .14), M['alu'], '', .008) for s in (1, -1)]; [r.box((-7.4 + s * .38, y, .35), (.08, .08, .70), M['graph'], '', .005) for s in (1, -1) for y in np.linspace(-13.6, -.4, 8)]
        for y in np.linspace(-13.7, -.3, 60): r.cyl((-7.78, y, .68), (-7.02, y, .68), .028, M['steel'], '', 10)
    part('Belt', belt)
    for i, y in enumerate((-12, -7, -2)): a = robot_arm(f'Arm{i}', 1.12, [M['orange'], M['white'], M['orange']][i]); a['root'].location = (-5.5, y, .08); a['root'].rotation_euler.z = math.radians(-90)
    # printers + racks (right)
    rnd = random.Random(8)
    def bench(r):
        r.box((7.9, -8.6, .72), (1.5, 9.6, .06), M['walnut'], '', .008); [r.box((7.9 + x, y, .35), (.07, .07, .7), M['graph'], '', .004) for x in (-.66, .66) for y in np.linspace(-13.2, -4, 6)]; r.box((7.9, -8.6, .18), (1.3, 9.2, .03), M['grey'], '', .004)
        for y in np.arange(-13, -4, .55): r.box((7.9 + rnd.uniform(-.2, .2), y, .33), (.5 + rnd.random() * .3, .38, .24), rnd.choice([M['blue'], M['grey'], M['orange'], M['graph']]), '', .02)
    part('PBench', bench)
    for i, y in enumerate(np.linspace(-12.6, -4.6, 7)): printer(f'Pr{i}', (7.75, y, .75), i % 3, math.radians(-90))
    # mezzanine right with railing
    def mezz(r):
        r.box((7.6, 4.5, 3.25), (3.8, 25, .16), M['graph'], '', .01); r.box((5.72, 4.5, 3.25), (.06, 25, .30), M['orange'], '', .005); r.box((5.74, 4.5, 4.35), (.05, 25, .05), M['alu'], '', .008); r.box((5.74, 4.5, 3.9), (.025, 25, .025), M['alu'], '', 0); [r.box((5.74, y, 3.85), (.04, .04, 1.05), M['alu'], '', .004) for y in np.arange(-7.8, 17, 1.6)]; [r.cyl((5.9, y, 0), (5.9, y, 3.2), .09, M['graph'], '') for y in (-7.6, 0, 8, 16)]
        for i in range(17): r.box((6.6, -13.2 + i * .33, .20 + i * .185), (1.1, .30, .04), M['alu'], '', .004)
        for s in (-.56, .56): r.limb((6.6 + s, -13.4, .1), (6.6 + s, -7.7, 3.3), [(0, .05), (1, .05)], M['graph'], '', 6)
        for y in np.arange(-6, 16, 2.4): r.box((9.0, y, 4.3), (.7, 1.9, 1.9), M['grey'], '', .02); [r.box((8.63, y - .6 + .3 * k, 3.7 + .28 * j), (.02, .22, .16), rnd.choice([M['blue'], M['graph'], M['orange'], M['white']]), '', .004) for k in range(5) for j in range(5)]
        for y in np.arange(-6, 16, 1.2): r.box((6.4, y, 3.155), (.05, .8, .015), M['led'], '', 0)
    part('Mezz', mezz)
    # humanoid dock row (right, under mezzanine)
    part('Dock', lambda r: [(r.box((7.4, y, .06), (1.1, 1.0, .12), M['graph'], '', .03), r.box((7.9, y, 1.2), (.16, .8, 2.3), M['grey'], '', .03), r.box((7.80, y, 2.2), (.03, .5, .03), M['amber'], '', 0), r.box((7.80, y - .33, 1.2), (.02, .02, 1.7), M['teal'], '', 0), r.box((7.80, y + .33, 1.2), (.02, .02, 1.7), M['teal'], '', 0)) for y in np.arange(-1.2, 7.5, 1.45)])
    # ring experiment (NE)
    def ringm(r):
        c = V((5.0, 12.2, 1.9)); n = 40
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; r.limb(c + V((1.35 * math.cos(a), 0, 1.35 * math.sin(a))), c + V((1.35 * math.cos(b), 0, 1.35 * math.sin(b))), [(0, .10), (1.02, .10)], M['steel'] if i % 5 else M['copper'], '', 14)
            if i % 5 == 0: d = V((math.cos(a), 0, math.sin(a))); r.box(c + d * 1.40, (.34, .46, .30), M['white'], '', .03, Matrix.Rotation(-a, 3, 'Y')); r.box(c + d * 1.40 + V((0, -.24, 0)), (.16, .012, .05), M['teal'], '', 0, Matrix.Rotation(-a, 3, 'Y')); r.limb(c + d * 1.55, c + d * 1.9 + V((0, .5, 0)), [(0, .035), (1, .035)], M['orange'], '', 10)
        r.box((5, 12.2, .12), (3.2, 1.5, .24), M['graph'], '', .03); [r.box((5 + s * 1.1, 12.2, .5), (.35, .8, .7), M['graph'], '', .03) for s in (1, -1)]
    part('RingExp', ringm); part('RingCore', lambda r: r.ball((5.0, 12.2, 1.9), .30, emissive('CoreBlue', (.25, .55, 1.0), 14), ''))
    # central bench
    def cb(r):
        r.box((0, 4, .90), (3.2, 1.35, .07), M['black'], '', .02); r.box((0, 4, .85), (3.0, 1.15, .06), M['alu'], '', .01); r.box((0, 4, .45), (2.2, .75, .78), M['graph'], '', .03); r.box((0, 4, .05), (2.4, .95, .10), M['rub'], '', .02); r.box((0, 3.618, .7), (1.9, .012, .03), M['amber'], '', 0)
        r.cyl((0, 4, .935), (0, 4, .955), .30, M['graph'], '', 48); r.cyl((0, 4, .952), (0, 4, .960), .27, emissive('ProjBlue', (.10, .55, 1.0), 2.5), '', 48); r.cyl((0, 4, .955), (0, 4, .964), .235, M['black'], '', 48)
        for x, y, m in ((1.15, 3.75, 'orange'), (1.22, 3.82, 'steel'), (-1.2, 3.7, 'yellow')): r.cyl((x, y, .945), (x + .18, y + .05, .945), .010, M[m], '', 12)
        for i in range(16): r.box((-1.25 + (i % 4) * .055, 4.1 + (i // 4) * .055, .945), (.04, .04, .02), rnd.choice([M['pcb'], M['copper'], M['steel'], M['blue']]), '', .002)
        r.box((-1.12, 4.18, .937), (.28, .28, .006), M['grey'], '', .002)
    part('CBench', cb); monitor((1.15, 4.42, 1.28), .62, .36, 'dash2', math.radians(18), 0); monitor((-1.15, 4.50, 1.28), .62, .36, 'code', math.radians(-18), 0)
    # showcase with v0.1 (left, by the north window)
    def case(r):
        r.box((-5.6, 9, .45), (.80, .80, .90), M['walnut'], '', .01); r.box((-5.6, 9, .92), (.86, .86, .04), M['black'], '', .006); r.box((-5.6, 9, 2.06), (.84, .84, .03), M['black'], '', .006); [r.box((-5.6 + x * .40, 9 + y * .40, 1.49), (.014, .014, 1.12), M['graph'], '', 0) for x in (1, -1) for y in (1, -1)]; [r.box((-5.6, 9 + q * .36, 2.038), (.70, .014, .010), M['warm'], '', 0) for q in (-1, 1)]; r.box((-5.6, 8.595, .70), (.36, .008, .12), M['alu'], '', .003)
    part('Case', case); g = part('CaseGlass', lambda r: [r.box((-5.6 + x, 9 + y, 1.49), (sx, sy, 1.10), kit.glass('CaseGl', (.975, .985, .985), 1.16, .012), '', 0) for x, y, sx, sy in ((.4, 0, .004, .79), (-.4, 0, .004, .79), (0, .4, .79, .004), (0, -.4, .79, .004))]); g.visible_shadow = False; text('HAMUDI v0.1', .042, (-5.6, 8.589, .722), M['graph']); text('2026', .030, (-5.6, 8.589, .674), M['graph'])
    # left wall shelves + screens
    def shelf(r):
        for y in np.arange(2, 7.4, 1.8):
            for z in (.5, 1.1, 1.7, 2.3): r.box((-9.0, y, z), (.6, 1.7, .03), M['alu'], '', .003); [r.box((-9.0 + rnd.uniform(-.08, .08), y - .7 + k * .28, z + .02 + .11), (.30, .20 + rnd.random() * .06, .12 + rnd.random() * .16), rnd.choice([M['blue'], M['graph'], M['orange'], M['white'], M['grey'], M['copper']]), '', .012) for k in range(6)]
            [r.box((-9.0 + sx * .28, y + sy * .84, 1.35), (.04, .04, 2.7), M['graph'], '', .003) for sx in (1, -1) for sy in (1, -1)]
    part('Shelves', shelf)
    for i, (y, z, n) in enumerate(((-12, 2.6, 'dash1'), (-7, 2.6, 'dash3'), (-2, 2.6, 'dash1'))): m = monitor((-9.2, y, z), 2.2, 1.24, n, math.radians(90), 0, False, 2.0)
    # suspended aircraft skeleton
    def craft(r):
        c = V((0, 9.5, 4.55)); r.limb(c + V((0, -2.2, 0)), c + V((0, 2.3, .1)), [(0, .03), (.12, .24), (.35, .36), (.6, .30), (.9, .10), (1, .04)], M['white'], '', 28); r.limb(c + V((0, -1.75, .10)), c + V((0, -.6, .24)), [(0, .10), (.5, .23), (1, .16)], M['black'], '', 24)
        for s in (1, -1):
            for k in range(9): x = s * (.4 + k * .42); r.box(c + V((x, .1 + k * .05, .05 + .02 * k)), (.022, .95 - k * .07, .09), M['alu'], '', .003)
            r.limb(c + V((s * .3, -.2, .05)), c + V((s * 4.0, .25, .22)), [(0, .045), (1, .02)], M['orange'], '', 10); r.limb(c + V((s * .3, .5, .05)), c + V((s * 4.0, .6, .22)), [(0, .03), (1, .015)], M['alu'], '', 10); r.cyl(c + V((s * 2.1, -.45, .05)), c + V((s * 2.1, .30, .08)), .20, M['graph'], ''); [r.cyl(c + V((s * x_, .1, .2)), c + V((s * x_, .1, 1.75)), .006, M['steel'], '', 6) for x_ in (.8, 2.6)]
    part('Craft', craft)
    for l, h, sd in (((-3.0, 14.6, 0), 1.7, 1), ((-7.6, 15.2, 0), 2.0, 2), ((2.6, 15.4, 0), 1.4, 3), ((3.4, -15.4, 0), 1.6, 4), ((-3.2, -15.6, 0), 1.7, 5)): plant(l, h, 26, sd)
    part('Lounge', lambda r: (r.box((-1.2, 13.4, .22), (2.0, .85, .26), M['leather'], '', .06), r.box((-1.2, 13.05, .55), (2.0, .22, .55), M['leather'], '', .07), r.box((-1.2, 14.6, .30), (1.0, .55, .05), M['walnut'], '', .01), r.box((-1.2, 14.6, .15), (.5, .3, .28), M['graph'], '', .01)))
    # tool wall trolley
    part('Trolley', lambda r: (r.box((2.6, 5.9, .48), (.75, .5, .78), M['orange'], '', .02), *[r.box((2.6, 5.643, .20 + .15 * k), (.62, .012, .11), M['graph'], '', .006) for k in range(5)], *[r.box((2.6, 5.632, .235 + .15 * k), (.30, .02, .014), M['alu'], '', .003) for k in range(5)], r.box((2.6, 5.9, .885), (.78, .53, .03), M['rub'], '', .008), *[r.cyl((2.6 + x, 5.9 + y, .03), (2.6 + x, 5.9 + y, .11), .04, M['rub'], '') for x in (.3, -.3) for y in (.18, -.18)]))
# ================================================================= lounge
def lounge():
    """x -5..5, y -4..4, window wall at y=4, TV at y=-3.9, mirror on the west wall"""
    part('GFloor', lambda r: [r.box((-5 + .11 + i * .22, 0, -.02), (.217, 8, .04), M['wood'], '', .002) for i in range(46)])
    part('GWalls', lambda r: (r.box((-5.1, 0, 1.6), (.2, 8.2, 3.2), woodchip, '', 0), r.box((5.1, 0, 1.6), (.2, 8.2, 3.2), M['plaster'], '', 0), r.box((0, -4.1, 1.6), (10.2, .2, 3.2), M['walnut'], '', 0), r.box((0, 0, 3.27), (10.2, 8.2, .14), M['plaster'], '', 0), *[r.box((x, 0, 3.17), (.12, 8, .10), M['walnut'], '', .004) for x in np.arange(-4.5, 5, 1.5)], *[r.box((x, -3.97, 1.6), (.02, .06, 3.2), M['black'], '', 0) for x in np.arange(-4.8, 5, .4)]))
    part('GWin', lambda r: (*[r.box((x, 4, 1.6), (.06, .14, 3.2), M['graph'], '', .005) for x in (-5, -2.5, 0, 2.5, 5)], r.box((0, 4, .04), (10, .16, .08), M['graph'], '', .005), r.box((0, 4, 3.16), (10, .16, .08), M['graph'], '', .005))); g = part('GGlass', lambda r: r.box((0, 4, 1.6), (10, .01, 3.2), M['glass'], '', 0)); g.visible_shadow = False
    part('Rug', lambda r: r.box((0, -.2, .012), (4.2, 2.9, .024), M['rug'], '', .008))
    def sofa(r):
        L = M['leather']; r.box((0, .75, .20), (2.9, .98, .20), L, '', .05); [r.box((x, .66, .385), (.92, .84, .20), L, '', .07) for x in (-.94, 0, .94)]; r.box((0, 1.20, .56), (2.9, .26, .62), L, '', .09); [r.box((x, 1.05, .68), (.90, .22, .50), L, '', .09, Matrix.Rotation(-.18, 3, 'X')) for x in (-.94, 0, .94)]; [r.box((s * 1.56, .75, .42), (.26, 1.02, .48), L, '', .09) for s in (1, -1)]; [r.cyl((s * 1.3, .75 + y, 0), (s * 1.3, .75 + y, .11), .025, M['steel'], '') for s in (1, -1) for y in (.4, -.4)]
        r.box((-1.28, .93, .66), (.42, .16, .42), M['orange'], '', .07, Matrix.Rotation(-.3, 3, 'X') @ Matrix.Rotation(.2, 3, 'Y')); r.box((1.26, .93, .66), (.42, .16, .42), M['fabric'], '', .07, Matrix.Rotation(-.3, 3, 'X') @ Matrix.Rotation(-.25, 3, 'Y'))
    part('Sofa', sofa); part('Table', lambda r: (r.loft([(.33, .62, .36, 0, -.95, 3), (.34, .64, .38, 0, -.95, 3), (.37, .64, .38, 0, -.95, 3), (.38, .62, .36, 0, -.95, 3)], M['walnut'], '', seg=48), *[r.limb((x * .42, -.95 + y * .22, .33), (x * .50, -.95 + y * .28, .024), [(0, .022), (1, .014)], M['black'], '') for x in (1, -1) for y in (1, -1)], r.box((.30, -1.0, .392), (.24, .17, .022), M['blue'], '', .003), r.box((.31, -.99, .412), (.21, .15, .018), M['paper'], '', .003), r.cyl((-.30, -.98, .38), (-.30, -.98, .43), .09, M['copper'], '')))
    part('TV', lambda r: (r.box((0, -3.88, 1.42), (2.86, .05, 1.64), M['black'], '', .008), r.box((0, -3.72, .32), (3.4, .42, .34), M['walnut'], '', .01), r.box((.9, -3.70, .53), (.30, .24, .07), M['white'], '', .012), r.box((.9, -3.575, .53), (.2, .004, .006), M['teal'], '', 0))); q = screen_quad(2.80, 1.575, bpy.data.images['win'], 2.4, 'TVS'); q.location = (0, -3.852, 1.42); q.rotation_euler.z = math.radians(180); q.name = 'TVScreen'
    # kitchen island right
    part('Kitch', lambda r: (r.box((3.7, -.6, .46), (.95, 2.5, .88), M['walnut'], '', .01), r.box((3.7, -.6, .925), (1.08, 2.65, .05), noise_mat('Marble', (.62, .60, .57), (.80, .79, .77), 1.4, (.12, .2), 0, None, 8), '', .008), r.box((4.75, -.6, .46), (.55, 3.8, .88), M['white'], '', .01), r.box((4.75, -.6, .92), (.6, 3.85, .04), M['black'], '', .005), r.box((4.85, -.6, 2.1), (.35, 3.8, .04), M['walnut'], '', .005), r.box((4.70, .55, 1.15), (.34, .30, .40), M['steel'], '', .02), r.box((4.52, .55, 1.27), (.03, .2, .10), M['black'], '', .004), r.box((4.505, .55, 1.27), (.004, .06, .02), M['amber'], '', 0), *[r.cyl((3.7, y, 2.45), (3.7, y, 2.62), .10, M['black'], '') for y in (-1.3, -.6, .1)], *[r.cyl((3.7, y, 2.62), (3.7, y, 3.2), .004, M['black'], '', 6) for y in (-1.3, -.6, .1)], *[r.ball((3.7, y, 2.44), .055, M['warm'], '') for y in (-1.3, -.6, .1)])); books((4.85, -1.6, 2.12), 1.2, .26, .2, math.radians(90), 2)
    for k in range(4): m = mug(M[['white', 'orange', 'blue', 'graph'][k]], f'MugS{k}'); m.location = (4.82, -.6 + k * .17, 2.12)
    # west wall: mirror + shelf (deliberately echoes 2026)
    mm = bpy.data.materials['Mirror']; part('GMirror', lambda r: r.box((-4.992, -1.34, 1.45), (.004, 1.70, 1.50), mm, '', 0)); part('GMirrorF', lambda r: (r.box((-4.99, -1.34 - .865, 1.45), (.03, .03, 1.56), M['black'], '', .003), r.box((-4.99, -1.34 + .865, 1.45), (.03, .03, 1.56), M['black'], '', .003), r.box((-4.99, -1.34, 2.215), (.03, 1.76, .03), M['black'], '', .003), r.box((-4.99, -1.34, .685), (.03, 1.76, .03), M['black'], '', .003)))
    part('GShelf', lambda r: (*[r.box((-4.85, 1.7, z), (.30, 2.4, .04), M['walnut'], '', .005) for z in (.6, 1.1, 1.6, 2.1)], *[r.box((-4.85, 1.7 + y, 1.3), (.30, .04, 1.65), M['walnut'], '', .005) for y in (-1.2, 1.2)]))
    for i, z in enumerate((.62, 1.12, 1.62)): books((-4.85, 1.35 + .3 * i, z), 1.2 - .2 * i, .28, .2, math.radians(90), 10 + i)
    f, _, _ = firefly('FF_shelf'); f.location = (-4.80, 2.45, 1.66); part('Trophy', lambda r: r.loft([(0, .05, .05), (.02, .05, .05), (.05, .015, .015), (.10, .02, .02), (.16, .055, .055), (.20, .06, .06)], M['copper'], ''), None, (-4.82, 2.3, 1.12))
    plant((-4.2, 3.3, 0), 1.9, 30, 7); plant((4.3, 3.2, 0), 1.6, 26, 8); part('FLamp', lambda r: (r.cyl((-2.3, 1.7, 0), (-2.3, 1.7, .03), .15, M['black'], ''), r.cyl((-2.3, 1.7, .03), (-2.3, 1.7, 1.55), .011, M['steel'], '', 12), r.loft([(1.50, .20, .20), (1.52, .21, .21), (1.80, .15, .15)], simple('Shade', color=(.8, .70, .55), rough=.9), '', Matrix.Translation((-2.3, 1.7, 0)), caps=False), r.ball((-2.3, 1.7, 1.62), .045, M['warm'], '')))
# ================================================================= exterior
def ext():
    """house on a cliff. sea level z=-42, terrace deck y 4..11 at z=0, open sea toward +y"""
    rock = noise_mat('Rock', (.085, .072, .062), (.24, .205, .175), .09, (.75, .95), 1.0, 1.1, 8, bdist=.5, spec=.3)
    gm, nt, b = nodes('GroundMix'); N = nt.nodes.new; L = nt.links.new; ge = N('ShaderNodeNewGeometry'); sx = N('ShaderNodeSeparateXYZ'); L(ge.outputs['Normal'], sx.inputs[0]); tc = N('ShaderNodeTexCoord'); n1 = N('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = .12; n1.inputs['Detail'].default_value = 7; L(tc.outputs['Object'], n1.inputs[0]); n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = .9; n2.inputs['Detail'].default_value = 7; L(tc.outputs['Object'], n2.inputs[0])
    rk = N('ShaderNodeValToRGB'); rk.color_ramp.elements[0].position = .3; rk.color_ramp.elements[1].position = .72; rk.color_ramp.elements[0].color = (.055, .046, .040, 1); rk.color_ramp.elements[1].color = (.25, .21, .175, 1); L(n2.outputs[0], rk.inputs[0]); gr = N('ShaderNodeValToRGB'); gr.color_ramp.elements[0].position = .35; gr.color_ramp.elements[1].position = .7; gr.color_ramp.elements[0].color = (.028, .045, .014, 1); gr.color_ramp.elements[1].color = (.12, .115, .045, 1); L(n1.outputs[0], gr.inputs[0])
    ad = N('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = .35; L(n2.outputs[0], ad.inputs[0]); L(sx.outputs[2], ad.inputs[2]); mr = N('ShaderNodeMapRange'); mr.inputs[1].default_value = .92; mr.inputs[2].default_value = 1.05; L(ad.outputs[0], mr.inputs[0]); mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(mr.outputs[0], mx.inputs[0]); L(rk.outputs[0], mx.inputs[6]); L(gr.outputs[0], mx.inputs[7]); L(mx.outputs[2], b.inputs['Base Color']); setp(b, rough=.9, spec=.25); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; bp.inputs['Distance'].default_value = .6; L(n2.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    nx, ny = 300, 260; X = np.linspace(-1, 1, nx); X = np.sign(X) * (np.abs(X) ** 1.9) * 520; Yv = np.linspace(0, 1, ny); Yv = 34 - 620 * (Yv ** 1.9); Vv = []
    fb = lambda x, y, s, o=6, sd=0: noise.fractal(V((x * s + sd, y * s, sd)), 1.0, 2.0, o)
    def coast(x): return 13.5 + 9 * fb(x, 0, .012, 4, 3) - (abs(x) / 60) ** 1.7 * 11 + (4 * fb(x, 0, .06, 4, 9)) * min(1, abs(x) / 16)
    def hgt(x, y):
        c = coast(x) + 1.6 * fb(x, y, .10, 5, 5) * min(1, max(0, (abs(x) - 9) / 8)); d = c - y; hill = max(0, -y - 14) ; top = -1.0 + min(1, max(0, (hill) / 90)) * (26 + 34 * (fb(x, y, .006, 5, 1) + .4)) + 1.6 * fb(x, y, .035, 5, 2) * min(1, max(0, (max(abs(x) - 11, -y - 16)) / 14)); 
        if d >= 0: return top
        k = -d; return max(-55, top - 3 - k * 60)
    for y in Yv:
        for x in X: Vv.append((x, y, hgt(x, y)))
    f = [[j*nx+i, (j+1)*nx+i, (j+1)*nx+i+1, j*nx+i+1] for j in range(ny - 1) for i in range(nx - 1)]; new_mesh('Terrain', Vv, f, gm)
    cm, cnt, cb = nodes('CliffRock'); N = cnt.nodes.new; L = cnt.links.new; tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.35, .35, 1.6); mp.inputs['Rotation'].default_value = (.10, .06, 0); L(tc.outputs['Object'], mp.inputs[0]); st_ = N('ShaderNodeTexNoise'); st_.inputs['Scale'].default_value = .32; st_.inputs['Detail'].default_value = 8; st_.inputs['Distortion'].default_value = .6; L(mp.outputs[0], st_.inputs[0]); fn = N('ShaderNodeTexNoise'); fn.inputs['Scale'].default_value = 1.6; fn.inputs['Detail'].default_value = 8; L(tc.outputs['Object'], fn.inputs[0])
    cr = N('ShaderNodeValToRGB'); e = cr.color_ramp; e.elements[0].position = .30; e.elements[0].color = (.045, .038, .034, 1); e.elements[1].position = .74; e.elements[1].color = (.30, .245, .20, 1); q = e.elements.new(.5); q.color = (.15, .118, .095, 1); q = e.elements.new(.56); q.color = (.085, .068, .058, 1); L(st_.outputs[0], cr.inputs[0]); mu = N('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = .75; L(cr.outputs[0], mu.inputs[6]); f2 = N('ShaderNodeValToRGB'); f2.color_ramp.elements[0].position = .35; f2.color_ramp.elements[0].color = (.35, .35, .36, 1); f2.color_ramp.elements[1].position = .62; L(fn.outputs[0], f2.inputs[0]); L(f2.outputs[0], mu.inputs[7]); L(mu.outputs[2], cb.inputs['Base Color']); setp(cb, rough=.9, spec=.25)
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1; bp.inputs['Distance'].default_value = .8; ad2 = N('ShaderNodeMath'); L(st_.outputs[0], ad2.inputs[0]); L(fn.outputs[0], ad2.inputs[1]); L(ad2.outputs[0], bp.inputs['Height']); L(bp.outputs[0], cb.inputs['Normal'])
    na, nz = 620, 110; Xs = np.linspace(-1, 1, na); Xs = np.sign(Xs) * np.abs(Xs) ** 1.5 * 330; CV = []
    def ridge(x, z):
        v, amp, fr = 0, 1.0, 1.0
        for o in range(6): v += amp * (1 - abs(noise.noise(V((x * .045 * fr + 7 * o, z * .014 * fr, o * 3.1)))) * 2.1); amp *= .55; fr *= 2.05
        return v
    for j in range(nz + 1):
        t = j / nz
        for x in Xs:
            c0 = coast(x) + 1.6 * fb(x, coast(x), .10, 5, 5) * min(1, max(0, (abs(x) - 9) / 8)); zt = hgt(x, c0 - .8) + .05; z = zt + (-46 - zt) * t; ledge = .9 * math.sin(z * .9 + 2.2 * noise.noise(V((x * .05, z * .1, 4)))) + 1.3 * noise.noise(V((x * .02, z * .42, 8)))
            k = min(1, t * 7); CV.append((x + 1.2 * noise.noise(V((x * .2, z * .2, 1))) * k, c0 - 1.6 + k * 1.9 + t * 11 + (ridge(x, z) * 3.1 - 4.2 + ledge * .8) * k * (.5 + .7 * t), z))
    new_mesh('CliffFace', CV, [[j*na+i, (j+1)*na+i, (j+1)*na+i+1, j*na+i+1] for j in range(nz) for i in range(na - 1)], cm)
    # sea
    sm, nt, b = nodes('Sea'); N = nt.nodes.new; L = nt.links.new; setp(b, color=(.004, .022, .034), rough=.12, spec=.5); b.inputs['IOR'].default_value = 1.333; tc = N('ShaderNodeTexCoord'); prev = None
    for sc_, st_, di, ax in ((.022, .9, 9.0, (1, 1.8, 1)), (.10, .8, 2.2, (1, 1.7, 1)), (.55, .5, .42, (1, 1.4, 1))):
        mp = N('ShaderNodeMapping'); mp.name = f'SeaMap{sc_}'; mp.inputs['Scale'].default_value = ax; L(tc.outputs['Object'], mp.inputs[0]); n = N('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.name = f'SeaN{sc_}'; n.inputs['Scale'].default_value = sc_; n.inputs['Detail'].default_value = 3; L(mp.outputs[0], n.inputs[0]); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = st_; bp.inputs['Distance'].default_value = di; L(n.outputs[0], bp.inputs['Height'])
        cd = N('ShaderNodeCameraData'); mu = N('ShaderNodeMapRange'); mu.interpolation_type = 'SMOOTHSTEP'; mu.inputs[1].default_value = {.022: 500, .10: 160, .55: 40}[sc_]; mu.inputs[2].default_value = {.022: 3800, .10: 1300, .55: 330}[sc_]; mu.inputs[3].default_value = st_; mu.inputs[4].default_value = st_ * .06; L(cd.outputs['View Distance'], mu.inputs[0]); L(mu.outputs[0], bp.inputs['Strength'])
        if prev: L(prev.outputs[0], bp.inputs['Normal'])
        prev = bp
    L(prev.outputs[0], b.inputs['Normal']); new_mesh('SeaPlane', [(-6000, -900, -42), (6000, -900, -42), (6000, 9000, -42), (-6000, 9000, -42)], [[0, 1, 2, 3]], sm)
    # house: stacked concrete/glass volumes behind the deck
    def house(r):
        C_, GL_, WD = M['conc'], M['black'], M['walnut']
        r.box((0, -4, -1.2), (23, 17, 2.1), C_, '', .05); r.box((0, 7.5, -.42), (17, 7.6, .55), C_, '', .04); r.box((0, 11.05, -1.6), (16.6, .3, 2.6), C_, '', .03)
        r.box((0, -4, 3.85), (22.5, 17.2, .45), C_, '', .05); r.box((-10.9, -4, 1.8), (.45, 16, 3.7), C_, '', .03); r.box((10.9, -4, 1.8), (.45, 16, 3.7), C_, '', .03); r.box((0, -11.9, 1.8), (22, .4, 3.7), C_, '', .03); r.box((-4.2, -6, 5.75), (11.5, 11, 3.3), C_, '', .05); r.box((-4.2, -6, 7.55), (12.6, 12.3, .38), C_, '', .05); r.box((6.5, -8, 4.9), (6.5, 7, 1.7), WD, '', .04)
        for x in np.linspace(-10.6, 10.6, 11): r.box((x, 3.9, 1.85), (.09, .16, 3.6), M['graph'], '', .01)
        for x in np.linspace(-9.6, 1.2, 7): r.box((x, -.42, 5.75), (.08, .14, 2.7), M['graph'], '', .01)
        r.box((0, 4.05, .06), (21.4, .16, .12), M['graph'], '', .01); r.box((5, -7, 6.4), (3, 4, 1.4), M['graph'], '', .05); [r.box((7 + k * 1.05, -7, 6.02 - 0), (.95, 5, .05), M['black'], '', .01, Matrix.Rotation(.0, 3, 'X')) for k in range(3)]
        r.cyl((9.4, -10.5, 5.7), (9.4, -10.5, 10.5), .06, M['steel'], ''); r.ball((9.4, -10.5, 10.6), .11, M['red'], '')
        for z in np.arange(0, 1): pass
    part('House', house); part('HouseIn', lambda r: (r.box((0, -6, .02), (21, 15, .04), M['floor'], '', 0), r.box((0, -11.6, 1.8), (21, .1, 3.5), M['plaster'], '', 0), *[r.box((x, -4, 3.55), (.12, 11, .06), M['led'], '', 0) for x in (-7, -2.4, 2.4, 7)], *[r.box((x, -8, .9), (1.6, 1, 1.8), rr, '', .03) for x, rr in ((-8, M['orange']), (-4.5, M['white']), (4, M['blue']), (8, M['graph']))], r.box((-4.2, -11.0, 5.7), (10, .1, 2.6), M['plaster'], '', 0), r.box((-4.2, -4, 7.25), (9, .12, .05), M['warm'], '', 0), r.box((0, 1.5, .5), (3.2, 1.2, .9), M['walnut'], '', .03)))
    g = part('HouseGl', lambda r: (r.box((0, 3.9, 1.85), (21.4, .02, 3.6), M['glass'], '', 0), r.box((-4.2, -.42, 5.75), (11, .02, 2.8), M['glass'], '', 0))); g.visible_shadow = False
    # terrace
    part('Deck', lambda r: [r.box((-8.4 + .105 + i * .21, 7.5, -.115), (.203, 7.4, .045), M['wood'], '', .004) for i in range(80)])
    part('Rail', lambda r: (*[r.box((x, 11.15, .42), (.05, .05, 1.05), M['graph'], '', .004) for x in np.linspace(-8.3, 8.3, 8)], r.box((0, 11.15, .96), (16.7, .07, .045), M['walnut'], '', .008), *[r.box((s * 8.3, 7.6, .96), (.07, 7.1, .045), M['walnut'], '', .008) for s in (1, -1)], *[r.box((s * 8.3, y, .42), (.05, .05, 1.05), M['graph'], '', .004) for s in (1, -1) for y in (4.4, 6.6, 8.9)])); g = part('RailG', lambda r: (r.box((0, 11.15, .42), (16.4, .012, .92), M['glass'], '', 0), *[r.box((s * 8.3, 7.6, .42), (.012, 7, .92), M['glass'], '', 0) for s in (1, -1)])); g.visible_shadow = False
    part('DeckF', lambda r: (r.box((-3.4, 9.6, .22), (1.9, .55, .10), M['walnut'], '', .02), *[r.box((-3.4 + s * .75, 9.6, .04), (.08, .45, .30), M['graph'], '', .01) for s in (1, -1)], r.cyl((4.6, 7.6, -.09), (4.6, 7.6, .32), .62, M['conc'], '', 40), r.cyl((4.6, 7.6, .30), (4.6, 7.6, .33), .52, M['soil'], '', 40), *[r.box((x, 4.5, -.06), (.5, .04, .012), M['warm'], '', 0) for x in np.linspace(-7, 7, 8)], *[r.box((x, 11.0, -.085), (.7, .03, .012), M['warm'], '', 0) for x in np.linspace(-7, 7, 9)]))
    plant((-7.6, 5.0, -.09), 1.8, 26, 11); plant((7.6, 5.0, -.09), 1.6, 26, 12)
    # vegetation: pines + scrub, instanced meshes
    rnd = random.Random(5)
    def pine(r):
        r.limb((0, 0, 0), (.15, 0, 5.2), [(0, .16), (.6, .10), (1, .03)], simple('Bark', color=(.05, .032, .022), rough=.95), '', 8)
    tm = part('Pine0', pine); vs, fs = [list(v.co) for v in tm.data.vertices], [list(p.vertices) for p in tm.data.polygons]; mi = [0] * len(fs)
    for k in range(1500):
        c = V((.12, 0, 0)); t = rnd.random(); lay = rnd.randint(0, 6); z = 2.4 + lay * .52; R = 1.9 - lay * .24; a = rnd.random() * 6.283; rr = R * math.sqrt(rnd.random()); p = V((rr * math.cos(a) + .1, rr * math.sin(a), z + .30 * (1 - rr / R) + rnd.uniform(-.1, .12))); d = V((math.cos(a) + rnd.uniform(-.5, .5), math.sin(a) + rnd.uniform(-.5, .5), rnd.uniform(.0, .9))).normalized() * (.22 + rnd.random() * .2); s = d.orthogonal().normalized() * .055; b0 = len(vs); vs += [list(p - s), list(p + s), list(p + d)]; fs.append([b0, b0 + 1, b0 + 2]); mi.append(1)
    bpy.data.objects.remove(tm); pm = new_mesh('PineM', vs, fs, simple('Bark', color=(.05, .032, .022), rough=.95), False); pm.data.materials.append(noise_mat('Needles', (.012, .032, .012), (.035, .065, .022), 2, (.6, .8))); pm.data.polygons.foreach_set('material_index', mi); pm.hide_render = True; pm.location = (0, 0, -500); c = 0
    while c < 260:
        x = rnd.gauss(0, 90); y = -rnd.random() ** 1.4 * 260 + 6
        if abs(x) < 17 and y > -18 or y > coast(x) - 3: continue
        o = link(bpy.data.objects.new('Pine', pm.data)); s = .8 + rnd.random() * .9; o.scale = (s, s, s * rnd.uniform(.9, 1.3)); o.rotation_euler = (rnd.uniform(-.06, .06), rnd.uniform(-.06, .06), rnd.random() * 6.28); o.location = (x, y, hgt(x, y) - .2); c += 1
    # sea stacks
    for x, y, s, sd in ((-46, 62, 1.0, 1), (-60, 84, .62, 2), (58, 74, .8, 3), (120, 150, 1.5, 4), (-150, 190, 1.6, 5)):
        vv, ff = [], []; n1_, n2_ = 60, 40
        for j in range(n2_ + 1):
            t = j / n2_; R = s * 13 * (1.25 - .75 * t ** 1.3) * (1 if j < n2_ else .0)
            for i in range(n1_): a = 2 * math.pi * i / n1_; q = 1 + .55 * noise.fractal(V((math.cos(a) * 1.2 + sd * 9, math.sin(a) * 1.2, t * 2.2)), 1, 2, 6); vv.append((R * q * math.cos(a), R * q * .8 * math.sin(a), s * 30 * (t if j < n2_ else 1.0) + (.9 * noise.fractal(V((math.cos(a), math.sin(a), sd)), 1, 2, 4) if j > n2_ - 3 else 0)))
        for j in range(n2_):
            for i in range(n1_): ff.append([j*n1_+i, j*n1_+(i+1) % n1_, (j+1)*n1_+(i+1) % n1_, (j+1)*n1_+i])
        o = new_mesh('Stack', vv, ff, cm); o.location = (x, y, -44)
def seabg(): pass
coll('Room26', room26); coll('Lab', lab); coll('Lounge', lounge); coll('Ext', ext)
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/sets.blend', compress=False); print('sets ok', len(bpy.data.objects))
