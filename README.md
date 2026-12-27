# Loss Percentage

A loss percentage calculator built with a Python client-server architecture and SQLite storage. It includes both a Tkinter desktop client and a browser-based web UI, using only the Python standard library.

## Architecture

- **`server.py`** — TCP server listening on `127.0.0.1:5050`. Handles newline-delimited JSON requests (`calculate` and `history`) and stores records in `loss.db` (created automatically from `schema.sql` on startup).
- **`client.py`** — Desktop GUI built with `tkinter` that communicates with `server.py`.
- **`web.py`** — Local HTTP server at `http://127.0.0.1:8000` serving a web interface and forwarding `/api/calculate` (`POST`) and `/api/history` (`GET`) to `server.py`.
- **`schema.sql`** — SQLite schema defining the `loss_records` table.

## Requirements

- Python 3.8+ (standard library only; `tkinter` is needed for `client.py`).

## How to Run

1. **Start the TCP server** (keep this terminal running):

   ```bash
   python server.py
   ```

2. **Start a client** in a second terminal:

   - **Desktop UI:**

     ```bash
     python client.py
     ```

   - **Web UI:**

     ```bash
     python web.py
     ```

     Then open `http://127.0.0.1:8000` in your browser.

## Database Schema

`loss.db` is created automatically on first launch using `schema.sql`:

| Column | Type | Notes |
| --- | --- | --- |
| `id` | `INTEGER` | Primary key, autoincrement |
| `item_name` | `TEXT` | Not null |
| `cost_price` | `REAL` | Must be `> 0` |
| `selling_price` | `REAL` | Must be `>= 0` |
| `loss_amount` | `REAL` | `max(cost_price - selling_price, 0)` |
| `loss_percent` | `REAL` | `(loss_amount / cost_price) * 100` |
| `created_at` | `TEXT` | Local timestamp |

## API (Web UI)

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/calculate` | JSON body `{ "name", "cp", "sp" }`; calculates loss, saves it, and returns `{ "reply" }`. |
| `GET` | `/api/history` | Returns the 10 most recent records in `{ "reply" }`. |
| `GET` | `/healthz` | Returns `{ "status": "ok" }` for health checks. |

## Deploy on Render

This repository includes `render.yaml` and `start.py` to run both `server.py` (internal TCP on `127.0.0.1:5050`) and `web.py` (bound to `0.0.0.0:$PORT`) inside a single Render Web Service.

- **Build Command:** `python --version`
- **Start Command:** `python start.py`
- **Health Check Path:** `/healthz`

> Note: Render's free plan uses an ephemeral filesystem, so `loss.db` resets whenever the service restarts or redeploys.

