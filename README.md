# Smart Agriculture IoT Communication Network
### Academic Computer Networks and Internet Protocols (CNIP) Project

An end-to-end, locally runnable simulation and protocol workbench modeling an agricultural IoT sensor communication network across field sensors, intermediate mesh routers, a zone gateway, and a central agricultural server. Designed for CNIP laboratory demonstrations, faculty evaluations, and viva examinations.

---

## 1. Problem Statement

Large-scale agricultural deployments use low-power field sensors (soil moisture/pH sensors, weather stations, and irrigation controllers) distributed across wide outdoor zones where direct single-hop transmission to a central cloud server is impractical. Data transmitted over outdoor wireless and field links faces:
- **Multi-hop routing challenges** when links degrade, congest, or fail.
- **Physical channel noise and bit flips** that corrupt transmitted frames.
- **Traffic bursts** during simultaneous irrigation/weather alerts that can overflow router buffers.
- **Confidentiality risks** if raw agronomic telemetry is forwarded in plaintext across intermediate relay nodes.

---

## 2. Project Objectives

1. Implement genuine Computer Networks mechanisms in Python without mocked metrics or decorative UI placeholders.
2. Connect every networking concept (Framing, CRC-16, AES-256 encryption, Dijkstra routing, Leaky Bucket congestion control, multi-hop forwarding, throughput/loss accounting) to a unified, inspectable packet lifecycle.
3. Provide real-time interactive visualization and failure injection (CRC bit flips, link failures, dynamic link weights, buffer overflow bursts).
4. Persist packets, sensor telemetry, and chronological network events in SQLite.
5. Supply authentic NS-2 TCL simulation scripts, AWK/Python trace analyzers, and precomputed benchmark traces with honest environment detection.

---

## 3. Features and Functionalities

- **13-Section Interactive Web Application:**
  1. **Dashboard (`/dashboard`):** Live KPI meters, mini-topology, rate/bucket sliders, recent packets, and real-time event log.
  2. **Network Topology (`/topology`):** Interactive SVG mesh graph (`10` nodes, `16` bidirectional weighted links), node inspector (IP, sent/received/dropped, queue size, neighbors), dynamic link cost editor, link failure/recovery toggle, and animated Dijkstra path traversal.
  3. **Sensor Telemetry (`/sensor-data`):** Live agronomic readings (`SOIL_1`, `SOIL_2`, `WEATHER_1`, `WEATHER_2`, `IRRIG_1`) and persistent SQLite telemetry history table.
  4. **Packet Transmission (`/packets`):** Custom packet dispatch station supporting source node selection, framing method (`byte_stuffing` or `character_count`), priority (`NORMAL` or `HIGH`), single/burst dispatch, and CRC error injection.
  5. **Framing & CRC (`/framing`):** Interactive workbench for RFC 1662/HDLC Byte Stuffing, Character Count framing, CRC-16-CCITT calculation, 1-bit channel corruption testing, and binary polynomial division traces.
  6. **AES-256 Encryption (`/encryption`):** Real AES-256-CBC encryption/decryption workbench with random 128-bit IVs, PKCS7 padding inspection, and ciphertext corruption testing.
  7. **Dijkstra Routing (`/routing`):** Shortest path solver and loop-free candidate path ranking with live link-cost sliders.
  8. **Leaky Bucket Control (`/leaky-bucket`):** Real finite-capacity ingress traffic shaper with constant time-based leak rate, burst admission/overflow drop visualization, and congestion state pills (`LOW`, `MEDIUM`, `HIGH`, `OVERFLOW`).
  9. **Network Metrics (`/metrics`):** Offline Chart.js visualizations for Throughput (Kbps), Packet Loss (%), Delivered vs. Dropped ratio, and Queue Occupancy.
  10. **NS-2 Simulation (`/ns2`):** Honest detection of native `ns` binary availability, interactive trace analysis across 3 traffic benchmarks (`low_traffic.tr`, `medium_traffic.tr`, `high_traffic.tr`), and source viewer for `.tcl`, `.awk`, and `.py` scripts.
  11. **Packet Inspector (`/inspector`):** Deep Packet Inspection (DPI) across Layer 2, Layer 3, and Layer 6/7 fields, payloads, CRC checks, and hop-by-hop TTL timeline.
  12. **Simulation Logs (`/logs`):** Searchable, severity-filtered (`INFO`, `WARNING`, `ERROR`) event trail backed by SQLite.
  13. **About & CNIP Viva (`/about`):** Curriculum theory reference and architectural guide.
