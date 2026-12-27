"""run after make_sky.py: night sky without point stars. Through a window, a defocused star at a handful of samples is only a clump of dots."""
import os, shutil, numpy as np, cv2, OpenEXR
A = os.environ.get('FILM_ASSETS', '/tmp/claude-0/s/888709046656/scratchpad/assets')
im = OpenEXR.File(A + '/sky_night.exr').channels()['RGB'].pixels.astype(np.float32); m0 = im.max()
im = cv2.GaussianBlur(cv2.morphologyEx(im, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))), (0, 0), 3)
OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': np.ascontiguousarray(im.astype(np.float16))}).write(A + '/sky_nightin.exr')
shutil.copy(A + '/sun_night.npy', A + '/sun_nightin.npy'); print(im.shape, m0, im.max())
