"""
Integration Tests for Flask Web Application and REST Endpoints
Ensures every page and API endpoint functions with status 200 and valid JSON/HTML.
"""

import json
import pytest
from app import app
from network.simulator import NetworkSimulator


@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


def test_all_13_web_pages_render(client):
    """Verify all 13 required pages load successfully."""
    endpoints = [
        '/',
        '/dashboard',
        '/topology',
        '/sensor-data',
        '/packets',
        '/framing',
        '/encryption',
        '/routing',
        '/leaky-bucket',
        '/metrics',
        '/ns2',
        '/logs',
        '/inspector',
        '/about'
    ]
    for ep in endpoints:
        resp = client.get(ep)
        assert resp.status_code == 200, f"Endpoint {ep} failed with status {resp.status_code}"
        assert b"AGRI-IoT NET" in resp.data


def test_api_state(client):
    resp = client.get('/api/state')
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert "metrics" in data
    assert "leaky_bucket" in data
    assert "topology" in data
    assert "server_telemetry" in data


def test_api_packet_generate_and_inspect(client):
    resp = client.post('/api/packet/generate', json={"sensor_id": "SOIL_1"})
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert data["success"] is True
    pkt_id = data["packet"]["packet_id"]

    # Check inspection endpoint
    insp_resp = client.get(f'/api/packet/{pkt_id}')
    assert insp_resp.status_code == 200
    insp_data = json.loads(insp_resp.data)
    assert insp_data["packet_id"] == pkt_id
    assert insp_data["status"] == "DELIVERED"


def test_api_packet_batch(client):
    resp = client.post('/api/packet/batch', json={"count": 5, "sensor_id": "WEATHER_1"})
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert data["success"] is True
    assert data["count"] == 5


def test_api_routing_paths(client):
    resp = client.get('/api/routing/paths?source=SOIL_1&destination=SERVER')
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert data["success"] is True
    assert len(data["shortest_path"]["path"]) >= 3
    assert len(data["all_paths"]) >= 1


def test_api_framing_test(client):
    resp = client.post('/api/framing/test', json={"payload": "TEST_DATA~XYZ", "method": "byte_stuffing"})
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert data["deframe_success"] is True
    assert data["deframe_res"]["reconstructed_payload"] == "TEST_DATA~XYZ"


def test_api_crc_test(client):
    resp = client.post('/api/crc/test', json={"text": "TEMP=32.0", "inject_error": False})
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert data["is_valid"] is True

    # Test with injected error
    resp_err = client.post('/api/crc/test', json={"text": "TEMP=32.0", "inject_error": True})
    data_err = json.loads(resp_err.data)
    assert data_err["is_valid"] is False


def test_api_encryption_test(client):
    resp = client.post('/api/encryption/test', json={"plaintext": "SECRET_FARM_DATA"})
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert data["match"] is True
    assert data["decryption"]["recovered_plaintext"] == "SECRET_FARM_DATA"


def test_api_ns2_analyze_and_status(client):
    resp_st = client.get('/api/ns2/status')
    assert resp_st.status_code == 200
    st_data = json.loads(resp_st.data)
    assert "ns2_installed" in st_data

    # Test analyze on high_traffic.tr
    resp_an = client.post('/api/ns2/analyze', json={"trace_file": "high_traffic.tr"})
    assert resp_an.status_code == 200
    an_data = json.loads(resp_an.data)
    assert an_data["success"] is True
    assert an_data["results"]["packets_sent"] > 0
    assert an_data["results"]["packets_dropped"] > 0


def test_api_packet_batch_random_sensor(client):
    """Verify batch packet generation works without specified sensor_id (exercises random.choice)."""
    resp = client.post('/api/packet/batch', json={"count": 5})
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert data["success"] is True
    assert data["count"] == 5


def test_api_telemetry_history(client):
    """Verify telemetry history endpoint returns persistent sensor readings."""
    # Generate packet to seed telemetry
    client.post('/api/packet/generate', json={"sensor_id": "SOIL_1"})
    resp = client.get('/api/telemetry/history?limit=10')
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert data["success"] is True
    assert isinstance(data["history"], list)
    assert len(data["history"]) >= 1


