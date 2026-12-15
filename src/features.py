# -*- coding: utf-8 -*-
"""逐回特征提取。
输出:
  results/features.csv      每回 ~200 个标量特征
  results/char_ngrams.npz   字级 1/2/3-gram 计数矩阵 (148回)
  results/word_freq.json    每回 jieba 词频
  results/probes.csv        探针词表逐回频数
"""
import os, re, json, math, sys, io
import numpy as np
import pandas as pd
import jieba
from collections import Counter
from common import (load_chapters, han_only, sentences, dialogues, RESULTS,
                    save_json, GROUPS)

jieba.setLogLevel(60)

# ---- 虚字表：参照李贤平(1987)47虚字思路，覆盖文言虚字+白话虚字 ----
FUNC_CHARS = list("之其或亦方才即便就但都却倒要这那你我他她它们呢么吗罢了的着给来去起过还再又更很太极最只别可能得把被向从对为因所以如若虽则而且乃焉哉乎矣夫盖惟唯殆欤耶耳兮")
FUNC_WORDS = ["咱们","我们","你们","他们","她们","它们","自己","大家","人家","别人",
              "刚才","才刚","越发","更加","难道","可巧","偏生","越性","横竖","左右",
              "索性","干脆","未免","不觉","登时","即刻","连忙","急忙","赶忙","慌忙",
              "一面","一头","一径","一直","一向","从来","素日","平日","往常","如今",
              "此刻","此时","当下","目下","眼前","方才","方今","将近","约莫","大约",
              "不过","只是","只有","除非","但凡","凡是","莫不","无不","皆","俱",
              "什么","怎么","怎样","这么","那么","这样","那样","多咱","多早晚",
              "难道说","岂","宁可","宁愿","情愿","乐意","愿意","敢自","生恐","惟恐",
              "省得","免得","落得","乐得","好在","幸亏","亏得","多亏","巴巴","白白",
              "悄悄","偷偷","暗暗","默默","呆呆","怔怔","痴痴","傻傻","愣愣"]
# 引导词（对话标记）
SAY_WORDS = ["笑道","说道","问道","答道","忙道","冷笑道","叹道","哭道","怒道","喝道",
             "叫道","嚷道","喊道","叱道","骂道","劝道","陪笑道","叹口气道","点头道",
             "摇头道","沉吟道","想了一想道","半晌道","接口道","接说道","回说道"]
# 脂本特征词（陈大康1987等指出的前80回习惯语）
ZHI_WORDS = ["越性","可巧","偏生","促狭","歪派","作践","生恐","敢自","左不过","白眉赤眼",
             "挨次","掌不住","撑不住","没的","劳什子","捞什子","嗔着","歪缠","厮混",
             "才刚","越发","横竖","巴巴儿","白眉赤眼儿","不当家","拉硬屎","放屁","扯臊",
             "小蹄子","囚攮的","下流种子","猴儿崽子","娼妇","粉头","骚","屄","肏"]
# 程高本编辑探针（陈大康指出的后40回替换词）
CHENG_WORDS = ["刚才","更加","我们","奴才","难道","索性","干脆","未免","不觉","登时",
               "即刻","不觉的","不由得","禁不住","忍不住","连忙","急忙","赶忙"]
# 现代汉语探针（晚清以后才常见的双音词；古已有之者由三组频率对照甄别）
MODERN_WORDS = ["问题","情况","状态","心理","精神","情绪","印象","概念","逻辑","组织",
                "系统","绝对","客观","主观","直接","间接","具体","抽象","分析","影响",
                "环境","气氛","神经","刺激","反应","条件","水平","程度","范围","阶段",
                "过程","目标","计划","任务","工作","社会","思想","意识","观念","态度",
                "感情","爱情","婚姻","自由","平等","独立","个性","性格","气质","灵魂",
                "命运","悲剧","戏剧","小说","文学","艺术","文化","文明","历史","时代",
                "世纪","年代","空气","时间","空间","世界","人生","生活","生命","死亡",
                "现实","理想","幻想","想象","感觉","感受","表情","表现","表达","表示",
                "代表","象征","意义","意思","价值","观点","立场","原则","规则","规律",
                "理论","实践","经验","教训","批评","批判","斗争","革命","运动","活动",
                "行动","行为","作风","风格","形式","内容","结构","局面","形势","趋势",
                "潮流","方向","路线","政策","制度","机构","机关","单位","部门","领导",
                "干部","群众","人民","公民","国民","国家","政府","政治","经济","军事",
                "外交","法律","法庭","审判","判决","犯罪","罪犯","警察","公安","侦探",
                "调查","研究","科学","技术","工程","工业","农业","商业","贸易","市场",
                "货币","金融","银行","资本","资产","财产","财富","贫困","富裕","发展",
                "进步","落后","先进","现代","古代","当代","未来","前途","机会","机遇",
                "挑战","竞争","合作","团结","统一","分裂","自主","自动","积极","消极",
                "乐观","悲观","肯定","否定","确定","确认","认为","以为","觉得","感到"]
