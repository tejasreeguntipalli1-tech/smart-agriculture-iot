"""
Smart Agriculture IoT Communication Network
Main Flask Application Server
Provides REST API endpoints and web interface for the complete CNIP simulation.
"""

import os
import json
import math
import shutil
import subprocess
from flask import Flask, render_template, request, jsonify, send_file
from network.simulator import NetworkSimulator
from algorithms.framing import frame_payload, deframe_payload, FramingError
from algorithms.crc import CRC16CCITT
from algorithms.encryption import AES256Manager, CryptoError
from simulation.analyze import analyze_trace_file
from database.db import get_recent_events, get_all_packets_db, get_recent_sensor_data

app = Flask(__name__)
sim = NetworkSimulator.get_instance()

VALID_SENSORS = {"SOIL_1", "SOIL_2", "WEATHER_1", "WEATHER_2", "IRRIG_1"}
VALID_FRAMING_METHODS = {"byte_stuffing", "character_count"}
VALID_PRIORITIES = {"NORMAL", "HIGH"}

SIMULATION_DIR = os.path.join(os.path.dirname(__file__), "simulation")
SAMPLE_TRACES_DIR = os.path.join(SIMULATION_DIR, "sample_traces")


# ==============================================================================
# WEB PAGE ROUTES (13 SECTIONS)
# ==============================================================================

@app.route('/')
@app.route('/dashboard')
def dashboard():
    return render_template('index.html', title="Dashboard", active_page="dashboard")


@app.route('/topology')
def topology():
    return render_template('topology.html', title="Network Topology", active_page="topology")


@app.route('/sensor-data')
def sensor_data():
    return render_template('sensor_data.html', title="Sensor Data", active_page="sensor_data")


@app.route('/packets')
def packets():
    return render_template('packets.html', title="Packet Transmission", active_page="packets")


@app.route('/framing')
def framing():
    return render_template('framing.html', title="Framing & CRC", active_page="framing")


@app.route('/encryption')
def encryption():
    return render_template('encryption.html', title="AES Encryption", active_page="encryption")


@app.route('/routing')
def routing():
    return render_template('routing.html', title="Routing Visualizer", active_page="routing")


@app.route('/leaky-bucket')
def leaky_bucket():
    return render_template('leaky_bucket.html', title="Leaky Bucket Congestion Control", active_page="leaky_bucket")


@app.route('/metrics')
def metrics():
    return render_template('metrics.html', title="Network Metrics", active_page="metrics")


@app.route('/ns2')
def ns2():
    ns_installed = shutil.which('ns') is not None
    return render_template('ns2.html', title="NS-2 Simulation", active_page="ns2", ns_installed=ns_installed)


@app.route('/logs')
def logs():
    return render_template('logs.html', title="Simulation Logs", active_page="logs")


@app.route('/inspector')
@app.route('/inspector/<packet_id>')
def inspector(packet_id=None):
    return render_template('inspector.html', title="Packet Inspector", active_page="inspector", packet_id=packet_id)


@app.route('/about')
def about():
    return render_template('about.html', title="About / CNIP Concepts", active_page="about")


# ==============================================================================
# REST API ENDPOINTS
# ==============================================================================

@app.route('/api/state', methods=['GET'])
def get_state():
    """Returns single source of truth simulation state."""
    return jsonify(sim.get_state())


@app.route('/api/packet/generate', methods=['POST'])
def generate_packet():
    """Generates and routes a single packet."""
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"success": False, "error": "Invalid JSON object payload"}), 400

    sensor_id = data.get('sensor_id', 'SOIL_1')
    if sensor_id not in VALID_SENSORS:
        return jsonify({"success": False, "error": f"Invalid sensor_id '{sensor_id}'. Must be one of {sorted(VALID_SENSORS)}"}), 400

    force_crc_error = bool(data.get('force_crc_error', False))
    framing_override = data.get('framing_method')
    if framing_override is not None and framing_override not in VALID_FRAMING_METHODS:
        return jsonify({"success": False, "error": f"Invalid framing_method '{framing_override}'"}), 400

    priority = str(data.get('priority', 'NORMAL')).upper()
    if priority not in VALID_PRIORITIES:
        return jsonify({"success": False, "error": f"Invalid priority '{priority}'"}), 400

    pkt_record = sim.generate_single_packet(
        sensor_id=sensor_id,
        force_crc_error=force_crc_error,
        framing_override=framing_override,
        priority=priority
    )
    return jsonify({"success": True, "packet": pkt_record})


