"""ประกอบไฟล์อาชีพ: ชุดสองทรงร่าง + อาวุธ + ท่าต่อสู้ -> public/models/player_<อาชีพ>.glb และ art/meta/player_<อาชีพ>.json

ชื่อชิ้น: outfit_<อาชีพ>_a / _b, weapon_*          ชื่อคลิปที่ต้องมีทุกอาชีพ: cidle crun a1 a2 a3 a4 s1 s2 s3 s4 ult
meta: act = { คลิป: {hits:[วินาทีที่โดน...], move:[ระยะพุ่งไปหน้า(ม.), เริ่ม, จบ], cancel: วินาทีที่กดท่าต่อไปได้} }  trail = {R:[โคนใบ,ปลายใบ], L:[...]} เมตรตามแนวอาวุธ
"""
import rig as R
from rig import A, BASE_PAL, BONES, HU, M


def build(name, pal, outfit, weapons, clips, meta):
    M.reset()
    rg = M.Rig(BONES)
    rg.build()
    full = {**BASE_PAL, **pal}
    mat = M.palette_rows(name + "_pal", [full])
    obs, info = [], []

    def done(m):
        m.material = mat
        ob = m.build(rg, obj_name=m.name)
        obs.append(ob)
        info.append(f"{ob.name}:{ob['tris']}")
    for bt in ("a", "b"):
        m = R.model(f"outfit_{name}_{bt}")
        outfit(m, bt)
        done(m)
    m = R.model("weapon", ao=0.0)
    weapons(m)
    done(m)
    h = A.Humanoid(rg)
    clips(h)
    A.clear_pose(rg.obj)
    M.save_blend("player_" + name)
    have = {a.name for a in h.actions}
    need = {"cidle", "crun", "a1", "a2", "a3", "a4", "s1", "s2", "s3", "s4", "ult"}
    if need - have:
        raise RuntimeError(f"{name}: ขาดคลิป {sorted(need - have)}")
    act = meta["act"]
    for n in sorted(have & need - {"cidle", "crun"}):
        a = act.get(n)
        if a is None:
            raise RuntimeError(f"{name}: meta ไม่มี {n}")
        k = next(x for x in h.actions if x.name == n)
        a["dur"] = round(float(k.frame_range[1] - k.frame_range[0]) / A.FPS, 3)
        a.setdefault("cancel", round(a["dur"] * 0.7, 3))
        for t in a["hits"]:
            if t > a["dur"]:
                raise RuntimeError(f"{name}.{n}: จังหวะโดน {t} เกินความยาวท่า {a['dur']}")
    M.write_meta("player_" + name, meta)
    print(" ".join(info))
    print("player_" + name, "KB", M.export_glb("player_" + name, [rg.obj, *obs]) // 1024)