def test_api_encryption_tamper_detection(client):
    """Verify corrupt ciphertext is flagged and fails decryption safely."""
    resp = client.post('/api/encryption/test', json={"plaintext": "SECRET_DATA", "corrupt_ciphertext": True})
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert data["match"] is False
    assert data["corrupted"] is True
    assert "DECRYPTION FAILED" in data["decryption"]["recovered_plaintext"]


def test_api_topology_link_controls(client):
    """Verify link cost update and failure simulation endpoints."""
    # Update cost
    resp1 = client.post('/api/topology/link/cost', json={"u": "ROUTER_1", "v": "ROUTER_2", "cost": 7})
    assert resp1.status_code == 200
    d1 = json.loads(resp1.data)
    assert d1["success"] is True

    # Toggle status down
    resp2 = client.post('/api/topology/link/status', json={"u": "ROUTER_1", "v": "ROUTER_2", "active": False})
    assert resp2.status_code == 200
    d2 = json.loads(resp2.data)
    assert d2["success"] is True

    # Restore status up
    resp3 = client.post('/api/topology/link/status', json={"u": "ROUTER_1", "v": "ROUTER_2", "active": True})
    assert resp3.status_code == 200

    # Restore original cost
    resp4 = client.post('/api/topology/link/cost', json={"u": "ROUTER_1", "v": "ROUTER_2", "cost": 2})
    assert resp4.status_code == 200


def test_api_simulation_reset_clears_state(client):
    """Verify simulation reset restores clean baseline across queues and metrics."""
    client.post('/api/packet/generate', json={"sensor_id": "SOIL_1"})
    resp = client.post('/api/simulation/reset')
    assert resp.status_code == 200
    d = json.loads(resp.data)
    assert d["success"] is True
    assert d["state"]["metrics"]["packets_generated"] == 0
    assert d["state"]["leaky_bucket"]["current_queue_size"] == 0


def test_api_packet_priority_and_validation(client):
    """Verify priority propagation and strict HTTP 400 validation for invalid inputs."""
    resp_ok = client.post('/api/packet/generate', json={"sensor_id": "IRRIG_1", "priority": "HIGH"})
    assert resp_ok.status_code == 200
    assert json.loads(resp_ok.data)["packet"]["priority"] == "HIGH"

    # Invalid sensor_id
    r1 = client.post('/api/packet/generate', json={"sensor_id": "HACK_NODE"})
    assert r1.status_code == 400

    # Invalid batch count
    r2 = client.post('/api/packet/batch', json={"count": "invalid"})
    assert r2.status_code == 400
    r3 = client.post('/api/packet/batch', json={"count": 500})
    assert r3.status_code == 400

    # Invalid link cost & non-existent link
    r4 = client.post('/api/topology/link/cost', json={"u": "SOIL_1", "v": "SERVER", "cost": 5})
    assert r4.status_code == 404
    r5 = client.post('/api/topology/link/cost', json={"u": "ROUTER_1", "v": "ROUTER_2", "cost": -3})
    assert r5.status_code == 400

    # Invalid framing method
    r6 = client.post('/api/framing/test', json={"payload": "abc", "method": "unknown_method"})
    assert r6.status_code == 400

    # Path traversal attempt in NS-2 analyze
    r7 = client.post('/api/ns2/analyze', json={"trace_file": "../../app.py"})
    assert r7.status_code == 400


def test_api_download_pptx_and_ns2_all_traces(client):
    """Verify PPTX download and all 3 NS-2 sample trace files analyze cleanly."""
    resp_pptx = client.get('/download-pptx')
    assert resp_pptx.status_code == 200
    assert len(resp_pptx.data) > 10000

    for fname in ("low_traffic.tr", "medium_traffic.tr", "high_traffic.tr"):
        resp = client.post('/api/ns2/analyze', json={"trace_file": fname})
        assert resp.status_code == 200
        d = json.loads(resp.data)
        assert d["success"] is True
        assert d["results"]["packets_sent"] > 0