@app.route('/api/packet/batch', methods=['POST'])
def generate_batch():
    """Generates a batch of packets in quick succession."""
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"success": False, "error": "Invalid JSON object payload"}), 400

    try:
        count = int(data.get('count', 10))
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "Parameter 'count' must be an integer"}), 400

    if count < 1 or count > 100:
        return jsonify({"success": False, "error": "Parameter 'count' must be between 1 and 100"}), 400

    sensor_id = data.get('sensor_id')
    if sensor_id is not None and sensor_id not in VALID_SENSORS:
        return jsonify({"success": False, "error": f"Invalid sensor_id '{sensor_id}'"}), 400

    framing_override = data.get('framing_method')
    if framing_override is not None and framing_override not in VALID_FRAMING_METHODS:
        return jsonify({"success": False, "error": f"Invalid framing_method '{framing_override}'"}), 400

    priority = str(data.get('priority', 'NORMAL')).upper()
    if priority not in VALID_PRIORITIES:
        return jsonify({"success": False, "error": f"Invalid priority '{priority}'"}), 400

    results = sim.generate_batch(
        count=count,
        sensor_id=sensor_id,
        framing_override=framing_override,
        priority=priority
    )
    return jsonify({"success": True, "count": len(results), "packets": results})


@app.route('/api/simulation/start', methods=['POST'])
def start_simulation():
    sim.start_simulation()
    return jsonify({"success": True, "is_running": sim.is_running})


@app.route('/api/simulation/stop', methods=['POST'])
def stop_simulation():
    sim.stop_simulation()
    return jsonify({"success": True, "is_running": sim.is_running})


@app.route('/api/simulation/reset', methods=['POST'])
def reset_simulation():
    sim.reset()
    return jsonify({"success": True, "state": sim.get_state()})


@app.route('/api/simulation/configure', methods=['POST'])
def configure_simulation():
    """Updates simulation settings dynamically."""
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"success": False, "error": "Invalid JSON object payload"}), 400

    if 'packet_rate' in data:
        try:
            rate = float(data['packet_rate'])
            if math.isnan(rate) or math.isinf(rate) or rate <= 0 or rate > 20.0:
                return jsonify({"success": False, "error": "packet_rate must be between 0.1 and 20.0"}), 400
            sim.packet_rate_per_sec = max(0.1, rate)
        except (ValueError, TypeError):
            return jsonify({"success": False, "error": "Invalid packet_rate value"}), 400

    if 'framing_method' in data:
        method = data['framing_method']
        if method not in VALID_FRAMING_METHODS:
            return jsonify({"success": False, "error": f"Invalid framing_method '{method}'"}), 400
        sim.framing_method = method

    cap = None
    leak = None
    if 'bucket_capacity' in data and data['bucket_capacity'] is not None:
        try:
            cap = int(data['bucket_capacity'])
            if cap < 1 or cap > 100:
                return jsonify({"success": False, "error": "bucket_capacity must be between 1 and 100"}), 400
        except (ValueError, TypeError):
            return jsonify({"success": False, "error": "Invalid bucket_capacity value"}), 400

    if 'leak_rate' in data and data['leak_rate'] is not None:
        try:
            leak = float(data['leak_rate'])
            if math.isnan(leak) or math.isinf(leak) or leak <= 0 or leak > 50.0:
                return jsonify({"success": False, "error": "leak_rate must be between 0.01 and 50.0"}), 400
        except (ValueError, TypeError):
            return jsonify({"success": False, "error": "Invalid leak_rate value"}), 400

    if cap is not None or leak is not None:
        sim.leaky_bucket.set_parameters(capacity=cap, leak_rate=leak)

    return jsonify({"success": True, "state": sim.get_state()})


@app.route('/api/topology/link/cost', methods=['POST'])
def update_link_cost():
    """Updates cost of a network link."""
    data = request.get_json(silent=True) or {}
    u = data.get('u')
    v = data.get('v')
    if not u or not v:
        return jsonify({"success": False, "error": "Missing node parameters"}), 400
    if u not in sim.topology.graph.adj or v not in sim.topology.graph.adj.get(u, {}):
        return jsonify({"success": False, "error": f"Link ({u} - {v}) does not exist in topology"}), 404

    try:
        cost = int(data.get('cost', 1))
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "Link cost must be an integer"}), 400
    if cost < 1 or cost > 100:
        return jsonify({"success": False, "error": "Link cost must be between 1 and 100"}), 400

    sim.topology.update_link_cost(u, v, cost)
    return jsonify({"success": True, "message": f"Link ({u} - {v}) cost set to {cost}"})