- **Academic Presentation Generator:** Script (`generate_presentation.py`) creating a 7-slide `.pptx` deck downloadable via `/download-pptx`.

---

## 4. Technology Stack

- **Backend:** Python 3.10+, Flask (`>=3.0.0`)
- **Cryptography:** `cryptography` (`>=42.0.0`, AES-256-CBC with PKCS7 padding)
- **Database:** SQLite 3 (local file `data/simulation.db`, auto-initialized at startup)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, SVG topology rendering, standalone offline `Chart.js`
- **Network Simulation:** NS-2 TCL scripts (`ns2`), AWK (`analyze.awk`), Python trace parser (`simulation/analyze.py`)
- **Testing & Presentation:** `pytest` (`>=8.0.0`), `python-pptx` (`>=1.0.0`)

---

## 5. System Architecture

```text
                     ┌───────────────────────────────────┐
                     │    Central Agricultural Server    │
                     │          (192.168.1.100)          │
                     └─────────────────▲─────────────────┘
                                       │
                      ┌────────────────┴────────────────┐
                      │                                 │
              Router 2 (Aggregation)           Gateway (Zone South)
                 (192.168.1.2)                    (192.168.1.4)
                      ▲                                 ▲
                     / \                               / \
                    /   \                             /   \
          Router 1 (North) ──────── Router 3 (South) ──────┘
           (192.168.1.1)             (192.168.1.3)
            ▲      ▲                      ▲
           /        \                     │
     Soil 1 & 2    Weather 1 & 2    Irrigation Ctrl 1
  (192.168.1.10-11)(192.168.1.20-21)  (192.168.1.30)
```

---

## 6. Network Communication Workflow (Packet Lifecycle)

Every packet created in `NetworkSimulator.process_packet_lifecycle()` executes sequentially:

```text
1.  Sensor Telemetry Generation (JSON payload) & Packet Creation (ID, Seq, TTL=16)
2.  AES-256-CBC Encryption (PKCS7 padding, random 128-bit IV)
3.  Data Link Framing (Byte Stuffing with '~' / '}' or Character Count 'NNNN:DATA')
4.  CRC-16-CCITT Generation (Polynomial 0x1021, Init 0xFFFF over framed payload)
5.  Dijkstra Shortest-Path Routing on active weighted topology graph
6.  Leaky Bucket Admission at ingress router (drops immediately if queue >= capacity)
7.  Multi-Hop Forwarding (hop-by-hop link check, TTL decrement, node stats & delay)
8.  Receiver CRC-16 Verification (corrupted frames are REJECTED before deframing/decryption)
9.  Unframing / Byte Unstuffing
10. AES-256-CBC Decryption & PKCS7 Unpadding
11. Telemetry Update, SQLite Persistence, and Metrics Snapshot Update
```

---

## 7. Major Modules Explained

| Module | File Path | Responsibility |
|---|---|---|
| **Framing** | `algorithms/framing.py` | RFC 1662/HDLC Byte Stuffing (`~` flag, `}` escape) and Tanenbaum Character Count framing (`NNNN:PAYLOAD`) with strict inverse unframing. |
| **Error Detection** | `algorithms/crc.py` | CRC-16-CCITT (`0x1021`, init `0xFFFF`) checksum generation, verification, bit-flip error injection, and polynomial division step trace. |
| **Encryption** | `algorithms/encryption.py` | `AES256Manager` using AES-256-CBC + PKCS7 + `os.urandom(16)` IVs. Reads optional `AGRI_IOT_AES_KEY` env var or generates an ephemeral runtime 256-bit key. |
| **Routing** | `algorithms/routing.py` | `NetworkGraph` and `DijkstraRouter` computing lowest-cost paths via min-heap priority queue plus DFS enumeration of alternative loop-free routes. |
| **Congestion Control** | `algorithms/leaky_bucket.py` | `LeakyBucket` shaper enforcing bounded queue capacity, constant packet leak rate, overflow drops, and no idle-time credit accumulation. |
| **Packet & Sensors** | `algorithms/packet.py` | `SensorDataGenerator` for Soil/Weather/Irrigation telemetry and unified `Packet` lifecycle state container. |
| **Metrics Engine** | `algorithms/metrics.py` | Computes `Packet Loss % = (Dropped / Sent) * 100`, `Throughput = (Delivered_Bits / Elapsed_Seconds)`, average hop count, and end-to-end delay. |
| **Simulator Core** | `network/simulator.py` | Thread-safe singleton orchestrating the lifecycle, continuous background traffic thread (`threading.Event` controlled), and synchronized `get_state()`. |
| **Topology & Nodes** | `network/topology.py`, `network/node.py` | Defines the 10-node, 16-link agricultural mesh graph, per-node packet/queue stats, and topology reset. |
| **Persistence** | `database/db.py` | SQLite storage for `packets`, `sensor_data`, and `packet_events` using explicit connection closing. |
| **NS-2 Simulation** | `simulation/` | TCL scripts (`agriculture_network.tcl`, `low/medium/high_traffic.tcl`), AWK/Python trace analyzers (`analyze.awk`, `analyze.py`), and sample `.tr` traces. |
| **Web Server & API** | `app.py` | Flask application serving the 13 pages, input-validated REST API endpoints, and `/download-pptx`. |

