import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/lib')
import bpy,human,math,time
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
o=human.build('Man',morphs=human.HERO,age=.16,grey=.10)
sc=bpy.context.scene
ez=o['eyec']['l'][2]
def light(loc,tgt,e,size,col=(1,1,1)):
    d=bpy.data.lights.new('a','AREA');d.energy=e;d.size=size;d.color=col;ob=bpy.data.objects.new('a',d);sc.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
light((1.2,-1.5,ez+.7),(0,0,ez),28,.9,(1,.93,.85));light((-1.6,-.6,ez+.2),(0,0,ez),9,1.2,(.7,.85,1));light((-.6,1.4,ez+.8),(0,0,ez),30,.6)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.05,.06,.075,1)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);sc.camera=cam
r=sc.render;r.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
views={'face':((.18,-.95,ez-.0),(0,0,ez-.035),75,(700,760)),'side':((.85,-.45,ez),(0,.05,ez-.03),70,(560,620)),'mouth':((.05,-.42,human.MOUTH[0][2]+.01),(0,human.MOUTH[0][1],human.MOUTH[0][2]),85,(560,420)),'eyes':((.10,-.62,ez+.005),(0,0,ez),85,(900,420)),'body':((.7,-3.2,1.3),(0,0,.95),50,(480,860))}
sel=sys.argv[1].split(',') if len(sys.argv)>1 else views
for kv in sys.argv[2].split(',') if len(sys.argv)>2 else []:
    k,x=kv.split('=')
    for ob in bpy.data.objects:
        if ob.type=='MESH' and ob.data.shape_keys and k in ob.data.shape_keys.key_blocks: ob.data.shape_keys.key_blocks[k].value=float(x)
for n in sel:
    a,t,f,res=views[n];cam.location=a;cam.rotation_euler=(Vector(t)-Vector(a)).to_track_quat('-Z','Y').to_euler();cam.data.lens=f;r.resolution_x,r.resolution_y=res
    r.filepath='/tmp/claude-0/s/888709046656/scratchpad/t/m_%s.png'%n;t0=time.time();bpy.ops.render.render(write_still=True);print(n,time.time()-t0)