@app.route('/api/topology/link/status', methods=['POST'])
def toggle_link_status():
    """Simulates link failure or link recovery."""
    data = request.get_json(silent=True) or {}
    u = data.get('u')
    v = data.get('v')
    if not u or not v:
        return jsonify({"success": False, "error": "Missing node parameters"}), 400
    if u not in sim.topology.graph.adj or v not in sim.topology.graph.adj.get(u, {}):
        return jsonify({"success": False, "error": f"Link ({u} - {v}) does not exist in topology"}), 404

    raw_active = data.get('active', True)
    if isinstance(raw_active, str):
        active = raw_active.strip().lower() in ("true", "1", "yes")
    else:
        active = bool(raw_active)

    sim.topology.set_link_status(u, v, active)
    status_str = "ACTIVE" if active else "DOWN (FAILED)"
    return jsonify({"success": True, "message": f"Link ({u} - {v}) status set to {status_str}"})


@app.route('/api/routing/paths', methods=['GET'])
def get_routing_paths():
    """Returns shortest path and all alternative paths for comparison."""
    source = request.args.get('source', 'SOIL_1')
    destination = request.args.get('destination', 'SERVER')
    try:
        shortest = sim.topology.find_route(source, destination)
        all_paths = sim.topology.get_all_routes(source, destination)
        return jsonify({
            "success": True,
            "source": source,
            "destination": destination,
            "shortest_path": shortest,
            "all_paths": all_paths
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route('/api/framing/test', methods=['POST'])
def test_framing():
    """Workbench test for framing algorithms."""
    data = request.get_json(silent=True) or {}
    payload = data.get('payload', 'TEMP=32.5;HUM=68')
    method = data.get('method', 'byte_stuffing')

    if not isinstance(payload, str):
        return jsonify({"success": False, "error": "Parameter 'payload' must be a string"}), 400
    if method not in VALID_FRAMING_METHODS:
        return jsonify({"success": False, "error": f"Invalid framing method '{method}'"}), 400

    try:
        framed = frame_payload(payload, method=method)
    except FramingError as fe:
        return jsonify({"success": False, "error": str(fe)}), 400

    try:
        deframe_res = deframe_payload(framed['framed_payload'], method=method)
        deframe_success = True
        deframe_error = None
    except Exception as e:
        deframe_success = False
        deframe_error = str(e)
        deframe_res = {}

    return jsonify({
        "success": True,
        "framed": framed,
        "deframe_success": deframe_success,
        "deframe_error": deframe_error,
        "deframe_res": deframe_res
    })


@app.route('/api/crc/test', methods=['POST'])
def test_crc():
    """Workbench test for CRC-16 and error injection."""
    data = request.get_json(silent=True) or {}
    text = data.get('text', 'TEMP=32.5;HUM=68')
    if not isinstance(text, str):
        return jsonify({"success": False, "error": "Parameter 'text' must be a string"}), 400
    inject_error = bool(data.get('inject_error', False))

    crc_hex = CRC16CCITT.compute_hex(text)
    division_steps = CRC16CCITT.get_division_sample(text[:4] if len(text) >= 4 else text)

    transmitted_text = text
    corrupted_info = None

    if inject_error:
        transmitted_text, corrupted_info = CRC16CCITT.inject_error(text)

    is_valid, recalculation_hex = CRC16CCITT.verify(transmitted_text, crc_hex)

    return jsonify({
        "original_text": text,
        "transmitted_text": transmitted_text,
        "computed_crc": crc_hex,
        "recalculated_crc": recalculation_hex,
        "is_valid": is_valid,
        "error_injected": inject_error,
        "corruption_details": corrupted_info,
        "division_sample": division_steps
    })


@app.route('/api/telemetry/history', methods=['GET'])
def get_telemetry_history():
    """Returns recent recorded sensor telemetry readings from SQLite database."""
    try:
        limit = max(1, min(500, int(request.args.get('limit', 20))))
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "Parameter 'limit' must be an integer"}), 400
    history = get_recent_sensor_data(limit=limit)
    return jsonify({"success": True, "history": history})


