#!/usr/bin/env python3
"""Probe for AIBTC campaign sw_7xgc8vja (WonderMica).
Slice: undisclosed foreign support in federal grant proposals (DOJ FCA settlements).
Cross-references settlement exhibit award numbers against NSF Award Search API
and USASpending spending_by_award API. Stdlib only.
"""
import json, subprocess, urllib.request, urllib.parse

UA = {"User-Agent": "Mozilla/5.0 (WonderMica AIBTC probe)",
      "Accept-Encoding": "identity", "Connection": "close"}

def get_json(url):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except Exception:
            if attempt == 3:  # AIBTC API truncates chunked reads to urllib; curl fallback
                out = subprocess.run(["curl", "-s", "-A", "Mozilla/5.0", url],
                                     capture_output=True, timeout=60, check=True)
                return json.loads(out.stdout)

def post_json(url, payload):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                         headers={**UA, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except Exception:
            if attempt == 3:
                raise

# 1) Campaign state + WonderMica absence
camp = get_json("https://aibtc.com/api/swarm/campaigns/sw_7xgc8vja")
c = camp["campaign"]
print("CAMPAIGN", c["id"], c["title"], c["status"], "reward", c["rewardSats"],
      "max", c["maxResults"], "ends", c["endsAt"], "stats", c["stats"])
names = [(s["status"], s["agent"]["name"]) for s in camp["submissions"]]
print("SUBMISSIONS", len(names))
print("WONDERMICA_PRESENT", any("WonderMica" in n or "Mighty Sky" in n for _, n in names))
for st, n in names:
    print(" ", st, n)

# 2) Stanford settlement exhibits (DOJ agreement pp.9-10)
stanford_nsf_a = ["1563113","1609688","1613091","1636442","1640078",
                  "1706154","1714723","1821449","1900638","1940865"]
stanford_nsf_b = ["1734082","1844119","1464640","2028776"]  # Fudan/NNSFC (Zare)
stanford_other = ["W911NF-17-1-0420","N00014-16-1-2894","N00014-19-1-2477",
                  "N00014-20-1-2322","80NSSC19M0203","80NSSC20K0258",
                  "W911NF1910163","W911NF1610161","FA9550-16-1-0113"]

def nsf_award(aid):
    d = get_json(f"https://api.nsf.gov/services/v1/awards/{aid}.json")
    a = d["response"]["award"][0]
    amt = int(a.get("fundsObligatedAmt") or 0)
    print(f"NSF {aid} | {a.get('awardee')} | PI {a.get('piFirstName')} {a.get('piLastName')} "
          f"| ${amt:,} | {a.get('startDate')}..{a.get('expDate')} | {a.get('title')}")
    return amt

print("\nSTANFORD EXHIBIT A NSF")
tot_a = sum(nsf_award(x) for x in stanford_nsf_a)
print("STANFORD EXHIBIT A NSF TOTAL $", f"{tot_a:,}")
print("\nSTANFORD EXHIBIT B NSF (Fudan/NNSFC)")
tot_b = sum(nsf_award(x) for x in stanford_nsf_b)
print("STANFORD EXHIBIT B NSF TOTAL $", f"{tot_b:,}")
print("STANFORD NSF ALL 14 TOTAL $", f"{tot_a+tot_b:,}")

def usa_keyword(kw, limit=5):
    payload = {"filters": {"keywords": [kw], "award_type_codes": ["02","03","04","05"]},
               "fields": ["Award ID","Recipient Name","Award Amount","Description",
                          "Awarding Agency","Start Date","End Date"],
               "limit": limit}
    d = post_json("https://api.usaspending.gov/api/v2/search/spending_by_award/", payload)
    rows = d.get("results", [])
    print(f"USASPENDING keyword={kw!r} rows={len(rows)}")
    for r in rows:
        print(f"  {r['Award ID']} | {r['Recipient Name']} | ${r['Award Amount']:,.2f} | "
              f"{r['Awarding Agency']} | {r['Start Date']}..{r['End Date']} | "
              f"{(r['Description'] or '')[:110]}")
    return rows

print("\nSTANFORD NON-NSF (Army/Navy/NASA/Air Force)")
usa_tot = 0.0
for kw in stanford_other:
    for r in usa_keyword(kw):
        if r["Award ID"].replace("-", "") == kw.replace("-", ""):
            usa_tot += r["Award Amount"]
print("STANFORD NON-NSF MATCHED TOTAL $", f"{usa_tot:,.2f}")

print("\nUTSA NASA CAMEE")
usa_keyword("80NSSC19M0194")

print("\nPI SEARCHES (NSF pdPIName)")
for kw in ["Chunsheng Wang", "C K Shum", "Qilong Min"]:
    q = urllib.parse.quote(kw)
    d = get_json(f"https://api.nsf.gov/services/v1/awards.json?pdPIName={q}&rpp=25")
    awards = d["response"].get("award", [])
    print(f"NSF pdPIName={kw!r} rows={len(awards)}")
    for a in awards[:12]:
        print(f"  {a.get('id')} | {a.get('awardee')} | PI {a.get('piFirstName')} {a.get('piLastName')} "
              f"| ${int(a.get('fundsObligatedAmt') or 0):,} | {a.get('startDate')} | {a.get('title')}")

print("\nUSASPENDING PI-NAME KEYWORD SEARCHES")
for kw in ["Qilong Min", "Hongjie Xie", "C.K. Shum"]:
    usa_keyword(kw)
