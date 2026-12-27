import json
import math
import socket
import sqlite3
from pathlib import Path

FOLDER = Path(__file__).parent
db = sqlite3.connect(FOLDER / "loss.db")
db.executescript((FOLDER / "schema.sql").read_text())

def calculate(req):
    name = req.get("name", "").strip()
    if not name:
        return "Enter the item name"
    try:
        cp, sp = float(req["cp"]), float(req["sp"])
    except (KeyError, ValueError):
        return "Enter numbers only"
    if not (math.isfinite(cp) and math.isfinite(sp)) or cp <= 0 or sp < 0:
        return "Cost price must be above 0, selling price 0 or more"
    loss = max(cp - sp, 0)
    percent = loss / cp * 100
    with db:  # commits the insert
        db.execute(
            "INSERT INTO loss_records (item_name, cost_price, selling_price, "
            "loss_amount, loss_percent) VALUES (?, ?, ?, ?, ?)",
            (name, cp, sp, loss, percent))
    if loss == 0:
        return f"{name}: No loss (saved)"
    return f"{name}: Loss = {loss:.2f}, Loss% = {percent:.2f}% (saved)"

def history():
    rows = db.execute(
        "SELECT item_name, cost_price, selling_price, loss_percent "
        "FROM loss_records ORDER BY id DESC LIMIT 10").fetchall()
    if not rows:
        return "No records yet"
    return "\n".join(f"{n} | CP {c:.2f} | SP {s:.2f} | {p:.2f}%"
                     for n, c, s, p in rows)

with socket.create_server(("127.0.0.1", 5050)) as server:
    print("Server running on port 5050...")
    while True:
        conn, addr = server.accept()
        with conn, conn.makefile("rw", encoding="utf-8") as stream:
            try:
                conn.settimeout(5)
                req = json.loads(stream.readline())
                reply = history() if req.get("action") == "history" else calculate(req)
                stream.write(json.dumps({"reply": reply}) + "\n")
                stream.flush()
            except (OSError, ValueError, sqlite3.Error) as error:
                print("Request failed:", error)
