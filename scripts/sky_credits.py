"""Complete film attribution, including the separate context-height sources.

The frozen soundtrack credits in the animation project are kept as-is.
The complete text travels with both exports and both new editing timelines.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCORE = ROOT / "audio/through-sky/CREDITS.txt"
EXTRA = """校园与周边建筑
© OpenStreetMap contributors · ODbL 1.0 · https://opendatacommons.org/licenses/odbl/1-0/
CNBH-10m (2020) · Wanben Wu · CC BY 4.0 · https://doi.org/10.5281/zenodo.7064268
3D-GloBFP Part X v3 · Che et al. · CC BY 4.0 · https://doi.org/10.6084/m9.figshare.28906499.v3
Papini, Rao & Egger · Hangzhou panel, v4.1 · CC0 1.0 · https://doi.org/10.7910/DVN/3LTFEW
地理数据经投影、筛选、区域统计、分档与手工校正。部分校外高度取自上述遥感估算的组合。
The city heights are modified estimates. See SOURCES.md for coverage and uncertainty.
https://creativecommons.org/licenses/by/4.0/ · https://creativecommons.org/publicdomain/zero/1.0/
CC0 的人物说明限本片采用的模型与服饰资产。软件本身按各自许可发布。
"""


def credit_text():
    return SCORE.read_text(encoding="utf-8").rstrip() + "\n\n" + EXTRA
