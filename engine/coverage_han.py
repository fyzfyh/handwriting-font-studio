"""Choose diverse, disjoint Han samples without depending on a particular printed list."""

from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256

from common import H, SETS, paths

# Conservative, hand-curated anchors for structures which are hard to infer from
# stroke bounding boxes alone. These are examples, not required characters.
SIMPLE = (
    "一乙二十丁厂七卜八人入儿匕几九刁了刀力乃又三干于亏工土士才下寸大丈与万上小口山巾千乞川"
    "个夕久么勺凡及广亡门丫义之尸己已巳弓子也女刃飞习叉马乡丰王井天夫元无木五厅不犬太尤车"
    "巨牙屯戈互瓦止少曰日中贝内水见午牛手毛气长片币斤父月氏欠风丹心火为斗文方巴办书玉主"
    "永禾田由甲申电目白自鸟西雨而再曲米羊竹成我身言更母本术东正平生用民先出龙乐立果里"
)
ENCLOSED = (
    "国回园圆围田团图囚固因困四圈恩思风同问间闹闻闪闭闷阅阔闯阁阐闲阀闸向周网内两再区医匠"
    "匹可司句包勾局层展屋居属尽原历压厉厚应度府底座床店广病痛房庭建延起走超越赶越赵远近"
    "道过还退进边选送逃追运连这速达造通迫适达遇道迈透迟返递迷避退途逐述送运随包围函幽凶"
    "质后反左右有在布存成盛感或武处尼尾尽眉度席库庆康应废店庙"
)
RADICALS = {
    "亻": "什代们休体作便件位但信他你任住优传低供使保例做修倍什借值依像化候仅份倒健",
    "氵": "江河海汉清流没活法治深游湖油洗波济混消源满沿温测河沙流注演液酒洲浮浓港",
    "扌": "打把技提接推指报持据抱找排拉投控挂按护抽担择抓换摇扩播挤探拍挥批操摇描",
    "讠": "说话语认让记议设论计请词读详谈调讲许证识诉误诗试评谢谁该访课记讲诚说语",
    "木": "林校样机根村树相格桥权极杆材板标模构核松析检植检楼样械杯概棒格棋机",
    "日": "明时晚晴晓早星景是最春晨暑昨暗映旧旺照量显题暖日晶普",
    "纟": "红级经统给结练组约编纸维绝细线终绪织绍纪绿缓绕绩纷续继约",
    "艹": "花草节英落茶黄藏药苦菜莫蓝薄苏节若范荣艺营著获蒙董菜苗",
    "宀": "安家字定实室完容密它守官客宣察宽富宜寄寒害宝宁宗案宫",
    "辶": "近远道过还速退进边选送逃追运连这达造通迫适迈透迟返递迷避途逐述遇",
    "竹": "第等算答笔符篇简管笑签策籍筑筒箱",
    "女": "好如始妈她妹婚姓妨妇妙娘姐奶姑娃娇",
}
# Minimum evidence for a working fit. These gates are engineering defaults,
# not an estimate of the probability that a note was transcribed correctly.
MINIMUM = {"独体": 6, "左右": 24, "上下": 15, "包围": 4, "少笔": 16, "中笔": 55, "多笔": 15}
MIN_RADICALS = 6
HAN = frozenset(H)


def structure(c, strokes):
    if c in SIMPLE:
        return "独体"
    if c in ENCLOSED:
        return "包围"
    # Look for a possible prefix/suffix cut in writing order. Limit the
    # overlap and require a substantial component on both sides of the cut.
    best = (-1.0, "交叠")
    for axis, label in enumerate(("左右", "上下")):
        bounds = [
            (min(pt[axis] for pt in line), max(pt[axis] for pt in line)) for line in strokes if line
        ]
        if axis:
            bounds = [(-hi, -lo) for lo, hi in bounds]
        if len(bounds) < 3:
            continue
        lo, hi = min(t[0] for t in bounds), max(t[1] for t in bounds)
        size = max(1, hi - lo)
        left = []
        edge = lo
        for a, b in bounds:
            edge = max(edge, b)
            left.append(edge)
        right = hi
        for i in range(len(bounds) - 1, 0, -1):
            right = min(right, bounds[i][0])
            if min(left[i - 1] - lo, hi - right) < size * 0.12:
                continue
            gap = (right - left[i - 1]) / size
            if gap >= -0.08 and gap > best[0]:
                best = (gap, label)
    return best[1]


