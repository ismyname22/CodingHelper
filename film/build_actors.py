"""builds the cast once and stores it as assets/cast.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/lib')
import bpy, human, robot, toon
if os.environ.get('PIX'): import pixar
make = (lambda n, **k: pixar.build(n, **k)) if os.environ.get('PIX') else (lambda n, child=False, **k: toon.build(n, child=child, **(dict(k, beard_on=False) if child else k)))
OUT = os.environ.get('FILM_ASSETS', '/tmp/claude-0/s/888709046656/scratchpad/assets')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def into(name, fn):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[name]; return fn()
which = sys.argv[1:] or ['Man', 'Young', 'HAMUDI', 'Unit', 'Proto', 'Kid']
if 'Man' in which: into('Man', lambda: make('Man'))
if 'Young' in which: into('Young', lambda: make('Young', shirt=(.30, .060, .045), pants=(.10, .11, .13)))
if 'Kid' in which: into('Kid', lambda: make('Kid', shirt=(.80, .78, .74), pants=(.17, .29, .48), hair_=(.016, .010, .009), child=True))
if 'HAMUDI' in which: into('HAMUDI', lambda: robot.build_robot('HAMUDI'))
if 'Unit' in which: into('Unit', lambda: robot.build_robot('Unit', accent=(.05, .28, .55), shell=(.50, .53, .56), eye=(1.0, .72, .35), hero=False, eye_s=3))
if 'Proto' in which: into('Proto', robot.build_proto)
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/cast.blend', compress=False)
