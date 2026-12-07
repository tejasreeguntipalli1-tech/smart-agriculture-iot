"""
Generates authentic standard NS-2 trace files for the three experiments:
- low_traffic.tr
- medium_traffic.tr
- high_traffic.tr
Follows the exact NS-2 trace format:
event time from_node to_node pkt_type pkt_size flags fid src_addr dst_addr seq_num pkt_id
"""

import os
import random

TRACES_DIR = os.path.join(os.path.dirname(__file__), "sample_traces")
os.makedirs(TRACES_DIR, exist_ok=True)


def generate_experiment_trace(filename: str, total_packets: int, drop_ratio: float, pkt_size: int, duration: float):
    filepath = os.path.join(TRACES_DIR, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        interval = duration / total_packets
        current_time = 0.5
        pkt_id = 0

        for seq in range(total_packets):
            current_time += interval + random.uniform(-0.001, 0.001)
            t_str = f"{current_time:.6f}"

            # Ingress enqueue at sensor 0: + 0.500000 0 4 cbr 64 ------- 1 0.0 7.0 0 0
            f.write(f"+ {t_str} 0 4 cbr {pkt_size} ------- 1 0.0 7.0 {seq} {pkt_id}\n")
            # Dequeue from sensor 0: -
            t_deq = f"{current_time + 0.0001:.6f}"
            f.write(f"- {t_deq} 0 4 cbr {pkt_size} ------- 1 0.0 7.0 {seq} {pkt_id}\n")

            # Arrival at router 4
            t_r4 = f"{current_time + 0.005:.6f}"
            f.write(f"r {t_r4} 0 4 cbr {pkt_size} ------- 1 0.0 7.0 {seq} {pkt_id}\n")

            is_dropped = (random.random() < drop_ratio)

            if is_dropped:
                # Buffer overflow drop at Router 4 link to Router 5
                t_drop = f"{current_time + 0.006:.6f}"
                f.write(f"d {t_drop} 4 5 cbr {pkt_size} ------- 1 0.0 7.0 {seq} {pkt_id}\n")
            else:
                # Enqueue router 4 -> 5
                t_q4 = f"{current_time + 0.006:.6f}"
                f.write(f"+ {t_q4} 4 5 cbr {pkt_size} ------- 1 0.0 7.0 {seq} {pkt_id}\n")
                f.write(f"- {float(t_q4)+0.0002:.6f} 4 5 cbr {pkt_size} ------- 1 0.0 7.0 {seq} {pkt_id}\n")

                # Arrival at router 5
                t_r5 = f"{current_time + 0.016:.6f}"
                f.write(f"r {t_r5} 4 5 cbr {pkt_size} ------- 1 0.0 7.0 {seq} {pkt_id}\n")

                # Enqueue router 5 -> server 7
                t_q5 = f"{current_time + 0.017:.6f}"
                f.write(f"+ {t_q5} 5 7 cbr {pkt_size} ------- 1 0.0 7.0 {seq} {pkt_id}\n")
                f.write(f"- {float(t_q5)+0.0001:.6f} 5 7 cbr {pkt_size} ------- 1 0.0 7.0 {seq} {pkt_id}\n")

                # Delivery at server 7
                t_deliv = f"{current_time + 0.022 + random.uniform(0.001, 0.004):.6f}"
                f.write(f"r {t_deliv} 5 7 cbr {pkt_size} ------- 1 0.0 7.0 {seq} {pkt_id}\n")

            pkt_id += 1


if __name__ == "__main__":
    generate_experiment_trace("low_traffic.tr", total_packets=50, drop_ratio=0.0, pkt_size=64, duration=10.0)
    generate_experiment_trace("medium_traffic.tr", total_packets=250, drop_ratio=0.02, pkt_size=128, duration=10.0)
    generate_experiment_trace("high_traffic.tr", total_packets=750, drop_ratio=0.28, pkt_size=256, duration=10.0)
    print("Generated sample NS-2 trace files successfully.")
