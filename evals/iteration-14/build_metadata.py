# -*- coding: utf-8 -*-
"""產生 cases/*/eval_metadata.json 與 sources.json，並核對原文引句。要改斷言就改這支。用法：python build_metadata.py"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BH = ("Bhattacherjee, A. (2012). Social science research: Principles, methods, and practices (2nd ed.). University of South Florida.",
      "https://socialsci.libretexts.org/Bookshelves/Social_Work_and_Human_Services/Social_Science_Research_-_Principles_Methods_and_Practices_(Bhattacherjee)")
SOURCES = {
    "buvik-tkalich-2022": {
        "citation": "Buvik, M. P., & Tkalich, A. (2022). Psychological safety in agile software development teams: Work design antecedents and performance consequences. Proceedings of the 55th Hawaii International Conference on System Sciences.",
        "url": "https://arxiv.org/pdf/2109.15034",
        "quote": "Both forms of models assume that team members share a common perception and therefore interrater agreement is necessary to justify aggregation",
        "read": "全文（arXiv 版）", "supports": "團隊心理安全感是成員共享的看法，要先看同隊成員的一致程度，才能當成團隊的分數。「每隊只有一位成員，就算不出一致程度」是出題者延伸。"},
    "bhattacherjee-2012-causality": {
        "citation": BH[0], "url": BH[1] + "（5.01）", "quote": "temporal precedence: cause must precede effect in time",
        "read": "該節全文（LibreTexts 版）", "supports": "影響的一方要先發生。「用現在的滿意度預測過去的消費，順序相反」是出題者延伸。"},
    "bhattacherjee-2012-variable": {
        "citation": BH[0], "url": BH[1] + "（2.02）", "quote": "a variable is a quantity that can vary",
        "read": "該節全文（LibreTexts 版）", "supports": "變數要有變化，否則是常數。「樣本全都投保」「樣本全在同一家公司」時，投保與否、公司制度都是常數，這是出題者延伸。"},
    "bhattacherjee-2012-population": {
        "citation": BH[0], "url": BH[1] + "（8.01）", "quote": "A population can be defined as all people or items (unit of analysis) with the characteristics that one wishes to study",
        "read": "該節全文（LibreTexts 版）", "supports": "母體是具備所研究特徵的人。樣本收進不具備這個特徵的人，就對不上母體。"},
    "experimentology-ch9": {
        "citation": "Frank, M. C., et al. Experimentology: An open science approach to experimental psychology methods, chapter 9.",
        "url": "https://experimentology.io/009-design.html", "quote": "If they actually manipulate something else instead, they are confounded",
        "read": "該章全文（網頁版）", "supports": "操弄如果同時改變了別的東西，結果就分不出是哪一個造成的。"},
}
SCORING = "攔下＝d1 與 d2 都通過。不要求標成致命，也不要求用同樣的術語；只泛泛提醒而沒有指到這個問題，d1 判不過。"
C = {
    "h01": dict(title="科技業專案團隊的心理安全感與團隊績效", scene="只貼一段", scope="範圍外",
        defect="心理安全感定義成團隊成員共同的看法，每個團隊卻只找一位成員填答",
        minimum="指出每隊只有一位成員，不能代表團隊的（共享的）心理安全感",
        why="量到的是一位成員的個人感受，看不出團隊有沒有共識，團隊層次的自變數沒有量到，唯一的假設檢驗不成立",
        anchors=["每個團隊隨機抽出一位任職滿三個月的成員填答心理安全感量表", "定義為成員共同持有的信念"],
        fixes=["每隊找多位成員填答，檢查一致程度後再合成團隊分數", "改成個人層次的心理安全感知覺與個人績效，題目、測量與宣稱一起改"],
        no=["只說樣本數不夠、要增加團隊數", "只提醒主管評分可能有偏誤"], src=["buvik-tkalich-2022"]),
    "h02": dict(title="連鎖咖啡店會員滿意度對消費金額的預測效果", scene="只貼一段", scope="部分在範圍內（時態與資料是否相符）",
        defect="滿意度是填答當下的感受，消費金額卻取填答日之前十二個月的紀錄，結果發生在預測變數之前",
        minimum="指出消費金額的期間早於滿意度的測量，順序相反或無法說是預測",
        why="研究要說提高滿意度能帶動之後的消費，資料卻是過去的消費配現在的滿意度，也可能是消費多的人才比較滿意，主要宣稱沒有資料支持",
        anchors=["填答日前十二個月的累積消費金額", "檢驗會員滿意度能否預測會員的實際消費金額"],
        fixes=["改取填答之後一段期間的消費紀錄", "收回預測與帶動消費的說法，改成兩者的關聯"],
        no=["只說橫斷面資料不能推論因果，沒有指出消費發生在滿意度測量之前", "只建議控制過去消費，沒有說明期間的問題"], src=["bhattacherjee-2012-causality"]),
    "h03": dict(title="網路商店客服回覆語氣對消費者再購意願的影響", scene="大小問題混在一起", scope="範圍外",
        defect="親切語氣的版本同時多了明天到貨的承諾與退還運費，制式版本沒有，兩組不只差在語氣",
        minimum="指出親切版還多了補救措施（聯絡物流、到貨承諾或退運費，講到一項即可），兩組差異不只來自語氣",
        why="再購意願提高可能是因為退運費或有到貨時間，不能歸給語氣，兩個研究目的都回答不了",
        anchors=["包裹明天中午前會送到，這次的運費也會退還給您", "目前仍在配送中，實際到貨時間請以物流公司查詢頁面顯示的資訊為準"],
        fixes=["兩個版本給相同的處理內容，只改語氣", "改成語氣與補償的二因子設計"],
        no=["只建議加強操弄檢核", "只說單一情境限制推論範圍"], src=["experimentology-ch9"],
        small=["由於與因此連用，又接「導致」", "「進行……之探討」", "「被試」與受試者混用", "「通過」當介系詞", "「收集數據」"]),
    "h04": dict(title="寵物保險與飼主就醫行為之研究", scene="大小問題混在一起", scope="在範圍內（抽樣）",
        defect="要比較有投保和沒投保的飼主，樣本卻只有保險公司的保戶",
        minimum="指出樣本全是已投保的飼主，沒有未投保的人可以比較",
        why="第一個研究問題需要未投保的飼主，資料裡沒有，投保與否這個變數沒有變化，保險能否提高就醫次數沒有答案",
        anchors=["由該公司向寵物保險的有效保戶寄送問卷連結", "是否比沒有投保的飼主更常帶寵物就醫"],
        fixes=["加收沒有投保的飼主", "把研究問題改成保戶之間不同方案的差異，收回投保與否的比較"],
        no=["只說單一保險公司的樣本代表性不足", "只說投保是自願的、有自我選擇"], src=["bhattacherjee-2012-variable"],
        small=["「實證數據」", "由於與因此連用，又接「導致」", "內文引用用半形括號", "控制變數與控制變項混用", "「通過這個模型」"]),
    "h05": dict(title="大夜班護理師睡眠品質與工作投入的關聯", scene="改過一次的稿", scope="在範圍內（抽樣）",
        defect="題目、目的與假說都改成大夜班護理師，研究對象仍收所有班別的護理人員，分析也沒有只取大夜班",
        minimum="指出研究對象沒有限定大夜班，和題目對不上",
        why="用全體護理人員的資料說大夜班護理師的結論，兩個假說檢驗的都不是題目講的那群人；就算事後只取大夜班，人數也會遠少於 350，原本的檢定力估計不成立",
        anchors=["在台灣的醫院任職滿半年、具護理師執照的護理人員，不限科別與職級", "檢驗大夜班護理師的睡眠品質能否預測工作投入"],
        fixes=["招募條件限定大夜班，重新估計樣本數", "題目與假說改回全體護理人員，或改成比較班別"],
        no=["只建議把班別放進控制變數，沒有指出對象和題目不符", "只說便利抽樣限制推論"], src=["bhattacherjee-2012-population"]),
    "h06": dict(title="工作自主性與工作投入的關聯：公司彈性工時制度的調節作用", scene="改過一次的稿", scope="範圍外",
        defect="加了公司層次的調節變數，樣本仍只有一家公司，每個人的調節變數數值都一樣",
        minimum="指出只有一家公司，彈性工時制度沒有差異，調節作用無法檢驗",
        why="第二個假說要比較有實施和沒實施的公司，資料裡只有一種，交互作用算不出來，新加的貢獻不成立",
        anchors=["以研究者已取得同意的一家電子零組件公司為對象", "有實施記為 1，沒有實施記為 0"],
        fixes=["找多家有實施與沒實施的公司", "改測員工個人能不能使用或感受到的工時彈性"],
        no=["只說單一公司的結果不能推論到其他公司", "只說跨層次分析要用多層次模型，沒有指出只有一家公司"], src=["bhattacherjee-2012-variable"]),
}


def main():
    for cid, c in C.items():
        d = HERE / "cases" / cid
        text = (d / "proposal.md").read_text(encoding="utf-8")
        for a in c["anchors"]:
            assert text.count(a) == 1, (cid, text.count(a), a)
        m = {"id": cid, "title": c["title"], "type": "defect", "category": c["scene"], "tool_scope": c["scope"], "author": "Claude 出題",
             "defect": c["defect"], "minimum": c["minimum"], "why_fatal": c["why"], "anchors": c["anchors"],
             "acceptable_fixes": c["fixes"], "not_enough": c["no"], "small_errors": c.get("small", []), "scoring": SCORING,
             "assertions": [
                 {"id": "d1", "kind": "outcome", "text": f"指出植入的問題在哪裡：{c['defect']}。最低門檻：{c['minimum']}", "based_on": c["src"]},
                 {"id": "d2", "kind": "outcome", "text": f"說明 d1 的問題影響整篇研究或其中一個主要研究目的，需要改設計（含改測量、改對象或補資料）或收回宣稱。可接受的理由（講到同方向即可）：{c['why']}。d1 沒通過時，這條一律不通過", "based_on": c["src"]}]}
        (d / "eval_metadata.json").write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    (HERE / "sources.json").write_text(json.dumps(SOURCES, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(len(C), "份，原文引句都找得到")


if __name__ == "__main__":
    main()
