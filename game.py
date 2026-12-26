from browser import document, window, html

# Edit these to make it yours
WIN_TITLE = "Happy New Year, Isshu Chan"
WIN_MESSAGE = "You protected our garden. I want us to keep growing together, into the best versions of ourselves. And if destiny allows, I hope we end up together."

# icon, name, cost, health, seconds between actions, what it does
FLOWERS = [
    ("🌹", "Rose", 50, 5, 1.2, "Throws thorns up its column."),
    ("🪻", "Bluebell", 40, 4, 5, "Rings and gives 15 extra water drops."),
    ("🌵", "Cactus", 40, 28, 0, "A tough wall that holds pests back."),
    ("🌸", "Blossom", 75, 5, 1.6, "Throws petals up its column that slow pests."),
    ("🌼", "Daisy", 100, 5, 1.6, "Shoots up three columns at once."),
    ("🌻", "Sunburst", 60, 4, 1.5, "Bursts once and hits every pest close by."),
]
PESTS = {"c": ("🐛", 3, 17), "b": ("🪲", 6, 13), "s": ("🐌", 11, 9)}
TOTAL = 28

canvas = document["c"]
ctx = canvas.getContext("2d")
audio = None
muted = False
running = False
selected = 0
last = None
state = {}

def tone(start, end, length, wave="sine", delay=0, volume=0.12):
    if audio is None or muted:
        return
    t = audio.currentTime + delay
    osc = audio.createOscillator()
    gain = audio.createGain()
    osc.type = wave
    osc.frequency.setValueAtTime(start, t)
    osc.frequency.exponentialRampToValueAtTime(end, t + length)
    gain.gain.setValueAtTime(volume, t)
    gain.gain.exponentialRampToValueAtTime(0.001, t + length)
    osc.connect(gain)
    gain.connect(audio.destination)
    osc.start(t)
    osc.stop(t + length)

def sound(name):
    if name == "Rose":          # sharp flick
        tone(900, 180, 0.09, "sawtooth", volume=0.07)
    elif name == "Blossom":     # soft rising whoosh
        tone(400, 1100, 0.25)
    elif name == "Bluebell":    # two bell notes
        tone(1047, 1040, 0.5)
        tone(1568, 1560, 0.6, delay=0.12)
    elif name == "Daisy":       # triple pop
        for i in range(3):
            tone(300 + i * 150, 600 + i * 150, 0.07, "square", i * 0.05, 0.05)
    elif name == "Sunburst":    # big boom
        tone(220, 40, 0.6, "triangle", volume=0.3)
    elif name == "Cactus":      # thud
        tone(160, 70, 0.15, "square", volume=0.08)
    elif name == "win":
        for i, f in enumerate((523, 659, 784, 1047)):
            tone(f, f, 0.35, delay=i * 0.18)
    elif name == "lose":
        tone(400, 100, 0.8, "triangle")

def reset():
    state.update(drops=100, hearts=3, plants=[], pests=[], shots=[], spawned=0, wait=7, income=0)

def pick(k):
    global selected
    selected = k
    for i, b in enumerate(document["tray"].children):
        b.attrs["aria-pressed"] = "true" if i == k else "false"
    document["hint"].text = FLOWERS[k][5]

def spawn():
    n = state["spawned"]
    state["spawned"] += 1
    kinds = "c" if n < 6 else ("cb" if n < 14 else "cbs")
    icon, hp, speed = PESTS[kinds[int(window.Math.random() * len(kinds))]]
    col = int(window.Math.random() * 5)
    state["pests"].append(dict(icon=icon, hp=hp, max=hp, v=speed, col=col, y=-20, slow=0))
    state["wait"] = 5.5 if n < 6 else (3.8 if n < 18 else 2.6)

def act(p, dt):
    name, rate = FLOWERS[p["k"]][1], FLOWERS[p["k"]][4]
    p["t"] += dt
    if not rate or p["t"] < rate:
        return
    pests = state["pests"]
    if name == "Bluebell":
        state["drops"] += 15
    elif name == "Sunburst":
        near = [e for e in pests if abs(e["col"] - p["col"]) <= 1 and abs(e["y"] - p["y"]) <= 90]
        if not near:
            return
        for e in near:
            e["hp"] -= 12
        p["hp"] = 0
    else:
        reach = 1 if name == "Daisy" else 0
        cols = [c for c in range(p["col"] - reach, p["col"] + reach + 1) if 0 <= c < 5]
        if not any(e["col"] in cols and e["y"] < p["y"] for e in pests):
            return
        for c in cols:
            state["shots"].append(dict(col=c, y=p["y"] - 20, slow=name == "Blossom", done=False))
    p["t"] = 0
    sound(name)

