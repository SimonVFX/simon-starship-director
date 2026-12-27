# Simon · Starship Director
"""Starship Director. Self-contained Blender 4.5 product cinematography.
Launch only in a fresh background process, never inside an existing scene.
"""
import argparse
import json
import math
from math import pi, sin, cos
from pathlib import Path
import struct
import sys
import time

import bpy
from mathutils import Vector, Quaternion


def parse():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True, help='New directory. Must not exist yet.')
    p.add_argument('--model', type=Path, help='Optional trusted static self-contained GLB')
    p.add_argument('--mode', choices=['project', 'stills', 'movie'], default='stills')
    p.add_argument('--move', choices=['reveal', 'arc', 'push'], default='reveal')
    p.add_argument('--light', choices=['dusk', 'silver', 'amber'], default='dusk')
    p.add_argument('--fps', type=int, choices=(24,25,30,50,60), default=60)
    p.add_argument('--seconds', type=int, choices=range(1,11), default=3)
    p.add_argument('--width', type=int, choices=(480,640,960,1280,1920), default=640)
    p.add_argument('--samples', type=int, choices=range(1,257), default=6, metavar='1..256')
    p.add_argument('--vertical', action='store_true')
    p.add_argument('--distance', type=float, default=1., help='0.65 to 2.5. Larger means wider framing.')
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not .65 <= a.distance <= 2.5:
        p.error('Distance multiplier must be between 0.65 and 2.5')
    a.out = a.out.expanduser().resolve()
    if a.out.exists():
        p.error('Choose a NEW directory. Existing output is never reused.')
    if a.model:
        a.model = a.model.expanduser().resolve(strict=True)
        check_glb(a.model)
    return a


def check_glb(path):
    # Restrict the automatic path to small, self-contained mesh assets.
    if path.suffix.lower() != '.glb' or path.stat().st_size > 150*1024*1024:
        raise ValueError('Use a self-contained static GLB under 150 MiB.')
    with path.open('rb') as f:
        magic, v, size, n, kind = struct.unpack('<4sIII4s', f.read(20))
        if (magic, v, size, kind) != (b'glTF', 2, path.stat().st_size, b'JSON') or n>16*1024*1024:
            raise ValueError('Expected a GLB v2 with an embedded JSON chunk.')
        d = json.loads(f.read(n))
    if d.get('animations') or d.get('skins') or not d.get('meshes'):
        raise ValueError('Export a static mesh only. This preset will not replace an animation.')
    if any('uri' in x for k in ('buffers','images') for x in d.get(k, [])):
        raise ValueError('GLB references a URI. Pack all data before rendering.')


def metal(name, color, rough, strength=.78, grain=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    ns, links = m.node_tree.nodes, m.node_tree.links
    bs = ns.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*color,1)
    bs.inputs['Metallic'].default_value = strength
    bs.inputs['Roughness'].default_value = rough
    if grain:
        tex = ns.new('ShaderNodeTexCoord')
        mapping = ns.new('ShaderNodeVectorMath')
        mapping.operation = 'MULTIPLY'
        mapping.inputs[1].default_value = (1,1,grain)
        links.new(tex.outputs['Object'], mapping.inputs[0])
        noise = ns.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 34
        noise.inputs['Detail'].default_value = 2
        links.new(mapping.outputs[0],noise.inputs['Vector'])
        mr = ns.new('ShaderNodeMapRange')
        mr.inputs['To Min'].default_value = rough-.052
        mr.inputs['To Max'].default_value = rough+.054
        links.new(noise.outputs['Fac'],mr.inputs['Value'])
        links.new(mr.outputs[0],bs.inputs['Roughness'])
        bump = ns.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .082
        bump.inputs['Distance'].default_value = .0014
        links.new(noise.outputs['Fac'],bump.inputs['Height'])
        links.new(bump.outputs[0],bs.inputs['Normal'])
    return m


def lathe(name, points, mat, steps=192, loc=(0,0,0)):
    # Closed profile, given as radius and Z, starting on the outside and going upward.
    verts, faces = [], []
    for r,z in points:
        verts.extend((r*cos(2*pi*j/steps),r*sin(2*pi*j/steps),z) for j in range(steps))
    for i in range(len(points)):
        base, nxt = i*steps, ((i+1)%len(points))*steps
        for j in range(steps):
            k = (j+1)%steps
            faces.append((base+j, base+k, nxt+k, nxt+j))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    mesh.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth = steps>12
    return ob


