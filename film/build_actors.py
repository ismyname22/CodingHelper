"""builds the cast once and stores it as assets/cast.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/lib')
import bpy, human, robot, toon
if os.environ.get('PIX'): import pixar, snow
make = (lambda n, **k: pixar.build(n, **k)) if os.environ.get('PIX') else (lambda n, child=False, **k: toon.build(n, child=child, **(dict(k, beard_on=False) if child else k)))
OUT = os.environ.get('FILM_ASSETS', '/tmp/claude-0/s/888709046656/scratchpad/assets')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def into(name, fn):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[name]; return fn()
which = sys.argv[1:] or ['Man', 'Young', 'HAMUDI', 'Unit', 'Proto', 'Kid']
if 'Man' in which: into('Man', lambda: snow.build('Man') if os.environ.get('PIX') else make('Man'))
if 'Young' in which: into('Young', lambda: snow.build('Young', shirt=(3.4, .42, .30), pants=(.75, .80, .95)) if os.environ.get('PIX') else make('Young', shirt=(.30, .060, .045), pants=(.10, .11, .13)))
if 'Kid' in which: into('Kid', lambda: (snow.girl if os.environ.get('PIX') else lambda n, **k: make(n, child=True, **k))('Kid', shirt=(.80, .78, .74), pants=(.17, .29, .48), hair_=(.045, .021, .012)))
if 'HAMUDI' in which: into('HAMUDI', lambda: robot.build_robot('HAMUDI'))
if 'Unit' in which: into('Unit', lambda: robot.build_robot('Unit', accent=(.05, .28, .55), shell=(.50, .53, .56), eye=(1.0, .72, .35), hero=False, eye_s=3))
if 'Proto' in which: into('Proto', robot.build_proto)
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/cast.blend', compress=False)
