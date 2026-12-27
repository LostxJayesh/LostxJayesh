"""Render profile graphics from GitHub's contribution calendar (no external image API)."""
import collections
import datetime as dt
import json
import os
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

query = """query($login:String!){user(login:$login){
  contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}
  followers{totalCount}
  repositories(first:100,privacy:PUBLIC,ownerAffiliations:OWNER,isFork:false,orderBy:{field:UPDATED_AT,direction:DESC}){
    totalCount nodes{primaryLanguage{name} stargazerCount}
  }
}}"""
req=urllib.request.Request("https://api.github.com/graphql",
    data=json.dumps({"query":query,"variables":{"login":os.environ["GITHUB_REPOSITORY_OWNER"]}}).encode(),
    headers={"Authorization":"Bearer "+os.environ["GH_TOKEN"],"Content-Type":"application/json","User-Agent":"spider-profile"})
with urllib.request.urlopen(req,timeout=40) as res:
    data=json.load(res)
if data.get("errors"):
    raise RuntimeError("GitHub GraphQL errors: "+str(data["errors"]))
u=data["data"]["user"]
cal=u["contributionsCollection"]["contributionCalendar"]
weeks=cal["weeks"]
days=sorted([d for w in weeks for d in w["contributionDays"] if d["date"]<=dt.date.today().isoformat()],key=lambda d:d["date"])
counts=[d["contributionCount"] for d in days]
longest=run=0
for count in counts:
    run=run+1 if count else 0
    longest=max(longest,run)
current=0
end=counts[:-1] if counts and counts[-1]==0 and days[-1]["date"]==dt.date.today().isoformat() else counts
for count in reversed(end):
    if not count: break
    current+=1
recent=days[-30:]
nodes=u["repositories"]["nodes"]
langs=collections.Counter(n["primaryLanguage"]["name"] for n in nodes if n["primaryLanguage"])
height=770
e=[f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" viewBox="0 0 960 {height}">',
   '<rect width="960" height="770" rx="18" fill="#080b16"/>']
def rect(x,y,w,h,fill,stroke="none",rx=8):
    e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}"/>')
def text(x,y,value,size=16,fill="#e2e8f0",weight="normal",anchor="start"):
    e.append(f'<text x="{x}" y="{y}" fill="{fill}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')
text(30,39,"SPIDER-SENSE  /  GITHUB ANALYTICS",20,"#f87171","bold")
for i,(val,label) in enumerate([(cal["totalContributions"],"Yearly contributions"),(current,"Current streak · days"),(longest,"Longest streak · days"),(u["repositories"]["totalCount"],"Public original repos")]):
    x=30+i*229
    rect(x,58,213,100,"#111827","#374151")
    text(x+106,105,val,32,"#f87171" if i==1 else "#f8fafc","bold","middle")
    text(x+106,135,label,14,"#cbd5e1","normal","middle")
text(30,190,"Daily activity · last 30 days",20,"#f8fafc","bold")
rect(30,207,900,195,"#111827","#374151")
max_count=max([d["contributionCount"] for d in recent]+[1])
xs=[80+i*820/max(1,len(recent)-1) for i in range(len(recent))]
ys=[363-d["contributionCount"]*125/max_count for d in recent]
for k in range(3):
    y=363-k*62.5
    e.append(f'<path d="M80 {y} H900" stroke="#334155" stroke-dasharray="4 4"/>')
    text(65,y+5,round(max_count*k/2,1),12,"#94a3b8",anchor="end")
if xs:
    points=" ".join(f"{x:.1f},{y:.1f}" for x,y in zip(xs,ys))
    e.append(f'<polygon points="{xs[0]},363 {points} {xs[-1]},363" fill="#ef4444" opacity=".13"/>')
    e.append(f'<polyline points="{points}" stroke="#f87171" stroke-width="3" fill="none" stroke-linejoin="round"/>')
    for j in sorted(set([0,len(recent)//2,len(recent)-1])):
        text(xs[j],388,recent[j]["date"][5:],12,"#cbd5e1",anchor="middle")
text(30,437,"Contribution calendar · past year",20,"#f8fafc","bold")
rect(30,452,900,143,"#111827","#374151")
palette={"NONE":"#263246","FIRST_QUARTILE":"#7f1d1d","SECOND_QUARTILE":"#b91c1c","THIRD_QUARTILE":"#ef4444","FOURTH_QUARTILE":"#fca5a5"}
for i,w in enumerate(weeks):
    for d in w["contributionDays"]:
        if d["date"]>dt.date.today().isoformat():continue
        x=57+i*15.8
        y=469+d["weekday"]*14
        rect(x,y,12,12,palette.get(d["contributionLevel"],"#263246"),rx=2)
text(57,582,"Less",12,"#cbd5e1")
for i,c in enumerate(palette.values()):rect(92+i*15,572,11,11,c,rx=2)
text(172,582,"More",12,"#cbd5e1")
text(30,628,"Primary languages · latest public original repositories",20,"#f8fafc","bold")
total=sum(langs.values())
colors=["#ef4444","#3b82f6","#f87171","#60a5fa","#a78bfa","#94a3b8"]
items=langs.most_common(5)
if len(langs)>5:items.append(("Other",total-sum(n for _,n in items)))
if total:
    x=30
    for i,(name,num) in enumerate(items):
        w=900*num/total
        rect(x,644,w,16,colors[i],rx=0)
        x+=w
    for i,(name,num) in enumerate(items):
        x=30+(i%3)*305
        y=683+(i//3)*24
        rect(x,y-10,10,10,colors[i],rx=2)
        text(x+17,y,f"{name}: {num} repos",14)
else:
    text(30,665,"No primary languages reported.",15,"#cbd5e1")
text(30,739,f"Visible contribution data · {len(nodes)} repos sampled · refreshed {dt.date.today().isoformat()} UTC",13,"#94a3b8")
e.append("</svg>")
Path("assets/dashboard.svg").write_text("".join(e),encoding="utf-8")
