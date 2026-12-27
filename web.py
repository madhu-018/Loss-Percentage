from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import socket
import threading

TCP_HOST = os.environ.get("TCP_HOST", "127.0.0.1")
TCP_PORT = int(os.environ.get("TCP_PORT", "5050"))
WEB_HOST = os.environ.get("HOST", "127.0.0.1")
WEB_PORT = int(os.environ.get("PORT", "8000"))

tcp_lock = threading.Lock()

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Loss Percentage</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: #f4f6f9;
      color: #1f2937;
      display: flex;
      align-items: flex-start;
      justify-content: center;
      padding: 40px 16px;
    }
    .card {
      width: 100%;
      max-width: 460px;
      background: #ffffff;
      border: 1px solid #e5e7eb;
      border-radius: 12px;
      padding: 28px;
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06);
    }
    h1 {
      margin: 0 0 6px;
      font-size: 22px;
      font-weight: 700;
    }
    .subtitle {
      margin: 0 0 22px;
      font-size: 13px;
      color: #6b7280;
    }
    label {
      display: block;
      font-size: 13px;
      font-weight: 600;
      margin: 14px 0 6px;
      color: #374151;
    }
    input {
      width: 100%;
      padding: 10px 12px;
      font-size: 15px;
      border: 1px solid #d1d5db;
      border-radius: 8px;
      outline: none;
      transition: border-color 0.15s;
    }
    input:focus {
      border-color: #2563eb;
      box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
    }
    .actions {
      display: flex;
      gap: 10px;
      margin-top: 20px;
    }
    button {
      flex: 1;
      padding: 11px 16px;
      font-size: 14px;
      font-weight: 600;
      border-radius: 8px;
      border: 1px solid transparent;
      cursor: pointer;
    }
    button.primary {
      background: #2563eb;
      color: #ffffff;
    }
    button.primary:hover { background: #1d4ed8; }
    button.secondary {
      background: #ffffff;
      color: #374151;
      border-color: #d1d5db;
    }
    button.secondary:hover { background: #f9fafb; }
    #output {
      margin-top: 20px;
      padding: 14px;
      border-radius: 8px;
      background: #f9fafb;
      border: 1px solid #e5e7eb;
      font-size: 14px;
      line-height: 1.5;
      white-space: pre-wrap;
      display: none;
    }
    #output.visible { display: block; }
    #output.error {
      background: #fef2f2;
      border-color: #fecaca;
      color: #991b1b;
    }
    #output.loss {
      background: #fff7ed;
      border-color: #fed7aa;
      color: #9a3412;
    }
    #output.ok {
      background: #f0fdf4;
      border-color: #bbf7d0;
      color: #166534;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }
    th, td {
      text-align: left;
      padding: 6px 4px;
      border-bottom: 1px solid #e5e7eb;
    }
    th { color: #6b7280; font-weight: 600; }
    tr:last-child td { border-bottom: none; }
    td.num, th.num { text-align: right; }
  </style>
</head>
<body>
  <div class="card">
    <h1>Loss Percentage</h1>
    <p class="subtitle">Connected to server.py on 127.0.0.1:5050</p>

    <form id="calc-form">
      <label for="name">Item Name</label>
      <input id="name" type="text" placeholder="e.g. Notebook" autocomplete="off">

      <label for="cp">Cost Price</label>
      <input id="cp" type="text" inputmode="decimal" placeholder="e.g. 500" autocomplete="off">

      <label for="sp">Selling Price</label>
      <input id="sp" type="text" inputmode="decimal" placeholder="e.g. 425" autocomplete="off">

      <div class="actions">
        <button type="submit" class="primary">Calculate</button>
        <button type="button" id="history-btn" class="secondary">History</button>
      </div>
    </form>

    <div id="output"></div>
  </div>

  <script>
    const output = document.getElementById("output");

    function showMessage(text, kind) {
      output.className = "visible" + (kind ? " " + kind : "");
      output.textContent = text;
    }

    function showHistory(text) {
      output.className = "visible";
      const lines = text.trim().split("\\n").filter(Boolean);
      const parsed = lines.map(line => line.split(" | "));
      if (!lines.length || parsed.some(parts => parts.length !== 4)) {
        output.textContent = text;
        return;
      }
      const table = document.createElement("table");
      const thead = document.createElement("thead");
      const headRow = document.createElement("tr");
      ["Item", "CP", "SP", "Loss %"].forEach((label, i) => {
        const th = document.createElement("th");
        th.textContent = label;
        if (i > 0) th.className = "num";
        headRow.appendChild(th);
      });
      thead.appendChild(headRow);
      table.appendChild(thead);

      const tbody = document.createElement("tbody");
      parsed.forEach(([item, cp, sp, pct]) => {
        const tr = document.createElement("tr");
        [item, cp.replace(/^CP\\s+/, ""), sp.replace(/^SP\\s+/, ""), pct].forEach((val, i) => {
          const td = document.createElement("td");
          td.textContent = val;
          if (i > 0) td.className = "num";
          tr.appendChild(td);
        });
        tbody.appendChild(tr);
      });
      table.appendChild(tbody);
      output.replaceChildren(table);
    }

    document.getElementById("calc-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const payload = {
        name: document.getElementById("name").value,
        cp: document.getElementById("cp").value,
        sp: document.getElementById("sp").value,
      };
      try {
        const res = await fetch("/api/calculate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        const reply = data.reply || "";
        let kind = "";
        if (!res.ok) kind = "error";
        else if (reply.includes("Loss =")) kind = "loss";
        else if (reply.includes("No loss")) kind = "ok";
        else kind = "error";
        showMessage(reply, kind);
      } catch {
        showMessage("Cannot reach web server.", "error");
      }
    });

    document.getElementById("history-btn").addEventListener("click", async () => {
      try {
        const res = await fetch("/api/history");
        const data = await res.json();
        if (!res.ok) showMessage(data.reply || "Request failed.", "error");
        else showHistory(data.reply || "");
      } catch {
        showMessage("Cannot reach web server.", "error");
      }
    });
  </script>
