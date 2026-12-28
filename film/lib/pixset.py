"""set dressing for the feature-animation look"""
import bpy, math, numpy as np
from human import nodes, setp, new_mesh
from robot import simple
from kit import noise_mat, part
def sheet(name, fn, nu, nv, m): V_ = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]; w = nu + 1; return new_mesh(name, V_, [[j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i] for j in range(nv) for i in range(nu)], m)
def wallpaper():
    m, nt, b = nodes('Paper26'); setp(b, rough=.8); N = nt.nodes.new; L = nt.links.new; g = N('ShaderNodeNewGeometry'); s = N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], s.inputs[0]); mt = lambda op, a, v: (lambda q: (setattr(q, 'operation', op), L(a, q.inputs[0]), setattr(q.inputs[1], 'default_value', v) if not hasattr(v, 'links') else L(v, q.inputs[1]), q.outputs[0])[-1])(N('ShaderNodeMath'))
    x = mt('SINE', mt('MULTIPLY', s.outputs[0], 42.), 0.); r = N('ShaderNodeMapRange'); r.inputs[1].default_value = .55; r.inputs[2].default_value = .62; L(x, r.inputs[0]); mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (.150, .200, .150, 1); mx.inputs[7].default_value = (.215, .270, .195, 1); L(r.outputs[0], mx.inputs[0]); n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; hs = N('ShaderNodeHueSaturation'); rr = N('ShaderNodeMapRange'); rr.inputs[3].default_value = .75; rr.inputs[4].default_value = 1.2; L(n.outputs[0], rr.inputs[0]); L(rr.outputs[0], hs.inputs['Value']); L(mx.outputs[2], hs.inputs['Color']); L(hs.outputs[0], b.inputs['Base Color']); return m
def curtain(xs, y, z0, z1, side=-1, col=(.62, .33, .085)):
    """two gathered cloth panels left and right of a window; side: direction into the room"""
    m = bpy.data.materials.get('Curtain26')
    if not m:
        m = simple('Curtain26', color=col, rough=.9); nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Sheen Weight'].default_value = .4; tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value = (.95, .50, .13, 1); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .3; nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], next(q for q in nt.nodes if q.type == 'OUTPUT_MATERIAL').inputs[0])
    for n, (a, b_) in enumerate(xs): sheet(f'Cur26{n}', lambda u, v, a=a, b_=b_: (a + (b_ - a) * u * (1 - .28 * math.exp(-((v - .35) / .16) ** 2)) + .010 * math.sin(v * 5 + u * 9), y + side * (.06 + .030 * math.sin(u * 30 + .8 * math.sin(v * 3)) * (.6 + .4 * v)), z0 + (z1 - z0) * v), 120, 30, m)
def cosy26():
    """the small room of 2026 with wallpaper, panelling and curtains"""
    wp = wallpaper(); dark = noise_mat('Wain26', (.085, .034, .014), (.17, .072, .031), 2.5, (.35, .5), .2, 40, 5, stretch=(9, 9, 1), bdist=.002, coat=.15)
    nt = wp.node_tree; sp = next(n for n in nt.nodes if n.type == 'SEPXYZ'); mu = next(l.to_node for l in nt.links if l.from_node == sp); N = nt.nodes.new; ad = N('ShaderNodeMath'); ad.operation = 'ADD'; nt.links.new(sp.outputs[0], ad.inputs[0]); nt.links.new(sp.outputs[1], ad.inputs[1]); nt.links.new(ad.outputs[0], mu.inputs[0])       # stripes on all four walls
    white = simple('Ceil26', color=(.62, .54, .42), rough=.9)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.split('.')[0] == 'Walls':
            for sl in o.material_slots: sl.material = wp
    H = .80
    part('Wain26a', lambda r: (r.box((0, .004, H / 2), (3.4, .012, H), dark, '', 0), r.box((1.694, -1.4, H / 2), (.012, 2.8, H), dark, '', 0), r.box((-1.694, -1.4, H / 2), (.012, 2.8, H), dark, '', 0), r.box((0, -2.794, H / 2), (3.4, .012, H), dark, '', 0), r.box((0, -.004, H), (3.4, .03, .04), dark, '', .006), r.box((1.685, -1.4, H), (.03, 2.8, .04), dark, '', .006), r.box((-1.685, -1.4, H), (.03, 2.8, .04), dark, '', .006), r.box((0, -2.785, H), (3.4, .03, .04), dark, '', .006), *[r.box((1.684, -.2 - .3 * i, H / 2), (.02, .045, H - .04), dark, '', .004) for i in range(9)], *[r.box((-1.55 + .3 * i, -.008, H / 2), (.045, .02, H - .04), dark, '', .004) for i in range(11)], r.box((0, -1.4, 2.494), (3.4, 2.8, .01), white, '', 0)))
    curtain(((.02, .42), (1.48, 1.08)), -2.78, .55, 2.25, 1)
