"""Matrix 1S 4IN1 outline and hole pattern from BetaFPV's front_view photo. mm, Matrix frame: x right, y toward the arrow.
Scale: hole circle radius = 25.5/sqrt(2) (25.5 mm pattern, spec). Reading error about +/-0.3 mm (est)."""
import sys, json, numpy as np, cv2
a = cv2.imread(sys.argv[1] + 'Matrix_1S_4IN1_FC_front_view.jpg', 0); bw = ((a < 235) * 255).astype('uint8')
cs, h = cv2.findContours(bw, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
i = max(range(len(cs)), key=lambda k: cv2.contourArea(cs[k]))
hol = [c for k, c in enumerate(cs) if h[0][k][3] == i and 4000 < cv2.contourArea(c) < 20000]
m = np.array([c.reshape(-1, 2).mean(0) for c in hol]); C = m.mean(0); R = np.hypot(*(m - C).T); s = R.mean() / (25.5 / 2 ** .5)
print('holes', np.round((m - C) / s * [1, -1], 2).tolist(), 'px/mm %.2f' % s, 'hole dia', [round(2 * (cv2.contourArea(c) / np.pi) ** .5 / s, 2) for c in hol])
P = (cs[i].reshape(-1, 2) - C) / s * [1, -1]; P = P[::6]
print('reach %.2f' % np.hypot(*P.T).max(), 'arm half width at r 10: %.2f' % np.abs(P[(np.abs(P[:, 1]) > 9) & (np.abs(P[:, 1]) < 11)][:, 0]).min())
json.dump(dict(outline=np.round(P, 3).tolist(), holes=np.round((m - C) / s * [1, -1], 3).tolist()), open('studies/rev_f/matrix_outline.json', 'w'))
def px(x, y): return tuple(np.round((np.array([x, y]) - C) / s * [1, -1], 2).tolist())
for n, p in dict(BATT_minus=(669, 1047), BATT_plus=(669, 1115), pad5V=(712, 1291), padG=(883, 1291), RX2=(885, 310), TX2=(852, 341), antenna=(915, 372)).items(): print(n, px(*p))