def band(label, z, r, width, mat, depth=.044, edge=.005):
    b = min(edge, width*.23, depth*.26)
    h = width/2
    pts = [(r,z-h+b), (r,z+h-b), (r-b*.3,z+h-b*.3), (r-b,z+h),
           (r-depth+b,z+h),(r-depth,z+h-b),(r-depth,z-h+b),(r-depth+b,z-h),
           (r-b,z-h),(r-b*.3,z-h+b*.3)]
    return lathe(label,pts,mat)


def plumbing(material):
    cu = bpy.data.curves.new('Return lines','CURVE')
    cu.dimensions='3D'
    cu.resolution_u=12
    cu.bevel_depth=.022
    cu.bevel_resolution=4
    cu.use_fill_caps=True
    for i in range(12):
        a = i*pi/6
        s = cu.splines.new('BEZIER')
        pts=[(.385,1.42),(.453,1.465),(.461,1.55),(.48,1.725),(.49,1.85),(.477,1.91),(.399,1.953)]
        s.bezier_points.add(len(pts)-1)
        for pt,(r,z) in zip(s.bezier_points,pts):
            ang=a+(z-1.42)*.36
            pt.co=(r*cos(ang),r*sin(ang),z)
            pt.handle_left_type=pt.handle_right_type='AUTO'
    ob=bpy.data.objects.new('Return lines',cu)
    bpy.context.collection.objects.link(ob)
    cu.materials.append(material)


def build_nozzle():
    # Original visual prop, deliberately not dimensioned as flight hardware.
    body = metal('Satin titanium',(.32,.366,.406),.28,.87,6)
    rim = metal('Cut edges',(.66,.74,.78),.225,.91,3)
    bore = metal('Heat tint',(.117,.084,.075),.39,.64,8)
    seal = metal('Dark oxide',(.043,.054,.065),.38,.66)
    bronze = metal('Copper alloy',(.54,.206,.073),.268,.85,3)
    shell=[(1.0-.67*(1-(1-i/54)**1.49),1.43*i/54) for i in range(55)]
    inside=[(r-.034,z) for r,z in reversed(shell)]
    lathe('Bell | turned profile',shell+inside,body)
    lathe('Bell | liner',[(r-.031,z+.001) for r,z in shell]+[(r-.041,z) for r,z in reversed(shell)],bore)
    band('Rolled lip',.014,1.019,.066,rim,.071,.012)
    band('Oxide seam',.052,1.002,.018,seal)
    band('Copper lip',.088,.985,.052,bronze,.073,.008)
    band('Machined strip',.127,.944,.012,rim,.025,.002)
    for i in range(5):
        z=.158+.011*i
        r=1-.67*(1-(1-z/1.43)**1.49)
        band('Fine groove',z,r+.003,.004,seal,.012,.001)
    for z in (.45,.76,1.125):
        r=1-.67*(1-(1-z/1.43)**1.49)
        band('Section seam',z,r+.012,.022,seal,.034)
        band('Section weld',z-.006,r+.014,.008,rim,.025,.002)
    band('Throat',1.62,.339,.611,seal,.074)
    for z,r,w,m in [(1.261,.39,.058,bronze),(1.305,.404,.029,rim),
                    (1.372,.424,.094,body),(1.447,.417,.039,bronze),(1.711,.393,.32,body),
                    (1.932,.44,.08,bronze),(2.001,.523,.097,rim),(2.065,.493,.04,seal),
                    (2.12,.493,.069,body),(2.172,.372,.051,rim)]:
        band('Collar',z,r,w,m,r-.285,.008)
    for j in range(12):
        band('Turned grooves',1.55+.028*j,.406,.015,bronze,.031,.004)
    for j in range(24):
        ang=2*pi*(j+.5)/24
        loc=(.459*cos(ang),.459*sin(ang),2.158)
        lathe('Fastener',[(.032,-.011),(.032,.017),(.028,.021),(.014,.021),(.014,.008),(.001,.008),(.001,-.011)],rim,6,loc)
    plumbing(rim)
    return Vector((0,0,1.04)), Vector((.43,-.87,.096))