@app.route('/api/encryption/test', methods=['POST'])
def test_encryption():
    """Workbench test for AES-256 encryption."""
    data = request.get_json(silent=True) or {}
    plaintext = data.get('plaintext', '{"sensor_id":"SOIL_1","moisture":34.2}')
    action = data.get('action', 'both')
    corrupt_cipher = bool(data.get('corrupt_ciphertext', False))
    ciphertext_in = data.get('ciphertext')

    if action in ('encrypt', 'both') and not isinstance(plaintext, str):
        return jsonify({"success": False, "error": "Parameter 'plaintext' must be a string"}), 400

    if action == 'encrypt':
        try:
            enc_res = AES256Manager.encrypt(plaintext)
            return jsonify({"success": True, "plaintext": plaintext, "encryption": enc_res})
        except CryptoError as ce:
            return jsonify({"success": False, "error": str(ce)}), 400

    if action == 'decrypt':
        raw_cipher = ciphertext_in if isinstance(ciphertext_in, str) else ""
        if corrupt_cipher and raw_cipher:
            idx = max(0, len(raw_cipher) - 5)
            while idx > 0 and raw_cipher[idx] == '=':
                idx -= 1
            raw_cipher = raw_cipher[:idx] + ('Z' if raw_cipher[idx] != 'Z' else 'X') + raw_cipher[idx + 1:]
        try:
            dec_res = AES256Manager.decrypt(raw_cipher)
            return jsonify({"success": True, "ciphertext": raw_cipher, "decryption": dec_res, "error": None})
        except CryptoError as e:
            return jsonify({"success": False, "ciphertext": raw_cipher, "decryption": None, "error": str(e)}), 400

    # Default: both encrypt and decrypt
    try:
        enc_res = AES256Manager.encrypt(plaintext)
    except CryptoError as ce:
        return jsonify({"success": False, "error": str(ce)}), 400

    cipher_to_decrypt = enc_res['ciphertext_b64']
    if corrupt_cipher:
        # Corrupt the final ciphertext block (before base64 '=' padding) to test PKCS7 validation
        chars = list(cipher_to_decrypt)
        idx = max(0, len(chars) - 5)
        while idx > 0 and chars[idx] == '=':
            idx -= 1
        chars[idx] = 'Z' if chars[idx] != 'Z' else 'X'
        cipher_to_decrypt = "".join(chars)

    try:
        dec_res = AES256Manager.decrypt(cipher_to_decrypt)
        match = (plaintext == dec_res['recovered_plaintext'])
        error = None if match else "Plaintext mismatch: CBC without MAC does not provide cryptographic authentication."
        success = match
    except CryptoError as e:
        dec_res = {"recovered_plaintext": "[DECRYPTION FAILED - CORRUPTED CIPHERTEXT / INVALID PADDING]"}
        match = False
        error = str(e)
        success = False

    return jsonify({
        "success": success,
        "plaintext": plaintext,
        "encryption": enc_res,
        "decryption": dec_res,
        "match": match,
        "corrupted": corrupt_cipher,
        "authenticated_encryption": False,
        "error": error
    })


@app.route('/api/logs', methods=['GET'])
def get_logs():
    try:
        limit = max(1, min(500, int(request.args.get('limit', 100))))
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "Parameter 'limit' must be an integer"}), 400
    events = get_recent_events(limit=limit)
    return jsonify({"events": events})


@app.route('/api/packet/<packet_id>', methods=['GET'])
def get_packet(packet_id):
    pkt = sim.packets.get(packet_id)
    if pkt:
        return jsonify(pkt.to_dict())

    # Fallback to DB with normalized fields matching Packet.to_dict()
    all_pkts = get_all_packets_db(limit=200)
    for p in all_pkts:
        if p.get('packet_id') == packet_id:
            try:
                route_list = json.loads(p.get('route_json') or '[]')
            except Exception:
                route_list = []
            p['route'] = route_list
            p['hops'] = p.get('hops', [])
            p['is_encrypted'] = bool(p.get('is_encrypted'))
            p['error_injected'] = bool(p.get('error_injected'))
            p['timestamps'] = {
                'created': p.get('created_at'),
                'delivered': p.get('delivered_at')
            }
            return jsonify(p)

    return jsonify({"error": f"Packet '{packet_id}' not found"}), 404


