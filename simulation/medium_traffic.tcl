# NS-2 Experiment 2: Medium Traffic IoT Telemetry
set ns [new Simulator]
$ns rtproto DV
$ns color 2 Yellow

set tracefile [open "medium_traffic.tr" w]
$ns trace-all $tracefile
set namfile [open "medium_traffic.nam" w]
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

$ns duplex-link $n0 $n4 1.0Mb 5ms DropTail
$ns duplex-link $n4 $n5 1.0Mb 10ms DropTail
$ns duplex-link $n5 $n7 2.0Mb 5ms DropTail
$ns queue-limit $n4 $n5 10

set udp [new Agent/UDP]
$udp set fid_ 2
$ns attach-agent $n0 $udp
set null [new Agent/Null]
$ns attach-agent $n7 $null
$ns connect $udp $null

# Medium rate: 25 packets/sec, 128 bytes
set cbr [new Application/Traffic/CBR]
$cbr set packetSize_ 128
$cbr set interval_ 0.04
$cbr attach-agent $udp

$ns at 0.5 "$cbr start"
$ns at 9.5 "$cbr stop"
$ns at 10.0 "finish"

$ns run
