"""Rebuild the engineering portfolio from public GitHub data and original SVG art."""
import argparse
import datetime as dt
import html
import json
import os
from pathlib import Path
import shutil
import sys
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "studio" / "art"
OUT = ROOT / "assets" / "studio"
DOCS = ROOT / "docs"
CACHE = DOCS / "data.json"
USER = "pranav-deokar"
TOKEN = os.environ.get("GH_TOKEN", "")
API = "https://api.github.com"
INK, PAPER, RED, OLIVE, MUTED, RULE = "#f3efe7", "#060708", "#d4a43a", "#8499ad", "#a9b0b7", "#293b4d"
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
SELECTED = ["Agentic-AI-Finance-Advisory-Agent", "plant-disease-ai",
            "food-delivery-analytics_Data_Engineering", "Celebal_CLE"]

def request(path, body=None):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "pranav-profile-studio")
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    if body:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)

def calendar(value):
    return {"total": value["totalContributions"],
            "days": [[d["date"], d["contributionCount"]]
                     for w in value["weeks"] for d in w["contributionDays"]]}

def fetch(old):
    profile = request("/users/" + USER)
    all_repos = []
    for page in range(1, 11):
        batch = request(f"/users/{USER}/repos?per_page=100&page={page}&type=owner")
        all_repos.extend(batch)
        if len(batch) < 100:
            break
    repos = [r for r in all_repos if not r.get("private") and not r.get("fork")
             and r["name"].lower() != USER and "nexus" not in r["name"].lower()]
    langs = {}
    lang_ok = True
    for r in repos:
        try:
            for name, count in request(f"/repos/{USER}/{r['name']}/languages").items():
                langs[name] = langs.get(name, 0) + count
        except Exception as exc:
            lang_ok = False
            print("Language refresh incomplete:", type(exc).__name__, file=sys.stderr)
    recent = []
    for name in SELECTED:
        try:
            for c in request(f"/repos/{USER}/{name}/commits?per_page=3&author={USER}"):
                recent.append({"repo": name, "sha": c["sha"][:7],
                               "message": c["commit"]["message"].splitlines()[0][:110],
                               "date": c["commit"]["author"]["date"]})
        except Exception as exc:
            print("Commit refresh skipped:", name, type(exc).__name__, file=sys.stderr)
            recent.extend(c for c in old.get("recent", []) if c["repo"] == name)
    now = dt.datetime.now(dt.timezone.utc)
    result = {"updated": now.strftime("%Y-%m-%d %H:%M UTC"),
              "public_repos": profile["public_repos"],
              "followers": profile["followers"],
              "stars": sum(r["stargazers_count"] for r in repos),
              "languages": langs if lang_ok else old.get("languages", {}),
              "recent": sorted(recent, key=lambda c: c["date"], reverse=True)[:9],
              "calendars": old.get("calendars", {}), "calendar": old.get("calendar"),
              "calendar_updated": old.get("calendar_updated")}
    if TOKEN:
        fields = "contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}"
        first = int(profile["created_at"][:4])
        queries = ["rolling:contributionsCollection{" + fields + "}"]
        for y in range(first, now.year + 1):
            end = now.strftime("%Y-%m-%dT%H:%M:%SZ") if y == now.year else f"{y}-12-31T23:59:59Z"
            queries.append(f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{end}")' + "{" + fields + "}")
        try:
            query = "query($login:String!){user(login:$login){" + " ".join(queries) + "}}"
            answer = request("/graphql", {"query": query, "variables": {"login": USER}})
            if answer.get("errors"):
                raise ValueError("GraphQL returned errors")
            values = answer["data"]["user"]
            result["calendar"] = calendar(values["rolling"]["contributionCalendar"])
            result["calendars"] = {k[1:]: calendar(v["contributionCalendar"])
                                   for k, v in values.items() if k != "rolling"}
            result["calendar_updated"] = result["updated"]
        except Exception as exc:
            print("Calendar not refreshed; using available cache:", type(exc).__name__, file=sys.stderr)
    return result

def esc(s):
    return html.escape(str(s), quote=True)

def txt(x, y, value, size=14, color=INK, family="Arial", weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-family="{family}" font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'

def line(x,y,x2,y2):
    return f'<path d="M{x} {y}L{x2} {y2}" stroke="{RULE}" fill="none"/>'

def svg(h, title, content):
    return (f'<svg xmlns="{NS}" width="1000" height="{h}" viewBox="0 0 1000 {h}" role="img" aria-label="{esc(title)}">'
            f'<title>{esc(title)}</title><rect width="1000" height="{h}" fill="{PAPER}"/>{content}</svg>')

def signals(data):
    b = '<style>@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}.bar{transform-box:fill-box;transform-origin:left;animation:grow 1s cubic-bezier(.2,.7,.3,1) both}@media(prefers-reduced-motion:reduce){.bar{animation:none!important}}</style>'+txt(42,34,"06 / LIVE RECORD",12,RED,"monospace") + line(42,48,958,48)
    b += txt(42,103,"Development journal.",46,INK,"Georgia,serif")
    b += txt(42,132,"Public GitHub activity / selected-project commits / byte-weighted language mix",15,MUTED)
    b += line(42,148,958,148)
    for i,(k,label) in enumerate([("public_repos","Public repositories"),("stars","Stars · original repos"),("followers","Followers")]):
        x=42+i*152
        value=data.get(k)
        b+=txt(x,200,"—" if value is None else value,38,RED,"Georgia,serif")
        b+=txt(x,223,label,12,MUTED)
    for i,c in enumerate(data.get("recent",[])[:4]):
        y=177+i*36
        b+=txt(520,y,c["sha"],12,RED,"monospace")
        name=c["repo"]
        b+=txt(594,y,name[:28]+("…" if len(name)>28 else ""),13,INK,weight=600)
        b+=txt(958,y,c["date"][:10],11,MUTED,"monospace",anchor="end")
        b+=txt(594,y+15,c["message"][:43]+("…" if len(c["message"])>43 else ""),11,MUTED)
    langs=sorted(data.get("languages",{}).items(),key=lambda kv:kv[1],reverse=True)[:5]
    total=sum(data.get("languages",{}).values()) or 1
    for i,(name,n) in enumerate(langs):
        y=253+i*22
        b+=txt(42,y,name,12,INK)
        b+=f'<rect x="145" y="{y-10}" width="235" height="8" fill="{RULE}"/><rect x="145" y="{y-10}" width="{235*n/total:.1f}" height="8" fill="{OLIVE}" rx="3" class="bar" style="animation-delay:{.2+i*.13:.2f}s"/>'
        b+=txt(392,y,f"{100*n/total:.1f}%",11,MUTED)
    b+=line(42,376,958,376)+txt(42,399,"SNAPSHOT  "+data.get("updated","unavailable"),11,MUTED,"monospace")
    return svg(415,"Public GitHub activity snapshot",b)

def heatmap(cal, label, stamp):
    if not cal:
        return svg(124,"Contribution calendar unavailable",txt(42,30,"CONTRIBUTION HISTORY",12,RED,"monospace")+txt(42,73,"Awaiting a successful API refresh.",29,INK,"Georgia,serif")+txt(42,99,"No contribution counts are estimated.",15,MUTED))
    days=sorted(cal["days"])
    first=dt.date.fromisoformat(days[0][0]) if days else dt.date.today()
    first-=dt.timedelta(days=(first.weekday()+1)%7)
    values=sorted(n for _,n in days if n>0)
    thresholds=[values[int((len(values)-1)*q)] for q in (.25,.5,.75)] if values else [1,2,3]
    colors=["#131d29","#293b4d","#79632f","#b28d38", "#d4a43a"]
    b="<style>@keyframes cell{from{opacity:0;transform:scale(.15)}to{opacity:1;transform:scale(1)}}.cell{transform-box:fill-box;transform-origin:center;animation:cell .52s cubic-bezier(.2,.8,.25,1) both}@keyframes shine{0%,14%{opacity:0;transform:translateX(0)}22%{opacity:.55}64%{opacity:.55}76%,100%{opacity:0;transform:translateX(700px)}}.shine{animation:shine 10s ease-in-out infinite}@media(prefers-reduced-motion:reduce){.cell,.shine{animation:none!important}.shine{display:none}}</style>"+txt(42,33,"CONTRIBUTIONS / "+label,12,RED,"monospace")+txt(42,84,f"{cal['total']:,}",42,INK,"Georgia,serif")+txt(42,106,"contributions",14,MUTED)
    for i,name in [(1,"Mon"),(3,"Wed"),(5,"Fri")]:
        b+=txt(220,62+i*16,name,10,MUTED)
    for d,n in days:
        off=(dt.date.fromisoformat(d)-first).days
        x=252+(off//7)*13.0;y=52+(off%7)*16
        level=0 if not n else 1+sum(n>t for t in thresholds)
        b+=f'<rect x="{x:.1f}" y="{y}" width="10" height="13" rx="2" class="cell" style="animation-delay:{(off//7)*.035+(off%7)*.025:.2f}s" fill="{colors[level]}"><title>{esc(d)}: {n}</title></rect>'
    b+='<defs><linearGradient id="light"><stop stop-color="#f0c35a" stop-opacity="0"/><stop offset=".5" stop-color="#f0c35a" stop-opacity=".2"/><stop offset="1" stop-color="#f0c35a" stop-opacity="0"/></linearGradient><clipPath id="chart"><rect x="252" y="52" width="700" height="109"/></clipPath></defs><g clip-path="url(#chart)"><rect class="shine" x="190" y="52" width="70" height="109" fill="url(#light)"/></g>'
    b+=txt(42,188,"GITHUB GRAPHQL / "+(stamp or "cached"),11,MUTED,"monospace")
    return svg(207,"GitHub contribution calendar "+label,b)


def terminal(data):
    rows=[]
    for i,c in enumerate(data.get("recent",[])[:5]):
        name=c["repo"]
        msg=c["message"]
        rows.append((c["sha"],name[:30]+("…" if len(name)>30 else ""),msg[:43]+("…" if len(msg)>43 else ""),c["date"][:10]))
    css='<style>@keyframes reveal{0%,4%{transform:scaleX(0)}18%,91%{transform:scaleX(1)}100%{transform:scaleX(0)}}.typing{transform-box:fill-box;transform-origin:left;animation:reveal 14s steps(34,end) infinite}@keyframes blink{50%{opacity:0}}.cursor{animation:blink 1s steps(1) infinite}@media(prefers-reduced-motion:reduce){.typing,.cursor{animation:none!important}.cursor{display:none}}</style>'
    b=css+f'<rect x="25" y="18" width="950" height="302" rx="5" fill="#0b111a" stroke="{RULE}"/>'
    for i,c in enumerate(["#a65539","#d4a43a","#639c9f"]):
        b+=f'<circle cx="{43+i*15}" cy="35" r="4" fill="{c}"/>'
    b+=txt(104,39,"pranav-deokar / selected-project journal",12,MUTED,"monospace")
    b+=txt(955,39,data.get("updated","unavailable"),10,MUTED,"monospace",anchor="end")
    b+=line(25,53,975,53)
    b+=txt(42,82,"$ whoami",13,RED,"monospace")+txt(42,103,"Pranav Deokar | Applied AI / software / analytics",13,INK,"monospace")
    b+=txt(42,130,"$ git log --author=pranav-deokar",13,RED,"monospace")
    for i,(sha,name,msg,date) in enumerate(rows):
        y=156+i*25
        content=txt(42,y,sha,12,RED,"monospace")+txt(135,y,name,11,INK,"monospace")+txt(467,y,msg,11,MUTED,"monospace")+txt(955,y,date,10,MUTED,"monospace",anchor="end")
        b+=f'<g class="typing" style="animation-delay:{i*.48:.2f}s">{content}</g>'
    b+=txt(42,298,"$ ",13,RED,"monospace")+f'<rect class="cursor" x="61" y="286" width="7" height="14" fill="{RED}"/>'
    b+=txt(955,298,"SELECTED PUBLIC REPOSITORIES",10,MUTED,"monospace",anchor="end")
    return svg(338,"Selected public development log",b)



def cityscape(cal, stamp):
    """Animated isometric contribution terrain; one column per actual calendar day."""
    import math
    if not cal or not cal.get("days"):
        return svg(130,"Contribution landscape unavailable",txt(42,58,"Contribution data unavailable",28,INK))
    days=sorted(cal["days"])
    first=dt.date.fromisoformat(days[0][0])
    first-=dt.timedelta(days=(first.weekday()+1)%7)
    max_count=max((n for _,n in days),default=1) or 1
    grid=[]
    for date,count in days:
        offset=(dt.date.fromisoformat(date)-first).days
        grid.append((offset//7,offset%7,date,count))
    style='<style>@keyframes emerge{from{opacity:0;transform:scaleY(.08)}to{opacity:1;transform:scaleY(1)}}.tower{transform-box:fill-box;transform-origin:bottom;animation:emerge 1s cubic-bezier(.18,.76,.3,1) both}@media(prefers-reduced-motion:reduce){.tower{animation:none!important}}</style>'
    b=style+txt(42,34,"CONTRIBUTION LANDSCAPE / 365 DAYS",12,RED,"monospace")
    b+=txt(42,84,"Every day leaves a mark.",37,INK,"Lato",900)
    b+=txt(42,114,f"{cal['total']:,} contributions  ·  height = square-root scaled daily count",14,MUTED)
    b+=line(42,130,958,130)
    for w,d,date,count in sorted(grid,key=lambda a:(a[0]+a[1],a[1])):
        x=118+w*14+d*9
        y=304+w*.55-d*8
        h=3 if count==0 else 8+105*math.sqrt(count/max_count)
        top="#182532" if count==0 else ("#D4A43A" if count/max_count>.65 else "#8499AD" if count/max_count>.25 else "#34495C")
        side="#0F1A24" if count==0 else "#132735"
        b+=f'<g class="tower" style="animation-delay:{w*.026+d*.035:.2f}s"><title>{esc(date)}: {count}</title><path d="M{x:.1f} {y-h:.1f}l9 -4 12 4 -9 4Z" fill="{top}" stroke="#293B4D" stroke-width=".5"/><path d="M{x:.1f} {y-h:.1f}v{h:.1f}l12 4v-{h:.1f}Z" fill="{side}" stroke="#293B4D" stroke-width=".5"/><path d="M{x+12:.1f} {y-h+4:.1f}v{h:.1f}l9 -4v-{h:.1f}Z" fill="{top}" fill-opacity=".52" stroke="#293B4D" stroke-width=".5"/></g>'
    b+=line(42,350,958,350)+txt(42,373,"REAL GITHUB GRAPHQL DATA / "+(stamp or "cached"),10,MUTED,"monospace")
    b+=txt(958,373,"DARK = ZERO / GOLD = HIGH ACTIVITY",10,RED,"monospace",anchor="end")
    return svg(392,"Isometric GitHub contribution landscape",b)


def outline(source):
    """Shape text using HarfBuzz; emit self-contained vector glyphs. Retain text if fonts unavailable."""
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    fonts={}
    root=ET.fromstring(source)
    tag=lambda s: "{"+NS+"}"+s
    fontdir=Path("/usr/share/fonts/truetype/dejavu")
    def get_font(family,weight,italic):
        name="DejaVuSerif" if ("Georgia" in family or "Serif" in family) else "DejaVuSansMono" if "mono" in family else "DejaVuSans"
        suffix="-BoldItalic" if "Serif" in name and weight>=600 and italic else "-Italic" if "Serif" in name and italic else "-Bold" if weight>=600 else ""
        p=fontdir/(name+suffix+".ttf")
        if "Lato" in family:
            p=Path("/usr/share/fonts/truetype/lato")/("Lato-Black.ttf" if weight>=800 else "Lato-Bold.ttf" if weight>=600 else "Lato-Regular.ttf")
        elif "Liberation Serif" in family:
            p=Path("/usr/share/fonts/truetype/liberation2")/("LiberationSerif-Italic.ttf" if italic else "LiberationSerif-Regular.ttf")
        if not p.exists():
            p=fontdir/(name+".ttf")
        if p not in fonts:
            raw=p.read_bytes(); face=hb.Face(raw); font=hb.Font(face); hb.ot_font_set_funcs(font)
            tt=TTFont(p); fonts[p]=(font,face.upem,tt.getGlyphSet(),tt.getGlyphOrder())
        return fonts[p]
    for parent in list(root.iter()):
        for idx,el in enumerate(list(parent)):
            if el.tag!=tag("text") or not el.text or len(el):
                continue
            a=el.attrib; s=el.text
            family=a.get("font-family","Arial")
            font,upem,glyphset,order=get_font(family,int(a.get("font-weight","400")),a.get("font-style")=="italic")
            size=float(a.get("font-size",16)); scale=size/upem
            # Keep typographic fit within each original text's allocated width; SVG anchors preserved.
            track=float(a.get("letter-spacing",0)); buf=hb.Buffer()
            buf.add_str(s);buf.guess_segment_properties();hb.shape(font,buf)
            pairs=list(zip(buf.glyph_infos,buf.glyph_positions))
            width=sum(p.x_advance*scale+track for _,p in pairs)-(track if pairs else 0)
            x=float(a.get("x",0));y=float(a.get("y",0))
            if a.get("text-anchor")=="middle": x-=width/2
            elif a.get("text-anchor")=="end": x-=width
            commands=[]
            for info,pos in pairs:
                pen=SVGPathPen(glyphset,ntos=lambda n:f"{n:.2f}".rstrip("0").rstrip("."))
                glyphset[order[info.codepoint]].draw(TransformPen(pen,(scale,0,0,-scale,x+pos.x_offset*scale,y-pos.y_offset*scale)))
                commands.append(pen.getCommands());x+=pos.x_advance*scale+track
            attrs={k:v for k,v in a.items() if k in ("fill","opacity","class","style","transform")}
            attrs["d"]=" ".join(commands);attrs["aria-label"]=s
            parent.remove(el);parent.insert(idx,ET.Element(tag("path"),attrs))
    return ET.tostring(root,encoding="unicode")

def write_svg(name, text, vectorize):
    ET.fromstring(text)
    if vectorize:
        text=outline(text)
    ET.fromstring(text)
    (OUT/name).write_text(text,encoding="utf-8")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--offline",action="store_true")
    parser.add_argument("--no-outline",action="store_true")
    args=parser.parse_args()
    old=json.loads(CACHE.read_text(encoding="utf-8"))
    data=old
    if not args.offline:
        try: data=fetch(old)
        except Exception as exc: print("Public data refresh failed; keeping last snapshot:",type(exc).__name__,file=sys.stderr)
    OUT.mkdir(parents=True,exist_ok=True)
    CACHE.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for path in sorted(ART.glob("*.svg")):
        write_svg(path.name,path.read_text(encoding="utf-8"),not args.no_outline)
    write_svg("signal.svg",signals(data),not args.no_outline)
    write_svg("terminal.svg",terminal(data),not args.no_outline)
    write_svg("calendar.svg",heatmap(data.get("calendar"),"LAST 12 MONTHS",data.get("calendar_updated")),not args.no_outline)
    write_svg("cityscape.svg",cityscape(data.get("calendar"),data.get("calendar_updated")),not args.no_outline)
    sections=[]
    for year,c in sorted(data.get("calendars",{}).items(),reverse=True):
        if not c.get("total"): continue
        write_svg(f"calendar-{year}.svg",heatmap(c,year,data.get("calendar_updated")),not args.no_outline)
        sections.append(f'<details><summary><b>{year}</b> · {c["total"]:,} contributions</summary><img src="assets/studio/calendar-{year}.svg" width="100%" alt="Contribution calendar for {year}"/></details>')
    template=(ROOT/"studio"/"README.template.md").read_text(encoding="utf-8")
    (ROOT/"README.md").write_text(template.replace("<!-- YEARLY_CALENDARS -->","\n\n".join(sections)),encoding="utf-8")
    print("Rebuilt artwork, public data snapshot and profile README.")

if __name__=="__main__":
    main()