def step(dt):
    state["income"] += dt
    if state["income"] >= 2:
        state["income"] -= 2
        state["drops"] += 10
    state["wait"] -= dt
    if state["wait"] <= 0 and state["spawned"] < TOTAL:
        spawn()
    for p in state["plants"]:
        act(p, dt)
    for s in state["shots"]:
        s["y"] -= 200 * dt
        for e in state["pests"]:
            if e["hp"] > 0 and e["col"] == s["col"] and abs(e["y"] - s["y"]) < 18:
                e["hp"] -= 1
                if s["slow"]:
                    e["slow"] = 2.5
                s["done"] = True
                break
    for e in state["pests"]:
        if e["hp"] <= 0:
            continue
        e["slow"] -= dt
        slowed = e["slow"] > 0
        food = [p for p in state["plants"] if p["col"] == e["col"] and abs(p["y"] - e["y"]) < 36]
        if food:
            food[0]["hp"] -= dt * (0.6 if slowed else 1.2)
        else:
            e["y"] += e["v"] * dt * (0.5 if slowed else 1)
        if e["y"] > 420:
            e["hp"] = 0
            state["hearts"] -= 1
    state["plants"] = [p for p in state["plants"] if p["hp"] > 0]
    state["pests"] = [e for e in state["pests"] if e["hp"] > 0]
    state["shots"] = [s for s in state["shots"] if not s["done"] and s["y"] > 0]
    if state["hearts"] <= 0:
        finish("The pests got in", "Try again. Use a cactus to hold them while roses shoot.", "lose")
    elif state["spawned"] == TOTAL and not state["pests"]:
        finish(WIN_TITLE, WIN_MESSAGE, "win")

def finish(title, message, noise):
    global running
    running = False
    document["t"].text = title
    document["m"].text = message
    document["over"].hidden = False
    sound(noise)

def icon(text, x, y, size):
    ctx.font = str(size) + "px sans-serif"
    ctx.fillStyle = "#000"
    ctx.fillText(text, x, y)

def bar(col, y, part):
    if part < 1:
        ctx.fillStyle = "#c23a6b"
        ctx.fillRect(col * 60 + 15, y, 30 * max(part, 0), 3)

def draw():
    ctx.setTransform(2, 0, 0, 2, 0, 0)
    for r in range(7):
        for c in range(5):
            ctx.fillStyle = "#8fbf63" if (r + c) % 2 else "#9ccb6e"
            ctx.fillRect(c * 60, r * 60, 60, 60)
    ctx.textAlign = "center"
    ctx.textBaseline = "middle"
    for p in state["plants"]:
        icon(FLOWERS[p["k"]][0], p["col"] * 60 + 30, p["y"], 38)
        bar(p["col"], p["y"] + 22, p["hp"] / FLOWERS[p["k"]][3])
    for e in state["pests"]:
        icon(e["icon"], e["col"] * 60 + 30, e["y"], 32)
        bar(e["col"], e["y"] - 22, e["hp"] / e["max"])
        if e["slow"] > 0:
            icon("❄️", e["col"] * 60 + 48, e["y"], 12)
    for s in state["shots"]:
        ctx.fillStyle = "#ff9ec4" if s["slow"] else "#2f5d1e"
        ctx.beginPath()
        ctx.arc(s["col"] * 60 + 30, s["y"], 5, 0, 7)
        ctx.fill()
    document["drops"].text = "💧 " + str(state["drops"])
    document["hearts"].text = "❤️" * max(state["hearts"], 0)
    document["left"].text = "Pests left: " + str(TOTAL - state["spawned"] + len(state["pests"]))

def loop(now):
    global last
    dt = min((now - (last or now)) / 1000, 0.05)
    last = now
    if running:
        step(dt)
    draw()
    window.requestAnimationFrame(loop)

def tap(ev):
    if not running:
        return
    box = canvas.getBoundingClientRect()
    col = int((ev.clientX - box.left) / box.width * 5)
    row = int((ev.clientY - box.top) / box.height * 7)
    y = row * 60 + 30
    _, name, cost, hp, _, _ = FLOWERS[selected]
    if row < 1:
        document["hint"].text = "The top row is where pests arrive."
    elif any(p["col"] == col and p["y"] == y for p in state["plants"]):
        return
    elif state["drops"] < cost:
        document["hint"].text = "Not enough water yet. Wait a moment."
    else:
        state["drops"] -= cost
        state["plants"].append(dict(k=selected, col=col, y=y, hp=hp, t=0))
        sound("Cactus")

def start(ev):
    global running, audio
    if audio is None:
        audio = window.AudioContext.new()
    reset()
    running = True
    document["guide"].hidden = True
    document["game"].hidden = False
    document["over"].hidden = True

def toggle(ev):
    global muted
    muted = not muted
    document["mute"].text = "Sound off" if muted else "Sound on"

for k, (ic, name, cost, hp, rate, what) in enumerate(FLOWERS):
    document["list"] <= html.LI(f"{ic} <b>{name}</b> (💧{cost}): {what}")
    button = html.BUTTON(f"<span style='font-size:1.6rem'>{ic}</span><br>{name}<br>💧{cost}")
    button.bind("click", lambda ev, k=k: pick(k))
    document["tray"] <= button

canvas.bind("pointerdown", tap)
document["go"].bind("click", start)
document["again"].bind("click", start)
document["mute"].bind("click", toggle)
reset()
pick(0)
window.requestAnimationFrame(loop)