---

## 8. Installation & Windows 11 Setup Instructions

### Prerequisites
- **Python 3.10+** (tested on Python 3.11.2 on Windows 11)
- **pip** package manager

### Windows 11 Local Setup
```powershell
# 1. Clone the repository and enter the project folder
git clone <your-repository-url>
cd smart-agriculture-iot

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) Configure environment variables
copy .env.example .env
```

*(Linux / macOS activation uses `source venv/bin/activate` instead of `venv\Scripts\activate`.)*

---

## 9. Running the Application

```powershell
python app.py
```

Open your browser to:
- Dashboard: `http://127.0.0.1:5000/`
- PPTX Presentation Download: `http://127.0.0.1:5000/download-pptx`

To regenerate the 7-slide presentation locally:
```powershell
python generate_presentation.py
```

### Running NS-2 Simulation (Linux / WSL)
```bash
sudo apt-get update && sudo apt-get install -y ns2 nam
cd simulation
ns agriculture_network.tcl
awk -f analyze.awk agriculture_network.tr
python analyze.py sample_traces/high_traffic.tr
```
On Windows without native `ns` installed, the web UI detects `ns2_installed = false` and runs `simulation/analyze.py` on the precomputed trace files in `simulation/sample_traces/`.

---

## 10. Running Automated Tests

```powershell
python -m pytest -v
```

The test suite (`48` tests across `8` test modules in `tests/`) verifies:
- End-to-end packet lifecycle, TTL expiration, and CRC error rejection before decryption
- Leaky Bucket queue admission, timed drain, overflow drops, bounded Packet Loss %, and zero idle-credit accumulation
- Byte stuffing (including special characters `~` and `}`) and Character Count framing/deframing
- AES-256-CBC round-trip encryption, IV uniqueness, corrupted ciphertext rejection, and key fingerprint safety
- Dijkstra shortest-path routing, dynamic link cost switching, and link failure rerouting
- Mathematical throughput and packet loss calculations
- All 13 Flask HTML pages and REST API validation / error handling

---

