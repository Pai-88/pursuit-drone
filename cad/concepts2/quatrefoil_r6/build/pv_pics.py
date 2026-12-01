# Quatrefoil r6 pictures, ParaView pvbatch: tray (cropped) with carrier f, Matrix PCB (green), sockets and dampers (dark), corner blocks (orange).
from paraview.simple import *
R = '/path/to/pursuit_drone/cad/concepts2/quatrefoil_r6/'
L = [(R + 'quatrefoil_r6_tray.stl', (.72, .73, .75)), (R + 'quatrefoil_r6_block_px.stl', (.95, .55, .15)), (R + 'quatrefoil_r6_block_nx.stl', (.95, .55, .15)), (R + 'build/fc/pic_carrier.stl', (.25, .45, .75)), (R + 'build/fc/pic_matrix.stl', (.25, .6, .35)), (R + 'build/fc/pic_parts.stl', (.25, .25, .25))]
V = {'tail_iso': ((-.5, -.9, .75), (0, 0, 1), L), 'belly': ((0, 0, -1), (0, 1, 0), L), 'top': ((0, 0, 1), (0, 1, 0), L), 'bare_iso': ((-.5, -.9, .9), (0, 0, 1), L[:3])}
for vn, (d, up, ls) in V.items():
    rv = CreateView('RenderView'); rv.ViewSize = [1600, 1200]; rv.OrientationAxesVisibility = 1
    try: rv.UseColorPaletteForBackground = 0
    except Exception: pass
    rv.Background = [1, 1, 1]
    for f, c in ls:
        s = STLReader(FileNames=[f]); nm = SurfaceNormals(Input=s); nm.FeatureAngle = 30; dp = Show(nm, rv); dp.ColorArrayName = ['POINTS', '']; dp.DiffuseColor = c; dp.AmbientColor = c
    rv.CameraParallelProjection = 1; rv.CameraFocalPoint = [0, -8, 5]; rv.CameraPosition = [d[0] * 100, -8 + d[1] * 100, 5 + d[2] * 100]; rv.CameraViewUp = list(up); rv.CameraParallelScale = 34
    SaveScreenshot(R + 'pictures/quatrefoil_r6_%s.png' % vn, rv, ImageResolution=[1600, 1200]); Delete(rv)