def from_model(path):
    bpy.ops.import_scene.gltf(filepath=str(path))
    scene=bpy.context.scene
    scene.view_layers[0].update()
    meshes=[ob for ob in scene.objects if ob.type=='MESH' and not ob.hide_render and len(ob.data.vertices)]
    if not meshes:
        raise ValueError('No visible mesh geometry found.')
    for ob in scene.objects:
        if ob.type in {'LIGHT','CAMERA'}:
            ob.hide_render=True
    coords=[ob.matrix_world @ Vector(x) for ob in meshes for x in ob.bound_box]
    low,high=(Vector(f(c[i] for c in coords) for i in range(3)) for f in (min,max))
    center=(low+high)*.5
    radius=max((p-center).length for p in coords)
    if not math.isfinite(radius) or radius<1e-7:
        raise ValueError('Model dimensions are empty or invalid.')
    parent=bpy.data.objects.new('Framing | uniform scale',None)
    bpy.context.collection.objects.link(parent)
    for ob in list(scene.objects):
        if ob!=parent and ob.parent is None:
            ob.parent=parent
    parent.scale=(1.38/radius,)*3
    parent.location=-center*(1.38/radius)
    for im in bpy.data.images:
        if im.source=='FILE' and im.has_data and not im.packed_file:
            im.pack()
    return Vector((0,0,0)), Vector((0,0,0))


def lighting(sc,c,a):
    warm,cool,back = {
        'dusk': ((1,.58,.29),(.34,.62,1),(.017,.035,.073)),
        'silver': ((1,.94,.84),(.62,.79,1),(.052,.065,.084)),
        'amber': ((1,.38,.11),(.69,.69,.83),(.049,.022,.018))
    }[a.light]
    sc.world=bpy.data.worlds.new('Backdrop')
    sc.world.use_nodes=True
    nodes,links=sc.world.node_tree.nodes,sc.world.node_tree.links
    bg=nodes.get('Background')
    bg.inputs['Color'].default_value=(*back,1)
    bg.inputs['Strength'].default_value=.42
    tc=nodes.new('ShaderNodeTexCoord')
    sep=nodes.new('ShaderNodeSeparateXYZ')
    ramp=nodes.new('ShaderNodeValToRGB')
    bias=nodes.new('ShaderNodeMath')
    bias.operation='MULTIPLY_ADD'
    bias.inputs[1].default_value=-1.6
    bias.inputs[2].default_value=.18
    links.new(tc.outputs['Normal'],sep.inputs[0])
    links.new(sep.outputs['Z'],bias.inputs[0])
    links.new(bias.outputs[0],ramp.inputs[0])
    ramp.color_ramp.elements[0].color=(*(v*.14 for v in back),1)
    ramp.color_ramp.elements[1].color=(*(v*1.85 for v in back),1)
    links.new(ramp.outputs[0],bg.inputs[0])
    def panel(name,where,size,color,power):
        ld=bpy.data.lights.new(name,'AREA')
        ld.shape='RECTANGLE'
        ld.size,ld.size_y=size
        ld.energy,ld.color=power,color
        ob=bpy.data.objects.new(name,ld)
        bpy.context.collection.objects.link(ob)
        ob.location=c+Vector(where)
        ob.rotation_euler=(-Vector(where)).to_track_quat('-Z','Y').to_euler()
    panel('Key',(-3,-2,2.7),(2.1,4.5),(1,.94,.85),430)
    panel('Sky edge',(2.4,1.5,1.1),(1.35,4.5),cool,480)
    panel('Amber edge',(-2,1.75,.1),(.46,3.6),warm,490)
    panel('Strip',(2,-3.7,1.1),(.46,4.1),cool,145)
    panel('Bounce',(-1,-1,-3.3),(2,2),warm,106)


