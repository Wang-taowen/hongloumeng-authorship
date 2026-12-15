# -*- coding: utf-8 -*-
"""公共配置与文本归一化工具。"""
import os, re, json, sys

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS_RAW = r"D:\Desktop\红楼梦"
CORPUS = os.path.join(ROOT, "corpus")
RESULTS = os.path.join(ROOT, "results")
FIGURES = os.path.join(ROOT, "figures")
for d in (CORPUS, RESULTS, FIGURES):
    os.makedirs(d, exist_ok=True)

GROUPS = ["脂本前80", "程高后40", "癸酉后28"]
GROUP_COLOR = {"脂本前80": "#4477aa", "程高后40": "#cc6677", "癸酉后28": "#228833"}

from opencc import OpenCC
_cc = OpenCC("t2s")

# 保护性词表：这些词里的"著"不是动态助词，不能转成"着"
_ZHU_PROTECT = ["著作", "著名", "显著", "卓著", "原著", "译著", "巨著", "遗著",
                "著书", "著述", "编著", "著称", "昭著", "著录", "土著", "著者",
                "新著", "著文", "名著", "专著", "著者", "撰著", "著籍"]

# 异体字归一（简体侧），OpenCC 之外的补充
_VARIANT_MAP = {
    "偺": "咱", "妳": "你", "牠": "它", "箇": "个", "徧": "遍", "覩": "睹",
    "祇": "只", "衹": "只", "係": "系", "鍼": "针", "鎗": "枪", "堦": "阶",
    "倂": "并", "迺": "乃", "歎": "叹", "盃": "杯", "況": "况", "湧": "涌",
    "喫": "吃", "噹": "当", "嚕": "噜", "囌": "苏", "揹": "背", "搨": "拓",
    "瞭": "了", "徬": "彷", "彿": "佛", "髣": "彷", "鬆": "松", "鬨": "哄",
    "鬥": "斗", "鬭": "斗", "覊": "羁", "羈": "羁", "牀": "床", "脣": "唇",
    "脇": "胁", "脈": "脉", "脫": "脱", "腳": "脚", "膩": "腻", "臟": "脏",
    "髒": "脏", "舖": "铺", "艸": "草", "荳": "豆", "菓": "果", "蔔": "卜",
    "薑": "姜", "薙": "剃", "藭": "穹", "蛕": "蛔", "蜨": "蝶", "蠭": "蜂",
    "螘": "蚁", "蟁": "蚊", "蠅": "蝇", "蠍": "蝎", "襍": "杂", "襖": "袄",
    "袴": "裤", "裌": "夹", "裡": "里", "覷": "觑", "覦": "觎", "覬": "觊",
    "覲": "觐", "覿": "觌", "觔": "筋", "註": "注", "詠": "咏", "誌": "志",
    "諡": "谥", "謚": "谥", "譁": "哗", "讌": "燕", "讚": "赞", "豔": "艳",
    "豓": "艳", "貍": "狸", "獺": "獭", "猨": "猿", "麐": "麟", "麤": "粗",
    "麄": "粗", "黏": "粘", "黴": "霉", "齣": "出", "齧": "啮", "齩": "咬",
    "鴈": "雁", "鵞": "鹅", "鶯": "莺", "鷄": "鸡", "雞": "鸡", "鵰": "雕",
    "彫": "雕", "琱": "雕", "甯": "宁", "寍": "宁", "甦": "苏", "癒": "愈",
    "癥": "症", "皁": "皂", "眥": "眦", "睏": "困", "矇": "蒙", "瞭": "了",
    "磣": "碜", "磕": "磕", "祕": "秘", "禱": "祷", "稭": "秸", "穀": "谷",
    "穅": "糠", "窓": "窗", "窻": "窗", "牕": "窗", "筍": "笋", "箒": "帚",
    "簞": "箪", "籐": "藤", "籰": "籰", "粧": "妆", "糢": "模", "餬": "糊",
    "餚": "肴", "餵": "喂", "餽": "馈", "饍": "膳", "饑": "饥", "饜": "餍",
    "駝": "驼", "驢": "驴", "驃": "骠", "骯": "肮", "髏": "髅", "鬢": "鬓",
    "魘": "魇", "魎": "魉", "魍": "魍", "鯗": "鲞", "鰥": "鳏", "鱉": "鳖",
    "鳧": "凫", "鳬": "凫", "鵑": "鹃", "鵲": "鹊", "鶺": "鹡", "鴒": "鸰",
    "鸕": "鸬", "鷀": "鹚", "鸚": "鹦", "鵡": "鹉", "鸞": "鸾", "鳳": "凤",
    "鴛": "鸳", "鴦": "鸯", "鴉": "鸦", "鴆": "鸩", "鴇": "鸨", "鵓": "鹁",
    "鴣": "鸪", "鵪": "鹌", "鶉": "鹑", "鵬": "鹏", "鶴": "鹤", "鷺": "鹭",
    "鷹": "鹰", "鸛": "鹳", "鸝": "鹂", "鷸": "鹬", "鷗": "鸥", "鷂": "鹞",
}
# 注意：上表多数已是繁体→简体由 OpenCC 处理；这里只保留 OpenCC 不处理的。
# 为避免过度转换（如"瞭望"的瞭），删除有歧义的条目。
for _k in ["瞭", "註", "誌", "藉", "乾", "藉", "齣", "黏", "彫", "琱", "甯", "癒", "癥", "矇", "覊"]:
    _VARIANT_MAP.pop(_k, None)

_VARIANT_RE = re.compile("|".join(map(re.escape, _VARIANT_MAP)))

def normalize(text):
    """繁→简 + 异体归一 + 标点统一。保留换行与段落。"""
    t = _cc.convert(text)
    # 保护"著作"类词
    holds = {}
    for i, w in enumerate(_ZHU_PROTECT):
        if w in t:
            key = f"\x00{i}\x00"
            holds[key] = w
            t = t.replace(w, key)
    t = t.replace("著", "着")
    for key, w in holds.items():
        t = t.replace(key, w)
    t = _VARIANT_RE.sub(lambda m: _VARIANT_MAP[m.group()], t)
    # 引号统一
    t = t.replace("「", "“").replace("」", "”").replace("『", "‘").replace("』", "’")
    t = t.replace("﹁", "“").replace("﹂", "”").replace("﹃", "‘").replace("﹄", "’")
    # 统一省略号/破折号
    t = t.replace("⋯⋯", "……").replace("⋯", "…").replace("······", "……")
    t = t.replace("──", "——").replace("─", "—")
    return t

# 分析用汉字串（去掉标点、空白、数字、拉丁字母）
_HAN_RE = re.compile(r"[一-鿿]")
def han_only(text):
    return "".join(_HAN_RE.findall(text))

_SENT_SPLIT = re.compile(r"[。！？!?]+")
def sentences(text):
    """按 。！？ 切句；引号内句子同样计入。返回非空句列表。"""
    parts = _SENT_SPLIT.split(text)
    return [p.strip() for p in parts if han_only(p)]

_DIALOG_RE = re.compile(r"“([^”]*)”", re.S)
def dialogues(text):
    return [m.group(1) for m in _DIALOG_RE.finditer(text)]

def load_chapters():
    with open(os.path.join(CORPUS, "chapters.json"), encoding="utf-8") as f:
        return json.load(f)

def save_json(obj, name):
    with open(os.path.join(RESULTS, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)

def load_json(name):
    with open(os.path.join(RESULTS, name), encoding="utf-8") as f:
        return json.load(f)