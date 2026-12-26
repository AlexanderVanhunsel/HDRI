import OpenEXR

bestand = OpenEXR.File("data/hdri/autumn_park_2k.exr")
img = bestand.channels()["RGB"].pixels
print(img.shape, img.dtype, img.min(), img.max())
#(1024, 2048, 3) float32 0.0 92672.0 ipv (0 en 255)