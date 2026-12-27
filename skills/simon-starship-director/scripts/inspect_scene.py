# Simon · Starship Director
"""Read-only scene inventory. Run in Blender in background with --disable-autoexec.
Does not open files, render, identify an active GPU, or modify Blender preferences.
Prints a JSON summary without local paths, project names or object names.
"""
import json
import bpy


def summary(sc):
    r=sc.render
    fps=r.fps/r.fps_base
    count=1+(sc.frame_end-sc.frame_start)//max(sc.frame_step,1)
    w,h=[max(1,x*r.resolution_percentage//100) for x in (
        r.resolution_x,r.resolution_y)]
    obs=list(sc.objects)
    meshes={ob.data for ob in obs if ob.type=='MESH' and ob.data}
    modifiers=[m for ob in obs for m in ob.modifiers if m.show_render]
    out={
        "blender":bpy.app.version_string,"engine":r.engine,
        "size_before_border_or_composite":[w,h],"fps":round(fps,6),
        "start":sc.frame_start,"end":sc.frame_end,"step":sc.frame_step,
        "scheduled_frames":count,
        "has_active_camera":bool(sc.camera),"border_enabled":r.use_border,
        "render_format":r.image_settings.file_format,
        "motion_blur":getattr(r,"use_motion_blur",None),
        "persistent_data":getattr(r,'use_persistent_data',None),
        "scene_objects_including_hidden":len(obs),
        "unique_base_meshes":len(meshes),
        "base_faces_excluding_instances_and_modifiers":sum(len(m.polygons) for m in meshes),
        "max_render_subdivision":max([m.render_levels for m in modifiers if m.type=='SUBSURF']+[0]),
        "volume_objects":sum(o.type=='VOLUME' for o in obs),
        "fluid_modifiers":sum(m.type=='FLUID' for m in modifiers),
        "nodes_modifiers":sum(m.type=='NODES' for m in modifiers),
        "file_output_nodes_at_root":sum(n.type=='OUTPUT_FILE' for n in sc.node_tree.nodes) if sc.use_nodes and sc.node_tree else 0,
        "has_sequencer":bool(sc.sequence_editor),
        "warnings":[],
    }
    if r.engine=='CYCLES':
        c=sc.cycles
        out['cycles']={
            'requested_device_only':c.device,'max_samples':c.samples,
            'adaptive':c.use_adaptive_sampling,'threshold':c.adaptive_threshold if c.use_adaptive_sampling else None,
            'min_samples':c.adaptive_min_samples if c.use_adaptive_sampling else None,
            'max_bounces':c.max_bounces,'denoise':c.use_denoising,
            'time_limit_seconds':getattr(c,'time_limit',None)
        }
    checks=[
        (sc.frame_step>1,'Frame step skips source frames.'),
        (not sc.camera,'No scene camera. Check whether this is a sequencer project.'),
        (r.resolution_percentage!=100,'Resolution percentage changes output dimensions.'),
        (out["max_render_subdivision"]>=4,'Measure subdivision cost on a duplicate before reducing it.'),
        (out["volume_objects"] or out["fluid_modifiers"],'Include a heavy simulation frame in the timing test.'),
        (out["file_output_nodes_at_root"],'Redirect compositor output paths in the duplicate before any test render.'),
    ]
    out['warnings']=[msg for cond,msg in checks if cond]
    return out


if __name__=='__main__':
    if not bpy.app.background or not bpy.data.filepath:
        raise RuntimeError('Provide a trusted .blend file in a fresh background process.')
    print('SHOT_REPORT '+json.dumps(summary(bpy.context.scene),ensure_ascii=False,allow_nan=False))
