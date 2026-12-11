"""§32: Z measures (detector + photo blocks) and ResNet-50 embedding on the 133 posters."""
import json, math, os, sys
import numpy as np, torch
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from groups_run import load
import figurative
from torchvision.models.detection import fasterrcnn_mobilenet_v3_large_fpn, FasterRCNN_MobileNet_V3_Large_FPN_Weights
from torchvision.models import resnet50, ResNet50_Weights
import torchvision.transforms.functional as TF

torch.set_num_threads(2)
det = fasterrcnn_mobilenet_v3_large_fpn(weights=FasterRCNN_MobileNet_V3_Large_FPN_Weights.DEFAULT).eval()
rw = ResNet50_Weights.IMAGENET1K_V2
res = resnet50(weights=rw).eval(); res.fc = torch.nn.Identity()
MEAN, STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]


@torch.no_grad()
def one(im):
    im = im.convert("RGB")
    s = 800 / max(im.size); d = im.resize((round(im.width * s), round(im.height * s)))
    out = det([TF.to_tensor(d)])[0]
    keep = out["scores"] >= 0.5
    boxes, labels = out["boxes"][keep].numpy(), out["labels"][keep].numpy()
    H, W = d.height, d.width; m = np.zeros((H, W), bool)
    for b, l in zip(boxes, labels):
        if l == 1:
            m[int(b[1]):int(b[3]), int(b[0]):int(b[2])] = True
    e = res(TF.normalize(TF.to_tensor(im.resize((224, 224))), MEAN, STD)[None])[0].numpy()
    return dict(Z_person=float(m.mean()), Z_obj=math.log1p(int(keep.sum())), Z_photo=figurative.photo_share(im),
                det=[[int(l), round(float(s), 2)] for l, s in zip(labels, out["scores"][keep].numpy())]), (e / np.linalg.norm(e)).tolist()


if __name__ == "__main__":
    keys = json.load(open("groups_results.json"))["keys"]
    Z, E = {}, {}
    for k in keys:
        Z[k], E[k] = one(load(k))
    json.dump(Z, open("deep_Z.json", "w"), indent=0)
    np.save("deep_E.npy", np.array([E[k] for k in keys], np.float32))
    print(len(Z), sum(Z[k]["Z_person"] > 0 for k in keys), "posters with a person")
