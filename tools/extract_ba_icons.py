"""Extract Broken Arrow unit silhouette icons (labelled "*_Label" textures) for the
units in the roster from the installed Broken Arrow bundles into PNG files."""
import os
import sys

import UnityPy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import roster as RO  # noqa: E402

BA_BASE = os.path.expandvars(r"%USERPROFILE%\Saved Games\Broken.Arrow.Russian.Guard\BrokenArrow_Data\StreamingAssets\aa\PC")
BUNDLE = os.path.join(BA_BASE, "unitlabels_assets_all_cd24462582b9020da8e27bbbee0749a0.bundle")
OUT = os.path.join(os.path.dirname(HERE), "reference", "broken_arrow", "icons")

wanted = {u["icon"] + "-Label" for u in RO.UNITS}
os.makedirs(OUT, exist_ok=True)
env = UnityPy.load(BUNDLE)
got = 0
for o in env.objects:
    if o.type.name != "Texture2D":
        continue
    d = o.read()
    name = d.m_Name
    if name in wanted:
        dst = os.path.join(OUT, name.replace("-Label", "") + ".png")
        if not os.path.exists(dst):
            img = d.image
            img.save(dst)
        got += 1
missing = sorted(w[:-6] for w in wanted if not os.path.exists(os.path.join(OUT, w[:-6] + ".png")))
print("extracted icons:", got, "missing:", missing)