</body>
</html>
"""


def forward_to_server(payload):
    with tcp_lock:
        with socket.create_connection((TCP_HOST, TCP_PORT), timeout=5) as sock:
            with sock.makefile("rw", encoding="utf-8") as stream:
                stream.write(json.dumps(payload) + "\n")
                stream.flush()
                return json.loads(stream.readline())


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        if self.path in ("/", "/index.html", "/healthz"):
            self.send_response(200)
            content_type = "application/json; charset=utf-8" if self.path == "/healthz" else "text/html; charset=utf-8"
            self.send_header("Content-Type", content_type)
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        if self.path == "/healthz":
            self.send_json(200, {"status": "ok"})
        elif self.path == "/" or self.path == "/index.html":
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/history":
            try:
                self.send_json(200, forward_to_server({"action": "history"}))
            except (OSError, ValueError):
                self.send_json(502, {"reply": "Cannot reach server. Start server.py first."})
        else:
            self.send_json(404, {"reply": "Not found"})

    def do_POST(self):
        if self.path != "/api/calculate":
            self.send_json(404, {"reply": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            body = json.loads(raw) if raw else {}
            req = {
                "action": "calculate",
                "name": str(body.get("name", "")),
                "cp": str(body.get("cp", "")),
                "sp": str(body.get("sp", "")),
            }
            self.send_json(200, forward_to_server(req))
        except (OSError, ValueError):
            self.send_json(502, {"reply": "Cannot reach server. Start server.py first."})

    def log_message(self, format, *args):
        print(f"[web] {self.address_string()} - {format % args}", flush=True)


if __name__ == "__main__":
    print(f"Web UI running at http://{WEB_HOST}:{WEB_PORT}", flush=True)
    ThreadingHTTPServer((WEB_HOST, WEB_PORT), Handler).serve_forever()