# 脂批预告后文情节的探针词
FUBI_WORDS = ["神庙","情榜","卫若兰","射圃","茜雪","红玉","小红","贾芸","紫檀堡","蒋玉菡",
              "琪官","袭人","麝月","白首双星","麒麟","湘云","乞丐","酸虀","破毡","悬崖撒手",
              "扫雪","哭向金陵","刘姥姥","巧姐","板儿","佛手","柚子","瓜洲","妙玉","风尘",
              "肮脏","强梁","迎春","孙绍祖","中山狼","探春","远嫁","风筝","惜春","缁衣",
              "青灯","古佛","元春","虎兕","大梦归","可卿","天香楼","遗簪","更衣","倪二",
              "醉金刚","茜香罗","汗巾","通灵","误窃","甄宝玉","送玉","十独吟","五美吟",
              "证前缘","落叶萧萧","寒烟漠漠","凤尾森森","龙吟细细","菖菱","贾菖","贾菱",
              "狱","岳神庙","狱神庙","供奉","有始有终","花袭人","情不情","情情","太虚幻境",
              "警幻","千红一窟","万艳同杯","群芳髓","白骨如山","忘姓氏","公子红妆"]
# 主要人物（别名合并）
PERSONS = {
    "宝玉": ["宝玉","怡红公子","绛洞花主","富贵闲人"],
    "黛玉": ["黛玉","颦儿","颦颦","潇湘妃子","林妹妹","林姑娘"],
    "宝钗": ["宝钗","蘅芜君","宝姑娘","薛大姑娘"],
    "凤姐": ["凤姐","熙凤","凤辣子","琏二奶奶","凤丫头"],
    "贾母": ["贾母","史太君","老太太","老祖宗"],
    "王夫人": ["王夫人"], "邢夫人": ["邢夫人"], "贾政": ["贾政","政老爷","政老爹"],
    "贾赦": ["贾赦"], "贾珍": ["贾珍"], "贾琏": ["贾琏","琏二爷"],
    "贾蓉": ["贾蓉"], "贾兰": ["贾兰"], "贾环": ["贾环"], "赵姨娘": ["赵姨娘"],
    "探春": ["探春","蕉下客","三姑娘","三妹妹"], "迎春": ["迎春","二姑娘","二姐姐","菱洲"],
    "惜春": ["惜春","四姑娘","四妹妹","藕榭"], "湘云": ["湘云","史大姑娘","枕霞旧友","云丫头"],
    "妙玉": ["妙玉","槛外人"], "元春": ["元春","元妃","贵妃","贾妃"],
    "可卿": ["可卿","秦氏","蓉大奶奶","兼美"], "香菱": ["香菱","秋菱","甄英莲","英莲"],
    "平儿": ["平儿"], "袭人": ["袭人","花珍珠","珍珠"], "晴雯": ["晴雯"],
    "麝月": ["麝月"], "紫鹃": ["紫鹃","鹦哥"], "鸳鸯": ["鸳鸯"], "金钏": ["金钏"],
    "司棋": ["司棋"], "芳官": ["芳官"], "龄官": ["龄官"], "刘姥姥": ["刘姥姥","刘老老"],
    "巧姐": ["巧姐","大姐儿","大姐"], "李纨": ["李纨","稻香老农","珠大奶奶"],
    "秦钟": ["秦钟","鲸卿"], "柳湘莲": ["柳湘莲","冷二郎"], "薛蟠": ["薛蟠","呆霸王","文龙"],
    "薛姨妈": ["薛姨妈"], "宝琴": ["宝琴"], "岫烟": ["岫烟","邢岫烟"],
    "尤氏": ["尤氏"], "尤二姐": ["尤二姐","尤二姨"], "尤三姐": ["尤三姐"],
    "贾雨村": ["贾雨村","雨村","贾化"], "甄士隐": ["甄士隐","士隐"],
    "甄宝玉": ["甄宝玉"], "蒋玉菡": ["蒋玉菡","琪官"], "小红": ["小红","红玉","林红玉"],
    "贾芸": ["贾芸","芸哥","芸儿"], "倪二": ["倪二","醉金刚"],
    "夏金桂": ["夏金桂","金桂"], "宝蟾": ["宝蟾"], "五儿": ["五儿","柳五儿"],
    "贾蔷": ["贾蔷"], "贾瑞": ["贾瑞","天祥"], "北静王": ["北静王","水溶"],
    "忠顺王": ["忠顺王"], "周瑞家的": ["周瑞家的"], "林之孝": ["林之孝"],
}
PUNCTS = list("。，、；：？！“”‘’…—《》（）()")