@lru_cache(1)
def categories():
    letters = {}
    groups = defaultdict(set)
    for key, text in RADICALS.items():
        for c in text:
            groups[c].add(key)
    for c, strokes in paths().items():
        complexity = "少笔" if len(strokes) <= 5 else "中笔" if len(strokes) <= 10 else "多笔"
        letters[c] = (structure(c, strokes), complexity, tuple(sorted(groups[c])))
    return letters


def inventory(chars):
    counts = Counter()
    parts = set()
    index = categories()
    for c in chars:
        form, complexity, radicals = index[c]
        counts.update((form, complexity))
        parts.update(radicals)
    return counts, parts


def gaps(counts, parts):
    short = {name: n - counts[name] for name, n in MINIMUM.items() if counts[name] < n}
    if len(parts) < MIN_RADICALS:
        short["偏旁种类"] = MIN_RADICALS - len(parts)
    return short


def suggestions(chars, short, parts, lower_bound):
    """Prefer already familiar A4 examples, covering more than one gap per addition."""
    index = categories()
    options = list(dict.fromkeys(SETS["compact"][:300] + SETS["standard"][:540] + H))
    selected = set(chars)
    remaining = dict(short)
    have = set(parts)
    result = []
    while remaining:

        def benefits(c):
            form, weight, roots = index[c]
            gain = [k for k in (form, weight) if k in remaining]
            if "偏旁种类" in remaining and have.isdisjoint(roots) and roots:
                gain.append("偏旁种类")
            return gain

        top = []
        best = None
        for c in options:
            if c in selected:
                continue
            gain = benefits(c)
            if len(gain) > len(top):
                best, top = c, gain
                if len(gain) == 3:
                    break
        if best is None:
            raise ValueError("无法从公共字表中选择补写样字")
        result.append(best)
        selected.add(best)
        have.update(index[best][2])
        for k in top:
            remaining[k] -= 1
            if remaining[k] <= 0:
                remaining.pop(k)
    result.extend([c for c in options if c not in selected][: max(0, lower_bound - len(result))])
    return "".join(result)


def coverage(samples):
    chars = HAN.intersection(samples)
    counts, parts = inventory(chars)
    short = gaps(counts, parts)
    need = max(0, 300 - len(chars))
    return dict(
        unique_han=len(chars),
        counts=dict(sorted(counts.items())),
        radical_families=sorted(parts),
        gaps=short,
        minimum=300,
        holdout=40 if len(chars) >= 540 else 30,
        suggested=suggestions(chars, short, parts, need) if chars else SETS["compact"][:300],
    )


def split_notes(samples):
    """Deterministic proportional holdout by Unicode, structure and stroke count."""
    index = categories()
    chars = sorted(HAN.intersection(samples))
    if len(chars) < 300:
        raise ValueError("笔记样本不足，至少需要 300 个可靠的不同汉字")
    k = 40 if len(chars) >= 540 else 30
    groups = defaultdict(list)
    for c in chars:
        groups[index[c][:2]].append(c)
    ranks = []
    for group in groups.values():
        group.sort(key=lambda c: sha256(c.encode()).digest())
        ranks.extend(((i + 0.5) / len(group), c) for i, c in enumerate(group))
    test = "".join(c for _, c in sorted(ranks)[:k])
    return "".join(c for c in chars if c not in test), test
