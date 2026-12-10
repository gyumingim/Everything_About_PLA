"""Bambu Studio 사용자 프리셋을 시스템 기본값(상속 체인 끝까지 펼친 값)과 비교.
사용: python diff_vs_default.py <user_preset.json> [...]   → 마크다운 표 출력"""
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
SYS = os.path.join(os.environ["APPDATA"], "BambuStudio", "system", "BBL")
META = {"from", "inherits", "name", "version", "print_settings_id", "filament_settings_id",
        "setting_id", "instantiation", "type", "filament_extruder_variant", "print_extruder_variant",
        "print_extruder_id", "compatible_printers", "filament_id"}

def find(name):
    for sub in ("process", "filament", "machine"):
        p = os.path.join(SYS, sub, name + ".json")
        if os.path.exists(p):
            return p
    raise FileNotFoundError(name)

def resolve(name):
    d = json.load(open(find(name), encoding="utf-8"))
    base = resolve(d["inherits"]) if d.get("inherits") else {}
    base.update(d)
    return base

IDX = 0  # 배열 값의 칸: 0 = Direct Drive Standard (P1S), 1 = High Flow

def show(v):
    if isinstance(v, list):
        v = v[IDX] if len(v) > IDX else v[0]
    return str(v)

for path in sys.argv[1:]:
    u = json.load(open(path, encoding="utf-8"))
    d = resolve(u["inherits"])
    print(f"\n### {u['name']}  (기본: {u['inherits']})\n")
    print("| 키 | 기본값 | 내 값 |\n|---|---|---|")
    for k in sorted(u):
        if k in META:
            continue
        a, b = show(d.get(k, "nil")), show(u[k])
        a = "(기본 미지정)" if a == "nil" else a
        if b != "nil" and a != b:
            print(f"| `{k}` | {a} | **{b}** |")
