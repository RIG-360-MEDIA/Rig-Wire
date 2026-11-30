import json, re, glob, os
f = sorted(glob.glob("/app/scripts/bradcast/output/*.json"))[-1]
d = json.load(open(f))
b = d["blocks"]
wc = lambda s: len(s.split())
spoken = []
print("file:", os.path.basename(f))
for k in ["b2_signature", "b3_lead_headline", "b4_headlines", "b5_lead_story"]:
    print("%-18s %4dw" % (k, wc(b[k]))); spoken.append(b[k])
for s in b["b6_stories"]:
    print("  story%-2d         %4dw" % (s["story_num"], wc(s["body"]))); spoken.append(s["body"])
print("%-18s %4dw" % ("b7_signoff", wc(b["b7_signoff"]))); spoken.append(b["b7_signoff"])
allt = "\n".join(spoken)
total = sum(wc(x) for x in spoken)
print("TOTAL words:", total, " est @150wpm:", round(total / 150.0, 1), "min")
print("<think> present:", "<think>" in allt.lower())
ents = re.findall(r"&#?[a-z0-9]+;", allt)
print("HTML entities (&#...):", len(ents), ents[:8])
print("non-ascii spoken chars:", sorted(set(c for c in allt if ord(c) > 127))[:20])
