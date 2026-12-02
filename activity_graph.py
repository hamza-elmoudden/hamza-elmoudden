"""Generate a line chart SVG of daily contributions (last 31 days). Stdlib only."""
import json, os, sys, urllib.request
from datetime import date, timedelta

USER = os.environ.get("GH_USER", "hamza-elmoudden")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/activity-graph.svg"
DAYS = 31

def fetch():
    if os.environ.get("MOCK"):
        import random
        random.seed(3)
        return [random.randint(0, 14) for _ in range(DAYS)]
    start = date.today() - timedelta(days=DAYS - 1)
    q = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){contributionsCollection(from:$f,to:$t){
    contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    body = json.dumps({"query": q, "variables": {
        "u": USER, "f": f"{start}T00:00:00Z", "t": f"{date.today()}T23:59:59Z"}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body,
        {"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
    data = json.load(urllib.request.urlopen(req))
    days = {d["date"]: d["contributionCount"]
            for w in data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
            for d in w["contributionDays"]}
    return [days.get(str(start + timedelta(days=i)), 0) for i in range(DAYS)]

def svg(vals):
    W, H, L, R, T, B = 900, 300, 50, 25, 45, 40
    mx = max(max(vals), 5)
    px = lambda i: L + i * (W - L - R) / (DAYS - 1)
    py = lambda v: T + (H - T - B) * (1 - v / mx)
    pts = [(px(i), py(v)) for i, v in enumerate(vals)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{L},{H-B} " + line + f" {W-R},{H-B}"
    grid = "".join(
        f'<line x1="{L}" x2="{W-R}" y1="{py(mx*k/4):.1f}" y2="{py(mx*k/4):.1f}" stroke="#30363d" stroke-dasharray="3 4"/>'
        f'<text x="{L-10}" y="{py(mx*k/4)+4:.1f}" fill="#8b949e" font-size="11" text-anchor="end">{round(mx*k/4)}</text>'
        for k in range(5))
    start = date.today() - timedelta(days=DAYS - 1)
    xl = "".join(
        f'<text x="{px(i):.1f}" y="{H-14}" fill="#8b949e" font-size="11" text-anchor="middle">{(start+timedelta(days=i)).strftime("%d %b")}</text>'
        for i in range(0, DAYS, 5))
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#0d1117" stroke="#f97316" stroke-width="2"/>' for x, y in pts)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Segoe UI,Helvetica,Arial,sans-serif">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#10b981" stop-opacity=".35"/><stop offset="1" stop-color="#10b981" stop-opacity="0"/></linearGradient></defs>
<rect width="{W}" height="{H}" rx="10" fill="#0d1117" stroke="#30363d"/>
<text x="{L}" y="28" fill="#10b981" font-size="16" font-weight="600">{USER}'s Contribution Graph (last {DAYS} days · {sum(vals)} total)</text>
{grid}{xl}
<polygon points="{area}" fill="url(#g)"/>
<polyline points="{line}" fill="none" stroke="#10b981" stroke-width="2.5" stroke-linejoin="round"/>
{dots}</svg>'''

os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
open(OUT, "w").write(svg(fetch()))
print("wrote", OUT)
