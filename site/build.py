"""site/public/strength.html 생성 — 숫자는 전부 web/data.py 에서 읽는다 (손으로 옮기지 않음).
사용: python site/build.py   그 다음  cd site && npx -y wrangler@4 deploy
계산식은 web/calc.py 의 material() · solid_fraction()(rect) 를 JS 로 옮긴 것."""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "web"))
import data  # noqa: E402

D = {
    "INFILL": data.INFILL,
    "WALL": data.WALL,
    "WALL_REF": data.WALL_REF,
    "INFILL_PATTERN": data.INFILL_PATTERN,
    "DIRECTION": data.DIRECTION,
    "ANOVA": data.ANOVA,
    "INTERACTION": data.INTERACTION,
    "MASS_EFF": data.MASS_EFF,
    "OPTIMUM": data.OPTIMUM,
    "SOURCES": {str(k): v for k, v in data.SOURCES.items()},
    "RHO": data.RHO_PLA,
    "ROM": json.loads((Path(__file__).parent / "fit" / "rom_params.json").read_text(encoding="utf-8")),
}

tpl = (Path(__file__).parent / "strength.tpl.html").read_text(encoding="utf-8")
out = tpl.replace("/*DATA*/null", json.dumps(D, ensure_ascii=False)) \
         .replace("{{BUILT}}", date.today().isoformat())
(Path(__file__).parent / "public" / "strength.html").write_text(out, encoding="utf-8")
print("wrote site/public/strength.html")
