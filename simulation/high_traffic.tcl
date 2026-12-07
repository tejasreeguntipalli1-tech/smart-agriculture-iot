# NS-2 Experiment 3: High Traffic Congestion IoT Telemetry
set ns [new Simulator]
$ns rtproto DV
$ns color 3 Red

set tracefile [open "high_traffic.tr" w]
$ns trace-all $tracefile
set namfile [open "high_traffic.nam" w]
$ns namtrace-all $namfile

proc finish {} {
    global ns tracefile namfile
    $ns flush-trace
    close $tracefile
    close $namfile
    exit 0
}

set n0 [$ns node] ; # Sensor
set n4 [$ns node] ; # Router 1
set n5 [$ns node] ; # Router 2
set n7 [$ns node] ; # Server

# Constrained bottleneck link between Router 1 and Router 2
$ns duplex-link $n0 $n4 1.0Mb 5ms DropTail
$ns duplex-link $n4 $n5 0.5Mb 15ms DropTail
$ns duplex-link $n5 $n7 2.0Mb 5ms DropTail
# Small queue buffer to induce real buffer overflow
$ns queue-limit $n4 $n5 5

set udp [new Agent/UDP]
$udp set fid_ 3
$ns attach-agent $n0 $udp
set null [new Agent/Null]
$ns attach-agent $n7 $null
$ns connect $udp $null

# High burst rate: 80 packets/sec, 256 bytes
set cbr [new Application/Traffic/CBR]
$cbr set packetSize_ 256
$cbr set interval_ 0.0125
$cbr attach-agent $udp

$ns at 0.5 "$cbr start"
$ns at 9.5 "$cbr stop"
$ns at 10.0 "finish"

$ns run
