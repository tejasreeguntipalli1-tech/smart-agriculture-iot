# ======================================================================
# AWK Trace Analysis Script for NS-2 IoT Agricultural Network
# Usage: awk -f analyze.awk <trace_file.tr>
# ======================================================================

BEGIN {
    sent = 0;
    received = 0;
    dropped = 0;
    start_time = 100000.0;
    end_time = 0.0;
    total_received_bytes = 0;
    total_delay = 0.0;
}

{
    event = $1;
    time = $2;
    from_node = $3;
    to_node = $4;
    pkt_type = $5;
    pkt_size = $6;
    pkt_id = $12;

    # Count packet departure from source sensor nodes (0..3)
    if (event == "+" && (from_node == "0" || from_node == "1" || from_node == "2" || from_node == "3")) {
        sent++;
        send_time[pkt_id] = time;
        if (time < start_time) {
            start_time = time;
        }
    }

    # Count packet reception at destination (Central Server node 7)
    if (event == "r" && to_node == "7") {
        received++;
        total_received_bytes += pkt_size;
        if (pkt_id in send_time) {
            total_delay += (time - send_time[pkt_id]);
        }
        if (time > end_time) {
            end_time = time;
        }
    }

    # Count dropped packets
    if (event == "d") {
        dropped++;
    }
}

END {
    duration = end_time - start_time;
    if (duration <= 0) {
        duration = 1.0;
    }
    
    throughput_kbps = (total_received_bytes * 8.0) / (duration * 1000.0);
    packet_loss_pct = (sent > 0) ? ((dropped * 100.0) / sent) : 0.0;
    avg_delay_ms = (received > 0) ? ((total_delay / received) * 1000.0) : 0.0;

    print "==================================================";
    print "     NS-2 TRACE FILE ANALYSIS RESULTS             ";
    print "==================================================";
    print "Total Packets Sent:      " sent;
    print "Total Packets Received:  " received;
    print "Total Packets Dropped:   " dropped;
    printf "Packet Loss Ratio:       %.2f%%\n", packet_loss_pct;
    printf "Simulation Duration:     %.2f s\n", duration;
    printf "Throughput:              %.2f Kbps\n", throughput_kbps;
    printf "Average End-to-End Delay: %.2f ms\n", avg_delay_ms;
    print "==================================================";
}
