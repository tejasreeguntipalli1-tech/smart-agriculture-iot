# ======================================================================
# NS-2 NETWORK SIMULATION SCRIPT: SMART AGRICULTURE IoT NETWORK
# Protocol: Multi-hop Wireless/Wired Agricultural Sensor Mesh
# Nodes:
#   n0: Soil Sensor 1       n4: Router 1 (Field North)
#   n1: Soil Sensor 2       n5: Router 2 (Aggregation)
#   n2: Weather Sensor 1    n6: Router 3 (Field South)
#   n3: Irrigation Ctrl 1   n7: Central Agricultural Server
# ======================================================================

# Create simulator instance
set ns [new Simulator]

# Set routing protocol
$ns rtproto DV

# Define color codes for NAM packet visualization
$ns color 1 Green    ; # Normal Soil Telemetry
$ns color 2 Blue     ; # Weather Telemetry
$ns color 3 Orange   ; # Irrigation Telemetry

# Open Trace and NAM files
set tracefile [open "agriculture_network.tr" w]
$ns trace-all $tracefile

set namfile [open "agriculture_network.nam" w]
$ns namtrace-all $namfile

# Define finish procedure
proc finish {} {
    global ns tracefile namfile
    $ns flush-trace
    close $tracefile
    close $namfile
    puts "Simulation completed successfully."
    puts "Trace file: agriculture_network.tr"
    puts "NAM file:   agriculture_network.nam"
    exit 0
}

# Create Nodes
set n0 [$ns node] ; # Soil Sensor 1
set n1 [$ns node] ; # Soil Sensor 2
set n2 [$ns node] ; # Weather Sensor 1
set n3 [$ns node] ; # Irrigation Controller
set n4 [$ns node] ; # Router 1
set n5 [$ns node] ; # Router 2
set n6 [$ns node] ; # Router 3
set n7 [$ns node] ; # Central Agricultural Server

# Node labels for NAM
$n0 label "Soil_Sensor_1"
$n1 label "Soil_Sensor_2"
$n2 label "Weather_Sensor_1"
$n3 label "Irrig_Controller"
$n4 label "Router_1"
$n5 label "Router_2"
$n6 label "Router_3"
$n7 label "Central_Server"

# Node shapes and colors in NAM
$n0 shape hex
$n1 shape hex
$n2 shape hex
$n3 shape box
$n4 shape circle
$n5 shape circle
$n6 shape circle
$n7 shape square

# Establish Duplex Links: (NodeA, NodeB, Bandwidth, Delay, QueueType)
# Sensor to Field Routers
$ns duplex-link $n0 $n4 1.0Mb 5ms DropTail
$ns duplex-link $n1 $n4 1.0Mb 5ms DropTail
$ns duplex-link $n2 $n4 1.0Mb 5ms DropTail
$ns duplex-link $n3 $n6 1.0Mb 5ms DropTail

# Intermediate Router Interconnects (Multi-hop mesh)
$ns duplex-link $n4 $n5 2.0Mb 10ms DropTail
$ns duplex-link $n4 $n6 2.0Mb 10ms DropTail
$ns duplex-link $n5 $n6 2.0Mb 5ms DropTail

# Aggregation Routers to Central Server
$ns duplex-link $n5 $n7 5.0Mb 5ms DropTail
$ns duplex-link $n6 $n7 2.0Mb 15ms DropTail

# Configure Queue Buffer Limits (Leaky Bucket / DropTail queue size)
$ns queue-limit $n4 $n5 10
$ns queue-limit $n5 $n7 20
$ns queue-limit $n6 $n7 10

# Link orientations for NAM layout
$ns duplex-link-op $n0 $n4 orient right-up
$ns duplex-link-op $n1 $n4 orient right
$ns duplex-link-op $n2 $n4 orient right-down
$ns duplex-link-op $n3 $n6 orient right
$ns duplex-link-op $n4 $n5 orient right-up
$ns duplex-link-op $n4 $n6 orient right-down
$ns duplex-link-op $n5 $n6 orient down
$ns duplex-link-op $n5 $n7 orient right
$ns duplex-link-op $n6 $n7 orient right-up

# Setup Transport Layer Agents
# Agent 0: Soil Sensor 1 -> Server (UDP / CBR)
set udp0 [new Agent/UDP]
$udp0 set fid_ 1
$ns attach-agent $n0 $udp0
set null0 [new Agent/Null]
$ns attach-agent $n7 $null0
$ns connect $udp0 $null0

set cbr0 [new Application/Traffic/CBR]
$cbr0 set packetSize_ 128
$cbr0 set rate_ 50Kb
$cbr0 set random_ false
$cbr0 attach-agent $udp0

# Agent 1: Weather Sensor 1 -> Server (UDP / CBR)
set udp1 [new Agent/UDP]
$udp1 set fid_ 2
$ns attach-agent $n2 $udp1
set null1 [new Agent/Null]
$ns attach-agent $n7 $null1
$ns connect $udp1 $null1

set cbr1 [new Application/Traffic/CBR]
$cbr1 set packetSize_ 256
$cbr1 set rate_ 100Kb
$cbr1 set random_ false
$cbr1 attach-agent $udp1

# Agent 2: Irrigation Controller -> Server (UDP / CBR)
set udp2 [new Agent/UDP]
$udp2 set fid_ 3
$ns attach-agent $n3 $udp2
set null2 [new Agent/Null]
$ns attach-agent $n7 $null2
$ns connect $udp2 $null2

set cbr2 [new Application/Traffic/CBR]
$cbr2 set packetSize_ 64
$cbr2 set rate_ 20Kb
$cbr2 set random_ false
$cbr2 attach-agent $udp2

# Schedule Simulation Events
$ns at 0.5 "$cbr0 start"
$ns at 1.0 "$cbr1 start"
$ns at 1.5 "$cbr2 start"

$ns at 8.0 "$cbr0 stop"
$ns at 8.5 "$cbr1 stop"
$ns at 9.0 "$cbr2 stop"

$ns at 10.0 "finish"

# Execute simulation
$ns run
