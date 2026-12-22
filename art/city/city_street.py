"""ชุดถนนเมือง `city_street`: ตึกแถว แผงลอย รถ เรือ ต้นไม้ เสาไฟ ของหลังรอยแยก จุดบริการ และของกลางในดันเจียน

รัน:  blender -b --factory-startup -P art/city/city_street.py
      CITY_ONLY="shop_a,neon_*" blender ...   สร้างเฉพาะบางชิ้นตอนลองงาน (ไม่เขียน .blend / meta)

ผลลัพธ์: art/out/city_street.glb -> public/models/city_street.glb · art/blend/city_street.blend · art/meta/city_street.json
ทุกชิ้นใช้วัสดุเดียว พาเลต 32 ช่อง × หลายแถว ช่องเดียวกันมีบทบาทเดียวกันทุกแถว (ดูชื่อช่องใน city_street_parts.py)
เกมจึงเปลี่ยนสีชิ้นเดิมได้ด้วยการเลื่อน UV.y ไปทีละ 1/จำนวนแถว
"""
import fnmatch
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city_street_parts as K  # noqa: E402
import city_street_buildings  # noqa: E402,F401
import city_street_signs  # noqa: E402,F401
import city_street_stalls  # noqa: E402,F401
import city_street_vehicles  # noqa: E402,F401
import city_street_props  # noqa: E402,F401
import city_street_nature  # noqa: E402,F401
import city_street_rift  # noqa: E402,F401
import city_street_service  # noqa: E402,F401

M = K.M
NAME = "city_street"

BASE = {
    0: "#5b5449", 1: "#857b68", 2: "#403b38", 3: "#7d2f2a", 4: "#b3a27c", 5: "#7f8182", 6: "#2d2c33", 7: "#64605b", 8: "#403d3e", 9: "#8a6844",
    10: "#5f4430", 11: "#38281f", 12: "#64904a", 13: "#35633e", 14: "#1b382c", 15: "#7d4830", 16: "#b3aa99", 17: "#a83a34", 18: "#17161d", 19: "#35608c",
    20: "#85847d", 21: "#a9823e", 22: "#2a2431", 23: "#1c2736",
    24: "#f0a24a", 25: "#ffe2a8", 26: "#7fc4e8", 27: "#ff4d6a", 28: "#35e0cf", 29: "#ffcf4d", 30: "#a65cff", 31: "#ff5436",
}
ROWS = {
    # ตึก
    "ochre": {0: "#75603c", 1: "#97845c", 2: "#4d3f2e", 3: "#83302a", 4: "#baa473"},
    "sage": {0: "#4e5f56", 1: "#77877a", 2: "#36433f", 3: "#2c625a", 4: "#a9a184"},
    "rose": {0: "#744b43", 1: "#977465", 2: "#4c3231", 3: "#355675", 4: "#b3a493", 17: "#a8407c", 27: "#ff5fa8"},
    "teal": {0: "#31565a", 1: "#628280", 2: "#233c42", 3: "#93602e", 4: "#bca06a", 27: "#ff8a3c"},
    "timber": {0: "#513a29", 1: "#74573d", 2: "#352720", 3: "#66302c", 4: "#9d855a", 28: "#7fe0a0"},
    "plum": {0: "#473e63", 1: "#71668a", 2: "#2f2945", 3: "#803656", 4: "#a893a0", 27: "#ff4fc0", 28: "#59b8ff"},
    "slate": {0: "#59545c", 1: "#7d767c", 2: "#3c3840", 3: "#a5622c", 4: "#c4a964"},
    "lacquer": {0: "#2d2735", 1: "#50475a", 2: "#1d1923", 3: "#7e2630", 4: "#b98d42", 5: "#6c7080"},
    # สีรถ (ช่อง 22 = สีตัวถัง 21 = สีหลังคา)
    "cab_green": {0: "#4b4e5c", 3: "#2f6a4a", 4: "#b7973c", 21: "#b39335", 22: "#1f5a43"},
    "cab_rose": {0: "#4b4e5c", 3: "#8c3b62", 4: "#b99aa4", 21: "#97476c", 22: "#7d3258"},
    "cab_blue": {0: "#4b4e5c", 3: "#2f5a8c", 4: "#9fb0bd", 21: "#8794a3", 22: "#27497a"},
    "cab_amber": {0: "#4b4e5c", 3: "#a8592a", 4: "#c9b184", 21: "#b8a077", 22: "#93491f"},
}
ROW_NAMES = list(ROWS)


def main():
    t0 = time.time()
    only = [s for s in os.environ.get("CITY_ONLY", "").split(",") if s]
    names = [n for n in K.REG if not only or any(fnmatch.fnmatch(n, o) for o in only)]
    M.reset()
    mat = M.palette_rows(NAME, [{**BASE, **r} for r in ROWS.values()])
    obs, meta = [], {}
    for n in names:
        p = K.REG[n]()
        if isinstance(p.row, str):
            p.row = ROW_NAMES.index(p.row)
        ob = p.build(mat)
        lo, hi = p.bounds()
        obs.append(ob)
        meta[n] = {**p.meta, "h": round(float(hi[2]), 2)}
        print(f"  {n:16s} {ob['tris']:5d}/{p.budget:<5d} x {lo[0]:6.2f}..{hi[0]:5.2f}  y {lo[1]:6.2f}..{hi[1]:5.2f}  z {lo[2]:5.2f}..{hi[2]:5.2f}")
    if not only:
        M.save_blend(NAME)
        M.write_meta(NAME, {"rows": ROW_NAMES, "pieces": meta})
    kb = M.export_glb(NAME, obs, anims=False) // 1024
    print(f"{NAME}: {len(obs)} ชิ้น {sum(o['tris'] for o in obs)} tris {kb} KB {time.time() - t0:.1f} วิ")


main()
