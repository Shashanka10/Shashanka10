import json, math, os, random, sys, urllib.request

STEP, CELL, LEFT, TOP = 14, 11, 40, 70      # grid layout (TOP = room for jumps)
JUMP_SECONDS, FRAMES = 0.6, 12              # speed and smoothness
COLORS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
BG, FISH = "#0d1117", "#ff9f43"
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]

def fetch(user, token):
    query = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      weeks{contributionDays{weekday contributionLevel}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"u": user}}).encode(),
        {"Authorization": f"bearer {token}"})
    with urllib.request.urlopen(req) as res:
        data = json.load(res)
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(x, d["weekday"], LEVELS.index(d["contributionLevel"]))
            for x, w in enumerate(weeks) for d in w["contributionDays"]]

def build(days):
    pos = lambda x, y: (LEFT + x * STEP + CELL / 2, TOP + y * STEP + CELL / 2)
    best = {}                                # busiest day of each week
    for x, y, lv in days:
        if lv and lv > best.get(x, (0, 0))[1]:
            best[x] = (y, lv)
    targets = [(x, best[x][0]) for x in sorted(best)]
    width = LEFT * 2 + (max(d[0] for d in days) + 1) * STEP
    height = TOP + 7 * STEP + 20
    stops = [(10, TOP + 3 * STEP)] + [pos(*t) for t in targets] + [(width - 10, TOP + 3 * STEP)]
    jumps = len(stops) - 1
    total = jumps * JUMP_SECONDS

    move, turn = [], []
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(stops, stops[1:])):
        lift = 30 + min(25, (x1 - x0) / 3)
        for f in range(FRAMES + (i == jumps - 1)):
            t = f / FRAMES
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t - 4 * lift * t * (1 - t)
            angle = math.degrees(math.atan2(y1 - y0 - 4 * lift * (1 - 2 * t), x1 - x0))
            move.append(f"{x:.1f} {y:.1f}")
            turn.append(f"{angle:.0f}")

    eaten = {t: (i + 1) / jumps for i, t in enumerate(targets)}
    loop = f'dur="{total:.1f}s" repeatCount="indefinite"'
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           f'<rect width="100%" height="100%" rx="8" fill="{BG}"/>']
    for x, y, lv in days:
        rect = f'<rect x="{LEFT + x * STEP}" y="{TOP + y * STEP}" width="{CELL}" height="{CELL}" rx="2" fill="{COLORS[lv]}"'
        t = eaten.get((x, y))
        if t is None:
            out.append(rect + "/>")
            continue
        cx, cy = pos(x, y)
        out.append(f'{rect}><animate attributeName="fill" calcMode="discrete" values="{COLORS[lv]};{COLORS[0]}" keyTimes="0;{t:.4f}" {loop}/></rect>')
        end = min(t + 0.5 / total, 1)        # ripple where the fish lands
        keys = f'keyTimes="0;{t:.4f};{end:.4f};1" {loop}'
        out.append(f'<circle cx="{cx}" cy="{cy}" r="0" fill="none" stroke="#58a6ff" opacity="0">'
                   f'<animate attributeName="r" values="0;3;13;13" {keys}/>'
                   f'<animate attributeName="opacity" values="0;1;0;0" {keys}/></circle>')
    out.append(f'<g><animateTransform attributeName="transform" type="translate" values="{";".join(move)}" {loop}/>'
               f'<g><animateTransform attributeName="transform" type="rotate" values="{";".join(turn)}" {loop}/>'
               f'<path d="M-7 0 L-15 -7 L-13 0 L-15 7 Z" fill="{FISH}">'
               f'<animateTransform attributeName="transform" type="scale" values="1 1;1 .5;1 1" dur="0.3s" repeatCount="indefinite"/></path>'
               f'<ellipse rx="10" ry="6" fill="{FISH}"/><path d="M-3 -5 L2 -10 L4 -5 Z" fill="{FISH}"/>'
               f'<circle cx="5" cy="-1.5" r="1.6" fill="{BG}"/></g></g></svg>')
    return "".join(out)

if __name__ == "__main__":
    if "--demo" in sys.argv:
        days = [(x, y, random.choice([0, 0, 0, 1, 2, 3, 4])) for x in range(53) for y in range(7)]
    else:
        days = fetch(os.environ["GITHUB_REPOSITORY_OWNER"], os.environ["GITHUB_TOKEN"])
    os.makedirs("dist", exist_ok=True)
    with open("dist/fish.svg", "w") as f:
        f.write(build(days))