def mtld(tokens, thr=0.72):
    if len(tokens) < 50: return float("nan")
    def one(seq):
        factors, types, n = 0, set(), 0
        for t in seq:
            types.add(t); n += 1
            if len(types)/n <= thr:
                factors += 1; types, n = set(), 0
        if n > 0:
            factors += (1 - len(types)/n) / (1 - thr)
        return len(seq)/factors if factors else float("nan")
    return (one(tokens) + one(tokens[::-1])) / 2

def hdd(tokens, draws=50, size=42, seed=7):
    if len(tokens) < size: return float("nan")
    rng = np.random.default_rng(seed)
    freq = Counter(tokens)
    N = len(tokens)
    vals = []
    for _ in range(draws):
        idx = rng.choice(N, size, replace=False)
        samp = Counter(tokens[i] for i in idx)
        p = 0.0
        for t, k in samp.items():
            K = freq[t]
            # 超几何：42抽中至少1个该词的概率
            p += (1 - math.comb(N-K, size)/math.comb(N, size)) / size
        vals.append(p)
    return float(np.mean(vals))

def yule_k(tokens):
    N = len(tokens)
    if N == 0: return float("nan")
    spectrum = Counter(Counter(tokens).values())
    s = sum(i*i*vi for i, vi in spectrum.items())
    return 1e4 * (s - N) / (N*N)

def richness(tokens):
    N = len(tokens); V = len(set(tokens))
    if N == 0: return {}
    freq = Counter(tokens)
    hap = sum(1 for v in freq.values() if v == 1)
    dis = sum(1 for v in freq.values() if v == 2)
    return dict(
        TTR=V/N, RTTR=V/math.sqrt(N), LogTTR=math.log(V)/math.log(N),
        Maas=(math.log(N)-math.log(V))/math.log(N)**2,
        MTLD=mtld(tokens), HDD=hdd(tokens),
        HapaxPct=hap/N, DisPct=dis/N, YuleK=yule_k(tokens),
        SimpsonD=sum(v*(v-1) for v in freq.values())/(N*(N-1)),
    )

VERSE_CLAUSE = re.compile(r"^[一-鿿]{5}$|^[一-鿿]{7}$")
def verse_stats(text):
    """诗句判定（与排版换行无关）：一个句子由≥2个5言或7言分句构成即视为韵文。
    返回 (韵文句数, 总句数, 韵文字数占比)。近似指标，曲词长短句不计。"""
    sents = sentences(text)
    v_n, v_chars, tot_chars = 0, 0, 0
    for s in sents:
        clauses = [c for c in re.split(r"[，。！？；：、“”]", s) if c]
        h = len(han_only(s))
        tot_chars += h
        if len(clauses) >= 2 and all(VERSE_CLAUSE.match(c) for c in clauses):
            v_n += 1; v_chars += h
    return v_n, len(sents), v_chars / tot_chars if tot_chars else 0