def track(sc,c,detail,a):
    lens=bpy.data.cameras.new('Lens')
    cam=bpy.data.objects.new('Director camera',lens)
    bpy.context.collection.objects.link(cam)
    lens.lens=52
    lens.sensor_width=36
    lens.clip_start=.015
    lens.clip_end=150
    sc.camera=cam
    cam.rotation_mode='QUATERNION'
    start=-1.20
    for frame in range(1,sc.frame_end+1):
        t=(frame-1)/(sc.frame_end-1)
        u=t*t*(3-2*t)
        if a.move=='arc':
            dist=8.85
            yaw=start-.65+1.58*u
            look=c
        else:
            q=u if a.move=='reveal' else 1-u
            # Exponential dolly, real 3D translation, fixed lens.
            near=4.18 if a.model else 1.62
            dist=near*(8.85/near)**q
            yaw=start-.135+.48*q
            look=detail.lerp(c,q)
        elev=.24 if a.model else -.405
        offset=Vector((cos(yaw)*cos(elev),sin(yaw)*cos(elev),sin(elev)))
        cam.location=look+offset*dist*a.distance
        cam.rotation_quaternion=(-offset).to_track_quat('-Z','Y') @ Quaternion((0,0,1),0 if a.model else .315)
        cam.keyframe_insert(data_path='location',frame=frame)
        cam.keyframe_insert(data_path='rotation_quaternion',frame=frame)
    sc.frame_set(1)
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type=='VIEW_3D':
                    space.camera=cam
                    space.region_3d.view_perspective='CAMERA'
                    space.overlay.show_overlays=False
                    space.shading.color_type='MATERIAL'
                elif space.type=='FILE_BROWSER' and space.params:
                    space.params.directory=b'//'+b'_'*252
                    space.params.directory=b'//'


def main():
    a=parse()
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError('Use a new background process without an input .blend file.')
    a.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    default_scene=bpy.context.scene
    sc=bpy.data.scenes.new('Director')
    bpy.context.window.scene=sc
    bpy.data.scenes.remove(default_scene)
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=a.samples
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=4
    sc.cycles.use_animated_seed=False
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.render.resolution_percentage=100
    dims=(a.width,a.width*9//16)
    sc.render.resolution_x,sc.render.resolution_y=dims[::-1] if a.vertical else dims
    sc.render.fps,sc.render.fps_base=a.fps,1
    sc.frame_start,sc.frame_end=1,a.fps*a.seconds
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.filepath='//frames/'
    center,detail=from_model(a.model) if a.model else build_nozzle()
    lighting(sc,center,a)
    track(sc,center,detail,a)
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/'shot.blend'))
    sc.render.use_persistent_data=True
    started=time.monotonic()
    if a.mode=='stills':
        for frame in [1,sc.frame_end//2,sc.frame_end]:
            sc.frame_set(frame)
            sc.render.filepath=str(a.out/('frame-%04d.png'%frame))
            bpy.ops.render.render(write_still=True)
    elif a.mode=='movie':
        if not bpy.app.build_options.codec_ffmpeg:
            raise RuntimeError('Blender build has no FFmpeg. Use stills or render a PNG sequence.')
        sc.render.image_settings.file_format='FFMPEG'
        sc.render.ffmpeg.format='MPEG4'
        sc.render.ffmpeg.codec='H264'
        sc.render.ffmpeg.constant_rate_factor='HIGH'
        sc.render.ffmpeg.audio_codec='NONE'
        sc.render.filepath=str(a.out/'shot.mp4')
        sc.render.use_file_extension=False
        bpy.ops.render.render(animation=True)
        films=list(a.out.glob('*.mp4'))
        if len(films)!=1 or films[0].stat().st_size==0:
            raise RuntimeError('Check the movie output. Blender did not write the expected MP4.')
        if films[0].name!='shot.mp4':
            films[0].rename(a.out/'shot.mp4')
    report={k:(v.name if isinstance(v,Path) else v) for k,v in vars(a).items() if k!='out'}
    report.update(blender=bpy.app.version_string,device='CPU',render_seconds=round(time.monotonic()-started,2),
                  timeline_frames=sc.frame_end,rendered_frames={"project":0,"stills":3,"movie":sc.frame_end}[a.mode],
                  source='imported GLB' if a.model else 'original fictional nozzle',
                  audio=False)
    (a.out/'settings.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Saved',a.out)


if __name__=='__main__':
    main()
