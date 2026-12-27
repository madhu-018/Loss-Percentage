import json
import socket
import tkinter as tk

def send(request):
    try:
        with socket.create_connection(("127.0.0.1", 5050), timeout=5) as s:
            with s.makefile("rw", encoding="utf-8") as stream:
                stream.write(json.dumps(request) + "\n")
                stream.flush()
                result.config(text=json.loads(stream.readline())["reply"])
    except (OSError, ValueError):
        result.config(text="Cannot reach server. Start server.py first")

root = tk.Tk()
root.title("Loss Percentage")
root.geometry("420x460")

def field(label):
    tk.Label(root, text=label).pack(pady=(10, 0))
    entry = tk.Entry(root)
    entry.pack()
    return entry

name = field("Item Name")
cp = field("Cost Price")
sp = field("Selling Price")
tk.Button(root, text="Calculate", command=lambda: send(
    {"action": "calculate", "name": name.get(),
     "cp": cp.get(), "sp": sp.get()})).pack(pady=(12, 4))
tk.Button(root, text="History",
          command=lambda: send({"action": "history"})).pack()
result = tk.Label(root, text="", wraplength=400, justify="left")
result.pack(pady=12)
root.mainloop()
