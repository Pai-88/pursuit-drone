# Quatrefoil r5: before and after pictures of a spoke root, ParaView pvbatch, no GUI.
# Hub 2, its tall spoke (toward the body centre): the r3 FE hot spot (sim/fe_quatrefoil/RESULTS.md, (-35.0, 35.6, 1.6)).
# Before: the r3 frame STL. After: the r5 frame STL (build/r5_meshes.py). Both cropped to r 11 about the hub 2 axis, same camera, white background.
# usage: pvbatch pv_pics.py
from paraview.simple import *
import math
ROOT = '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r5/'
SRC = {'before_r3': '/Users/paing/Documents/pursuit_drone/cad/concepts2/quatrefoil_r3/quatrefoil_r3_frame.stl', 'after_r5': ROOT + 'quatrefoil_r5_frame.stl'}
S = 114.0 / 2 / math.sqrt(2); MX, MY = -S, S
q = math.radians(135.0 + 180.0); U = (math.cos(q), math.sin(q)); VL = (-U[1], U[0])      # along the tall spoke, and to its left
RT = (MX + U[0] * 7.6, MY + U[1] * 7.6, 1.6)                                               # spoke root at the hub rim
VIEWS = {'top': dict(d=(0.0, 0.0, 1.0), up=(U[0], U[1], 0.0), scale=3.4),
         'iso': dict(d=(0.62 * VL[0] + 0.42 * U[0], 0.62 * VL[1] + 0.42 * U[1], 0.66), up=(0.0, 0.0, 1.0), scale=3.0)}
W, H = 1800, 1200
for tag, path in SRC.items():
    src = STLReader(FileNames=[path])
    clip = Clip(Input=src); clip.ClipType = 'Cylinder'; clip.ClipType.Center = [MX, MY, 0.0]; clip.ClipType.Axis = [0.0, 0.0, 1.0]; clip.ClipType.Radius = 11.0
    clip.Invert = 1
    surf = ExtractSurface(Input=clip); nrm = SurfaceNormals(Input=surf); nrm.FeatureAngle = 35.0
    for vn, v in VIEWS.items():
        rv = CreateView('RenderView'); rv.ViewSize = [W, H]; rv.OrientationAxesVisibility = 0
        try: rv.UseColorPaletteForBackground = 0
        except Exception: pass
        rv.Background = [1.0, 1.0, 1.0]
        dp = Show(nrm, rv); dp.ColorArrayName = ['POINTS', '']; dp.DiffuseColor = [0.70, 0.71, 0.73]; dp.AmbientColor = [0.70, 0.71, 0.73]; dp.Specular = 0.15
        rv.CameraParallelProjection = 1
        n = math.sqrt(sum(c * c for c in v['d'])); d = [c / n for c in v['d']]
        rv.CameraFocalPoint = list(RT); rv.CameraPosition = [RT[i] + 80.0 * d[i] for i in range(3)]; rv.CameraViewUp = list(v['up'])
        rv.CameraParallelScale = v['scale']
        t = Text(Text='Quatrefoil %s, hub 2 tall spoke root, %s view' % ('r3 (before)' if tag.startswith('before') else 'r5 (after)', vn))
        td = Show(t, rv); td.Color = [0.1, 0.1, 0.1]; td.FontSize = 14; td.WindowLocation = 'Lower Left Corner'
        SaveScreenshot(ROOT + 'pictures/quatrefoil_r5_spoke_root_%s_%s.png' % (vn, tag), rv, ImageResolution=[W, H], TransparentBackground=0)
        Delete(t); Delete(rv); del rv
    print('PICS', tag, 'done')