@app.route('/api/ns2/status', methods=['GET'])
def ns2_status():
    ns_installed = shutil.which('ns') is not None
    return jsonify({
        "ns2_installed": ns_installed,
        "ns2_version": "NS-2.35" if ns_installed else None,
        "sample_traces_available": os.path.exists(SAMPLE_TRACES_DIR),
        "available_experiments": [
            {"id": "low", "name": "Experiment 1: Low Traffic", "file": "low_traffic.tr", "tcl": "low_traffic.tcl"},
            {"id": "medium", "name": "Experiment 2: Medium Traffic", "file": "medium_traffic.tr", "tcl": "medium_traffic.tcl"},
            {"id": "high", "name": "Experiment 3: High Traffic (Congestion)", "file": "high_traffic.tr", "tcl": "high_traffic.tcl"}
        ]
    })


@app.route('/api/ns2/analyze', methods=['POST'])
def ns2_analyze():
    """Analyzes a selected trace file."""
    data = request.get_json(silent=True) or {}
    raw_file = data.get('trace_file', 'high_traffic.tr')
    if not isinstance(raw_file, str) or not raw_file.strip():
        return jsonify({"success": False, "error": "Invalid trace_file parameter"}), 400

    safe_file = os.path.basename(raw_file)
    if not safe_file.endswith('.tr'):
        return jsonify({"success": False, "error": "Only .tr NS-2 trace files are supported"}), 400

    target_path = os.path.join(SAMPLE_TRACES_DIR, safe_file)
    if not os.path.exists(target_path):
        target_path = os.path.join(SIMULATION_DIR, safe_file)

    if not os.path.exists(target_path):
        return jsonify({"success": False, "error": f"Trace file '{safe_file}' not found."}), 404

    results = analyze_trace_file(target_path)
    return jsonify({"success": True, "results": results})


@app.route('/api/ns2/run', methods=['POST'])
def ns2_run():
    """Runs NS-2 script if installed, or explicitly informs user if not."""
    ns_binary = shutil.which('ns')
    if not ns_binary:
        return jsonify({
            "success": False,
            "installed": False,
            "message": "NS-2 is not available in the current environment.",
            "instructions": "To run native NS-2 on Linux or WSL: sudo apt-get install ns2 nam, then execute 'ns <script>.tcl'."
        }), 200

    data = request.get_json(silent=True) or {}
    raw_tcl = data.get('tcl_file', 'agriculture_network.tcl')
    if not isinstance(raw_tcl, str):
        return jsonify({"success": False, "error": "Invalid tcl_file parameter"}), 400

    safe_tcl = os.path.basename(raw_tcl)
    if not safe_tcl.endswith('.tcl'):
        return jsonify({"success": False, "error": "Only .tcl scripts are permitted"}), 400

    tcl_path = os.path.join(SIMULATION_DIR, safe_tcl)
    if not os.path.exists(tcl_path):
        return jsonify({"success": False, "installed": True, "error": f"TCL script '{safe_tcl}' not found"}), 404

    try:
        proc = subprocess.run([ns_binary, tcl_path], cwd=SIMULATION_DIR, capture_output=True, text=True, timeout=30)
        return jsonify({
            "success": proc.returncode == 0,
            "installed": True,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "returncode": proc.returncode
        })
    except Exception as e:
        return jsonify({"success": False, "installed": True, "error": str(e)}), 500


@app.route('/api/ns2/tcl/<filename>', methods=['GET'])
def get_tcl_source(filename):
    """Returns the raw TCL code for inspection."""
    safe_name = os.path.basename(filename)
    path = os.path.join(SIMULATION_DIR, safe_name)
    if os.path.exists(path) and (safe_name.endswith('.tcl') or safe_name.endswith('.awk') or safe_name.endswith('.py')):
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        return jsonify({"filename": safe_name, "content": content})
    return jsonify({"error": "File not found"}), 404


@app.route('/download-pptx')
def download_pptx():
    """Serves the generated academic presentation file."""
    pptx_path = os.path.join(os.path.dirname(__file__), "Smart_Agriculture_IoT_Network.pptx")
    if os.path.exists(pptx_path):
        return send_file(pptx_path, as_attachment=True, download_name="Smart_Agriculture_IoT_Network.pptx")
    return jsonify({"error": "Presentation file not found"}), 404


if __name__ == '__main__':
    # Initialize DB and start Flask server
    host = os.environ.get('FLASK_HOST', '127.0.0.1')
    try:
        port = int(os.environ.get('FLASK_PORT', '5000'))
    except ValueError:
        port = 5000
    print("Starting Smart Agriculture IoT Network Server...")
    app.run(host=host, port=port, debug=False)
