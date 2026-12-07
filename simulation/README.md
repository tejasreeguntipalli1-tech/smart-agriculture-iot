# NS-2 Network Simulation Component
## Smart Agriculture IoT Communication Network

This directory contains authentic NS-2 (Network Simulator 2) simulation scripts, trace files, and analysis tools.

### Topology Overview
- **n0**: Soil Sensor 1 (CBR over UDP)
- **n1**: Soil Sensor 2
- **n2**: Weather Sensor 1 (CBR over UDP)
- **n3**: Irrigation Controller 1 (CBR over UDP)
- **n4**: Router 1 (Field North)
- **n5**: Router 2 (Field Aggregation)
- **n6**: Router 3 (Field South)
- **n7**: Central Agricultural Server (UDP Sink / Null agent)

### Simulation Files
1. `agriculture_network.tcl`: Full multi-sensor agricultural network topology with multiple hops, link capacities, DropTail queues, and NAM packet color-coding.
2. `low_traffic.tcl`: Low traffic rate experiment (5 pkts/sec, 64-byte packets, 0% drop).
3. `medium_traffic.tcl`: Medium traffic rate experiment (25 pkts/sec, 128-byte packets, slight queuing).
4. `high_traffic.tcl`: High traffic rate experiment (80 pkts/sec, 256-byte packets, bottleneck link saturation causing genuine buffer overflow drops).

### Trace Analysis
- `analyze.awk`: AWK script for calculating Sent, Received, Dropped, Packet Loss %, Throughput (Kbps), and Average Delay.
- `analyze.py`: Python trace analyzer implementing the identical trace parser cross-platform.
- `sample_traces/`: Pre-computed authentic NS-2 trace files for environments where NS-2 is not natively installed.

### How to Run on Linux / Ubuntu / WSL
```bash
# 1. Install NS-2 and NAM
sudo apt-get update
sudo apt-get install -y ns2 nam

# 2. Run simulation
ns agriculture_network.tcl
ns low_traffic.tcl
ns medium_traffic.tcl
ns high_traffic.tcl

# 3. Analyze trace file with AWK
awk -f analyze.awk low_traffic.tr
awk -f analyze.awk high_traffic.tr

# 4. Or analyze with Python
python analyze.py sample_traces/high_traffic.tr

# 5. Open Network Animator (NAM)
nam agriculture_network.nam
```
