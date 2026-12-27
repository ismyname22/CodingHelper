"""builds the cast once and stores it as assets/cast.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/lib')
import bpy, human, robot
OUT = os.environ.get('FILM_ASSETS', '/tmp/claude-0/s/888709046656/scratchpad/assets')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def into(name, fn):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[name]; return fn()
which = sys.argv[1:] or ['Man', 'Young', 'HAMUDI', 'Unit', 'Proto']
if 'Man' in which: into('Man', lambda: human.build('Man', morphs=human.HERO, age=.16, grey=.10))
if 'Young' in which: into('Young', lambda: human.build('Young', morphs=human.HERO, age=.0, grey=0))
if 'HAMUDI' in which: into('HAMUDI', lambda: robot.build_robot('HAMUDI'))
if 'Unit' in which: into('Unit', lambda: robot.build_robot('Unit', accent=(.05, .28, .55), shell=(.50, .53, .56), eye=(1.0, .72, .35), hero=False, eye_s=3))
if 'Proto' in which: into('Proto', robot.build_proto)
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/cast.blend', compress=False)
