"""Python Script: 1) 3D-testscene 
                  2) camera
                  3) matte grijze bol (voor diffuse lichtverdeling/schaduwrichting)
                  4) chrome bol (scherpe lichtreflecties)"""

import bpy #blender API
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HDRI_DIR = ROOT / "data" / "hdri" 
OUT_EXR = ROOT / "output" / "ground_truth" / "exr" 
OUT_PNG = ROOT / "output" / "ground_truth" / "png"
OUT_EXR.mkdir(parents=True, exist_ok=True)              #map als ze onbestaand/ parents=True (ook parent mappen), exist_ok=True (als bestaat, doe niets)
OUT_PNG.mkdir(parents=True, exist_ok=True)              #import van Path

#LEGE SCENE
bpy.ops.wm.read_factory_settings(use_empty=True) #maak een bestand aan met een lege scène.
scene = bpy.context.scene #.context zegt wat er NU actief is. geselcteerde objecten bv. 


#DE TWEE BOLLEN
def add_sphere(name, x, color, metallic, roughness):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1, location=(x, 0, 0)) #segments en ring_count bepalen hoe glad de bol is. radius=1 is standaard. location=(x,0,0) plaatst de bol op x-positie x.
    obj = bpy.context.object
    obj.name = name
    bpy.ops.object.shade_smooth()

    mat = bpy.data.materials.new(name) #.data.materials: lijst materialen in scene. .new maakt nieuw materiaal met naam name.
    mat.use_nodes = True #.use_nodes: gebruik node editor voor materiaal.
    bsdf = mat.node_tree.nodes["Principled BSDF"] #.node_tree: de node editor van het materiaal. .nodes: lijst nodes in node editor. ["Principled BSDF"]: de Principled BSDF node.
    bsdf.inputs["Base Color"].default_value = (color, color, color, 1) #(R,G,B,A) = (0,0,0,1) is zwart en ondoorzichtig. (1,1,1,1) is wit en ondoorzichtig.
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if metallic == 0:
        bsdf.inputs["Specular IOR Level"].default_value = 0 #IOR = Index of Refraction (0=geen reflectie)
    obj.data.materials.append(mat)

add_sphere("grijs", -1.2, color=0.18, metallic=0, roughness=1)
add_sphere("chrome", 1.2, color=1.0, metallic=1, roughness=0)

# CAMERA
cam_data = bpy.data.cameras.new("camera") #lens aanmaken met naam "camera"
cam_data.lens = 50 #50 mm lens
cam = bpy.data.objects.new("camera", cam_data) #het object met positie en rotatie is de camera.
cam.location = (0, -8, 0)
cam.rotation_euler = (1.5708, 0, 0)  # 90 graden: kijkt horizontaal naar de bollen
scene.collection.objects.link(cam) #camera aan scene toevoegen
scene.camera = cam

# HDRI als enige lichtbron
world = bpy.data.worlds.new("world") #world = achtergrond van de scene.
scene.world = world
world.use_nodes = True # zet het nodeschema aan
nodes = world.node_tree.nodes # alle blokjes in het schema
env = nodes.new("ShaderNodeTexEnvironment") # voeg het ontbrekende blokje
world.node_tree.links.new(env.outputs["Color"], nodes["Background"].inputs["Color"]) #verbind draadje kleur HDRI -> kleur Background

# RENDER-INSTELLINGEN
scene.render.engine = "CYCLES"
scene.cycles.samples = 64 #64 samples per pixel
scene.cycles.seed = 0 #opnieuw renderen = zelfde beeld
scene.render.resolution_x = 768
scene.render.resolution_y = 432
scene.view_settings.view_transform = "Standard" #gewone sRGB-gamma voor de PNG. De EXR blijft lineair.

# GPU gebruiken (RTX 4060 Ti via OptiX), anders rendert Cycles op de CPU
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices() #lijst met beschikbare apparaten opvullen
for device in prefs.devices:
    device.use = True
scene.cycles.device = "GPU"

# ALLE HDRI'S RENDEREN
hdris = sorted(HDRI_DIR.glob("*.exr")) #.glob() iterator die filtert op bestanden/mappen

for i, hdri in enumerate(hdris, 1): #index, HDRI en index start met 1 ipv 0
    print(f"[{i}/{len(hdris)}] {hdri.name}") #[3/10] kiara_1_dawn_2k.exr in terminal

    # HDRI wisselen
    oud = env.image #HDRI vorige loop
    env.image = bpy.data.images.load(str(hdri)) #nieuwe image toevoegen aan RAM 
    env.image.colorspace_settings.name = "Linear Rec.709" #HDR-data is lineair: geen gamma toepassen (.jpg wordt door een gamma curve gehaald (niet lineair))
    if oud is not None:
        bpy.data.images.remove(oud) #vorige HDRI uit geheugen (neemt veel plaats in)

    bpy.ops.render.render() #renderen, maar nog NIET opslaan -> resultaat zit in "Render Result"
    resultaat = bpy.data.images["Render Result"]
    settings = scene.render.image_settings

    # 1) EXR: 32-bit float, lineaire waarden (ook > 1.0), lossless compressie
    settings.file_format = "OPEN_EXR"
    settings.color_depth = "32"
    settings.color_mode = "RGB"
    settings.exr_codec = "ZIP" #ZIP = lossless compressie
    resultaat.save_render(filepath=str(OUT_EXR / f"{hdri.stem}.exr"), scene=scene) #.stem = naam zonder .exr

    # 2) PNG: 8-bit, met view transform (sRGB), afgekapt op 0..255
    settings.file_format = "PNG"
    settings.color_depth = "8"
    settings.color_mode = "RGB"
    resultaat.save_render(filepath=str(OUT_PNG / f"{hdri.stem}.png"), scene=scene)

print(f"Klaar: {len(hdris)} HDRI's gerenderd naar {OUT_EXR.parent}")