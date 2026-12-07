"""
NS-2 Trace File Analyzer (Python Implementation)
Replicates and extends the analyze.awk logic to provide cross-platform analysis
of standard NS-2 trace files without requiring awk.
"""

import sys
import json
import os
from typing import Dict, Any, Optional


def analyze_trace_file(trace_filepath: str) -> Dict[str, Any]:
    """
    Parses an authentic NS-2 trace file (.tr).
    Format of each line:
    event time from_node to_node pkt_type pkt_size flags fid src_addr dst_addr seq_num pkt_id
    """
    if not os.path.exists(trace_filepath):
        return {"error": f"Trace file '{trace_filepath}' not found."}

    sent = 0
    received = 0
    dropped = 0
    start_time = float('inf')
    end_time = 0.0
    total_received_bytes = 0
    total_delay = 0.0

    send_times: Dict[str, float] = {}
    dest_node = "7"  # Default central server node ID in agriculture topology

    with open(trace_filepath, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) < 12:
                continue

            event = parts[0]
            try:
                t = float(parts[1])
            except ValueError:
                continue

            from_node = parts[2]
            to_node = parts[3]
            pkt_type = parts[4]
            try:
                pkt_size = int(parts[5])
            except ValueError:
                pkt_size = 64
            pkt_id = parts[11]

            # Ingress transmission count
            if event == "+" and from_node in ("0", "1", "2", "3"):
                sent += 1
                send_times[pkt_id] = t
                if t < start_time:
                    start_time = t

            # Receiver arrival count
            if event == "r" and to_node == dest_node:
                received += 1
                total_received_bytes += pkt_size
                if pkt_id in send_times:
                    total_delay += (t - send_times[pkt_id])
                if t > end_time:
                    end_time = t

            # Packet drops
            if event == "d":
                dropped += 1

    duration = max(0.5, end_time - start_time) if end_time > start_time else 1.0
    throughput_kbps = (total_received_bytes * 8.0) / (duration * 1000.0)
    packet_loss_pct = (dropped * 100.0) / sent if sent > 0 else 0.0
    avg_delay_ms = ((total_delay / received) * 1000.0) if received > 0 else 0.0

    return {
        "file": os.path.basename(trace_filepath),
        "packets_sent": sent,
        "packets_received": received,
        "packets_dropped": dropped,
        "packet_loss_percent": round(packet_loss_pct, 2),
        "simulation_duration_sec": round(duration, 2),
        "throughput_kbps": round(throughput_kbps, 2),
        "average_delay_ms": round(avg_delay_ms, 2),
        "total_bytes_received": total_received_bytes
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python analyze.py <trace_file.tr>")
        sys.exit(1)

    result = analyze_trace_file(sys.argv[1])
    print(json.dumps(result, indent=2))