## 11. API Endpoint Documentation

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/state` | Returns full synchronized simulation state (`metrics`, `leaky_bucket`, `topology`, `server_telemetry`, `recent_packets`, `charts_data`). |
| `POST` | `/api/packet/generate` | Generates and routes one packet (`sensor_id`, `force_crc_error`, `framing_method`, `priority`). |
| `POST` | `/api/packet/batch` | Dispatches a burst of `1..100` packets (`count`, `sensor_id`, `framing_method`, `priority`). |
| `POST` | `/api/simulation/start` | Starts continuous background packet generation thread. |
| `POST` | `/api/simulation/stop` | Pauses background packet generation thread cleanly. |
| `POST` | `/api/simulation/reset` | Resets simulation counters, queues, topology costs/links, and telemetry baseline. |
| `POST` | `/api/simulation/configure` | Updates `packet_rate` (`0.1..20.0`), `bucket_capacity` (`1..100`), `leak_rate` (`0.01..50.0`), and `framing_method`. |
| `POST` | `/api/topology/link/cost` | Updates link cost (`u`, `v`, `cost` in `1..100`). |
| `POST` | `/api/topology/link/status` | Toggles link active/down (`u`, `v`, `active`). |
| `GET` | `/api/routing/paths` | Computes Dijkstra shortest path and all candidate routes (`?source=SOIL_1&destination=SERVER`). |
| `POST` | `/api/framing/test` | Executes framing and deframing test (`payload`, `method`). |
| `POST` | `/api/crc/test` | Computes/verifies CRC-16-CCITT with optional bit error injection (`text`, `inject_error`). |
| `POST` | `/api/encryption/test` | Tests AES-256-CBC encrypt/decrypt and optional ciphertext corruption (`plaintext`, `action`, `corrupt_ciphertext`). |
| `GET` | `/api/telemetry/history` | Fetches persisted sensor readings from SQLite (`?limit=20`). |
| `GET` | `/api/logs` | Fetches recent simulation events from SQLite (`?limit=100`). |
| `GET` | `/api/packet/<packet_id>` | Fetches full lifecycle inspection data for a packet (in-memory with SQLite fallback). |
| `GET` | `/api/ns2/status` | Reports native `ns` binary availability and sample trace experiments. |
| `POST` | `/api/ns2/analyze` | Parses a `.tr` NS-2 trace file (`trace_file`). |
| `POST` | `/api/ns2/run` | Executes a `.tcl` script natively if `ns` is installed; otherwise returns installation instructions. |
| `GET` | `/api/ns2/tcl/<filename>` | Returns source contents of `.tcl`, `.awk`, or `.py` scripts in `simulation/`. |
| `GET` | `/download-pptx` | Downloads the generated `Smart_Agriculture_IoT_Network.pptx` presentation. |

---

## 12. Project Folder Structure

```text
smart-agriculture-iot/
├── app.py                        # Flask server and REST API
├── generate_presentation.py      # 7-slide PPTX generator script
├── Smart_Agriculture_IoT_Network.pptx
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── algorithms/
│   ├── crc.py                    # CRC-16-CCITT checksum & error injection
│   ├── encryption.py             # AES-256-CBC cipher manager
│   ├── framing.py                # Byte Stuffing & Character Count framing
│   ├── leaky_bucket.py           # Leaky Bucket congestion control
│   ├── metrics.py                # Throughput & packet loss engine
│   ├── packet.py                 # Sensor generators & Packet model
│   └── routing.py                # Weighted graph & Dijkstra router
├── data/
│   └── sample_sensor_data.json   # Reference agronomic dataset
├── database/
│   └── db.py                     # SQLite persistence layer
├── network/
│   ├── node.py                   # Network node model
│   ├── simulator.py              # Central 13-stage lifecycle orchestrator
│   └── topology.py               # Default 10-node mesh topology
├── simulation/
│   ├── agriculture_network.tcl   # Full NS-2 simulation script
│   ├── low_traffic.tcl / medium_traffic.tcl / high_traffic.tcl
│   ├── analyze.awk / analyze.py  # NS-2 trace analyzers
│   ├── generate_sample_traces.py # Sample trace generator
│   └── sample_traces/            # Precomputed .tr benchmark files
├── static/
│   ├── css/style.css
│   └── js/                       # main.js, dashboard.js, topology.js, charts.js, chart.min.js
├── templates/                    # 13 Jinja2 views + base.html
└── tests/                        # Pytest suite (48 tests across 8 modules)
```

---

## 13. Screenshots

*Add screenshots of the running local dashboard before or after repository upload:*

- `[Placeholder: Dashboard Overview — Live KPIs, Topology Mini-View & Event Log]`
- `[Placeholder: Interactive Network Topology & Dijkstra Path Animation]`
- `[Placeholder: Leaky Bucket Congestion Control & Buffer Overflow Demo]`
- `[Placeholder: Deep Packet Inspector & NS-2 Trace Analysis]`

---

## 14. Limitations and Future Enhancements

1. **Unauthenticated Encryption Mode (AES-256-CBC):** The current security layer uses AES-256-CBC with PKCS7 padding, which provides confidentiality only and does **not** provide cryptographic authenticated integrity against intentional ciphertext modification (CRC-16 at Layer 2 detects accidental bit flips, not malicious tampering). Upgrading to **AES-256-GCM** or adding **HMAC-SHA256** (Encrypt-then-MAC) is recommended for production deployments.
2. **Native NS-2 Execution on Windows:** Native `ns` binaries are designed for Linux/Unix environments. On Windows 11 without WSL/NS-2 installed, the application analyzes authentic precomputed `.tr` trace files via `simulation/analyze.py` and honestly reports that native `ns` is unavailable.
3. **Synchronous Multi-Hop Transit in Python Simulator:** After Leaky Bucket admission queues the packet metadata in the time-drained bucket buffer, multi-hop delivery is evaluated synchronously so interactive UI actions and tests receive immediate packet outcomes; a future discrete-event queue worker could asynchronously drain and forward queued frames at exact `1 / leak_rate` intervals.
4. **Partial SQLite Table Usage:** Tables `nodes`, `transmissions`, and `network_metrics` are initialized in `database/db.py` for schema completeness alongside `packets`, `sensor_data`, and `packet_events`, which are actively written during runtime.