def extract(text):
    han = han_only(text)
    n = len(han)
    sents = sentences(text)
    slens = [len(han_only(s)) for s in sents]
    slens = [x for x in slens if x > 0]
    dlg = dialogues(text)
    dlg_han = sum(len(han_only(d)) for d in dlg)
    dlg_sents = [len(han_only(s)) for d in dlg for s in sentences(d)]
    dlg_sents = [x for x in dlg_sents if x > 0]
    narr = re.sub(r"“[^”]*”", "", text, flags=re.S)
    narr_sents = [len(han_only(s)) for s in sentences(narr)]
    narr_sents = [x for x in narr_sents if x > 0]
    words = [w for w in jieba.lcut(text) if re.fullmatch(r"[一-鿿]+", w)]
    cc = Counter(han)
    f = {}
    f["n_chars"] = n
    f["n_sentences"] = len(slens)
    f["sent_mean"] = float(np.mean(slens)) if slens else 0
    f["sent_sd"] = float(np.std(slens)) if slens else 0
    f["sent_median"] = float(np.median(slens)) if slens else 0
    f["sent_skew"] = float(pd.Series(slens).skew()) if len(slens) > 2 else 0
    f["sent_p90"] = float(np.percentile(slens, 90)) if slens else 0
    f["short_sent_pct"] = sum(1 for x in slens if x <= 5)/len(slens) if slens else 0
    f["long_sent_pct"] = sum(1 for x in slens if x >= 30)/len(slens) if slens else 0
    f["dlg_char_pct"] = dlg_han/n if n else 0
    f["n_turns"] = len(dlg)
    f["turn_mean"] = dlg_han/len(dlg) if dlg else 0
    f["dlg_sent_mean"] = float(np.mean(dlg_sents)) if dlg_sents else 0
    f["narr_sent_mean"] = float(np.mean(narr_sents)) if narr_sents else 0
    f["n_paragraphs"] = len([p for p in text.split("\n") if han_only(p)])
    # 标点（每千字）
    for p in PUNCTS:
        f["punct_"+p] = text.count(p)/n*1000
    # 虚字（每千字）
    for w in FUNC_CHARS:
        f["fc_"+w] = cc.get(w, 0)/n*1000
    for w in FUNC_WORDS:
        f["fw_"+w] = text.count(w)/n*1000
    for w in SAY_WORDS:
        f["say_"+w] = text.count(w)/n*1000
    f["say_total"] = sum(text.count(w) for w in SAY_WORDS)/n*1000
    f["dao_total"] = (text.count("道") - text.count("知道") - text.count("道理")
                      - text.count("道德") - text.count("道路"))/n*1000
    # 词汇丰富度（词级/字级）
    for k, v in richness(words).items(): f["w_"+k] = v
    for k, v in richness(list(han)).items(): f["c_"+k] = v
    f["n_words"] = len(words)
    f["word_len_mean"] = float(np.mean([len(w) for w in words])) if words else 0
    # 儿化、叠词、称数
    f["er_pct"] = cc.get("儿", 0)/n*1000
    redup = re.findall(r"([一-鿿])\1", han)
    f["redup_pct"] = len(redup)/n*1000
    f["women_pct"] = (text.count("咱们")+text.count("我们"))/n*1000
    f["zanmen_ratio"] = text.count("咱们")/max(1, text.count("咱们")+text.count("我们"))
    vl, tl, vc = verse_stats(text)
    f["verse_sent_pct"] = vl/tl if tl else 0
    f["verse_char_pct"] = vc
    return f, words, cc

def main():
    chapters = load_chapters()
    rows, word_freqs, char_counts = [], {}, []
    probe_rows = []
    for c in chapters:
        f, words, cc = extract(c["text"])
        f.update(id=c["id"], group=c["group"], chapter=c["chapter"],
                 bupei=c["bupei"], missing_chars=c["missing_chars"])
        rows.append(f)
        word_freqs[c["id"]] = Counter(words)
        char_counts.append(cc)
        pr = dict(id=c["id"], group=c["group"], chapter=c["chapter"])
        for name, lst in [("zhi", ZHI_WORDS), ("cheng", CHENG_WORDS),
                          ("modern", MODERN_WORDS), ("fubi", FUBI_WORDS)]:
            for w in lst:
                pr[f"{name}_{w}"] = c["text"].count(w)
        for pname, aliases in PERSONS.items():
            pr["person_"+pname] = sum(c["text"].count(a) for a in aliases)
        probe_rows.append(pr)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(RESULTS, "features.csv"), index=False, encoding="utf-8-sig")
    pd.DataFrame(probe_rows).to_csv(os.path.join(RESULTS, "probes.csv"), index=False, encoding="utf-8-sig")
    save_json({k: dict(v) for k, v in word_freqs.items()}, "word_freq.json")
    # 字级 n-gram 矩阵
    ids = [c["id"] for c in chapters]
    texts = [han_only(c["text"]) for c in chapters]
    mats = {}
    for ng in (1, 2, 3):
        vocab = Counter()
        for t in texts:
            vocab.update(t[i:i+ng] for i in range(len(t)-ng+1))
        keys = [k for k, v in vocab.most_common()]
        M = np.zeros((len(texts), len(keys)), dtype=np.int32)
        kidx = {k: i for i, k in enumerate(keys)}
        for r, t in enumerate(texts):
            for i in range(len(t)-ng+1):
                M[r, kidx[t[i:i+ng]]] += 1
        mats[f"ng{ng}"] = M
        mats[f"ng{ng}_keys"] = np.array(keys)
    mats["ids"] = np.array(ids)
    np.savez_compressed(os.path.join(RESULTS, "char_ngrams.npz"), **mats)
    print("features:", df.shape, " probes:", len(probe_rows))
    print(df.groupby("group")[["n_chars","sent_mean","dlg_char_pct","w_MTLD","c_MTLD","w_HDD","er_pct","zanmen_ratio"]].mean().round(3))

if __name__ == "__main__":
    main()