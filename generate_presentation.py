"""
Generates a professional 7-slide academic presentation (.pptx)
for the Smart Agriculture IoT Communication Network project.
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
import os

# Initialize Presentation with 16:9 Widescreen
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

# Color Palette
DARK_NAVY = RGBColor(15, 23, 42)      # #0f172a
PRIMARY_BLUE = RGBColor(37, 99, 235)  # #2563eb
EMERALD_GREEN = RGBColor(16, 185, 129) # #10b981
AMBER_YELLOW = RGBColor(245, 158, 11) # #f59e0b
CORAL_RED = RGBColor(239, 68, 68)     # #ef4444
SLATE_GRAY = RGBColor(100, 116, 139)  # #64748b
LIGHT_BG = RGBColor(248, 250, 252)    # #f8fafc
WHITE = RGBColor(255, 255, 255)
CARD_BG = RGBColor(241, 245, 249)     # #f1f5f9
BORDER_COLOR = RGBColor(226, 232, 240)


def add_header(slide, title_text, category_text="COMPUTER NETWORKS & INTERNET PROTOCOLS (CNIP)"):
    # Header bar container
    top_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(1.1))
    tf = top_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    
    p_cat = tf.paragraphs[0]
    p_cat.text = category_text.upper()
    p_cat.font.size = Pt(11)
    p_cat.font.bold = True
    p_cat.font.color.rgb = PRIMARY_BLUE
    
    p_title = tf.add_paragraph()
    p_title.text = title_text
    p_title.font.size = Pt(22)
    p_title.font.bold = True
    p_title.font.color.rgb = DARK_NAVY


def add_card(slide, left, top, width, height, bg_color=CARD_BG, border_color=BORDER_COLOR):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_color
    shape.line.color.rgb = border_color
    shape.line.width = Pt(1)
    return shape


# ==============================================================================
# SLIDE 1: TITLE SLIDE
# ==============================================================================
slide_layout = prs.slide_layouts[6] # Blank
slide1 = prs.slides.add_slide(slide_layout)

# Background Accent Card
bg1 = add_card(slide1, Inches(0.8), Inches(0.8), Inches(11.733), Inches(5.9), DARK_NAVY, PRIMARY_BLUE)

title_box = slide1.shapes.add_textbox(Inches(1.5), Inches(1.5), Inches(10.3), Inches(3.2))
tf1 = title_box.text_frame
tf1.word_wrap = True

p_badge = tf1.paragraphs[0]
p_badge.text = "ACADEMIC COMPUTER NETWORKS PROJECT — CNIP / IoT LAB"
p_badge.font.size = Pt(13)
p_badge.font.bold = True
p_badge.font.color.rgb = EMERALD_GREEN

p_main = tf1.add_paragraph()
p_main.text = "SMART AGRICULTURE IoT\nCOMMUNICATION NETWORK"
p_main.font.size = Pt(36)
p_main.font.bold = True
p_main.font.color.rgb = WHITE
p_main.space_after = Pt(14)

p_sub = tf1.add_paragraph()
p_sub.text = "A Complete Implementation of Framing, CRC Error Detection, AES-256 Encryption, Dijkstra Routing, Leaky Bucket Congestion Control, and NS-2 Simulation"
p_sub.font.size = Pt(14)
p_sub.font.color.rgb = RGBColor(203, 213, 225)

# Author / Meta block
meta_box = slide1.shapes.add_textbox(Inches(1.5), Inches(5.0), Inches(10.3), Inches(1.2))
tf_meta = meta_box.text_frame
p_meta = tf_meta.paragraphs[0]
p_meta.text = "Technology Stack: Python 3 • Flask • Pure Custom Algorithms • SQLite • Chart.js • NS-2 TCL\nStatus: 100% Functionally Verified (48/48 Automated Tests Passing)"
p_meta.font.size = Pt(11)
p_meta.font.color.rgb = RGBColor(148, 163, 184)


# ==============================================================================
# SLIDE 2: PROBLEM STATEMENT & MOTIVATION
# ==============================================================================
slide2 = prs.slides.add_slide(slide_layout)
add_header(slide2, "Project Motivation & Problem Statement", "01. PROBLEM FORMULATION")

# Left Card: The Agricultural IoT Challenge
add_card(slide2, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.2))
tb2_left = slide2.shapes.add_textbox(Inches(1.1), Inches(1.9), Inches(5.0), Inches(4.6))
tf2_l = tb2_left.text_frame
tf2_l.word_wrap = True

p = tf2_l.paragraphs[0]
p.text = "The Agricultural IoT Challenge"
p.font.size = Pt(16)
p.font.bold = True
p.font.color.rgb = DARK_NAVY
p.space_after = Pt(10)

points_l = [
    ("Expansive Geographic Spread: ", "Agricultural fields span large distances where low-power sensor radios cannot reach a central cloud server in a single hop."),
    ("Unreliable Transmission Media: ", "Wireless outdoor channels suffer atmospheric attenuation and noise, causing bit-flips and corrupted packets."),
    ("Traffic Bursts & Congestion: ", "Simultaneous sensor events (irrigation start, frost warnings) overwhelm intermediate router buffers, causing buffer dropouts."),
    ("Data Confidentiality Risks: ", "Unencrypted agronomic telemetry leaves commercial farm infrastructure vulnerable to spoofing and unauthorized snooping.")
]

for title, desc in points_l:
    p = tf2_l.add_paragraph()
    p.space_after = Pt(8)
    run_t = p.add_run()
    run_t.text = "• " + title
    run_t.font.bold = True
    run_t.font.size = Pt(12)
    run_t.font.color.rgb = PRIMARY_BLUE
    run_d = p.add_run()
    run_d.text = desc
    run_d.font.size = Pt(12)
    run_d.font.color.rgb = DARK_NAVY

# Right Card: Academic CNIP Objectives
add_card(slide2, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.2))
tb2_right = slide2.shapes.add_textbox(Inches(7.1), Inches(1.9), Inches(5.1), Inches(4.6))
tf2_r = tb2_right.text_frame
tf2_r.word_wrap = True

p = tf2_r.paragraphs[0]
p.text = "Core Academic Project Objectives"
p.font.size = Pt(16)
p.font.bold = True
p.font.color.rgb = DARK_NAVY
p.space_after = Pt(10)

points_r = [
    ("No Mockups / Real Execution: ", "Implement genuine underlying data-link, network, and transport layer algorithms—not visual UI placeholders."),
    ("Unified Packet Lifecycle: ", "Execute a single, strict 13-stage lifecycle operating on identical packet instances from edge to cloud."),
    ("Demonstrable Failure Scenarios: ", "Induce real channel noise (CRC rejection), router overflow (Leaky Bucket drops), and link down rerouting."),
    ("Mathematical Verification: ", "Calculate throughput and packet loss percentages strictly from delivered bits and elapsed transmission times."),
    ("Discrete-Event NS-2 Validation: ", "Execute authentic NS-2 TCL network scripts with comparative trace analysis (AWK / Python).")
]

for title, desc in points_r:
    p = tf2_r.add_paragraph()
    p.space_after = Pt(8)
    run_t = p.add_run()
    run_t.text = "✓ " + title
    run_t.font.bold = True
    run_t.font.size = Pt(12)
    run_t.font.color.rgb = EMERALD_GREEN
    run_d = p.add_run()
    run_d.text = desc
    run_d.font.size = Pt(12)
    run_d.font.color.rgb = DARK_NAVY


# ==============================================================================
# SLIDE 3: NETWORK TOPOLOGY & MULTI-HOP ARCHITECTURE
# ==============================================================================
slide3 = prs.slides.add_slide(slide_layout)
add_header(slide3, "Network Topology & Node Architecture", "02. SYSTEM TOPOLOGY")

# 3 Column Layout: Sensors -> Intermediate Routers -> Central Server
cols = [
    ("Field IoT Edge Layer", Inches(0.8), Inches(3.6), [
        ("SOIL_1 (192.168.1.10)", "Soil Moisture, Temp, pH readings"),
        ("SOIL_2 (192.168.1.11)", "Grain field moisture monitor"),
        ("WEATHER_1 (192.168.1.20)", "Air Temp, Humidity, Rain, Wind"),
        ("WEATHER_2 (192.168.1.21)", "South orchard weather tower"),
        ("IRRIG_1 (192.168.1.30)", "Reservoir level, Valve controller")
    ], EMERALD_GREEN),
    ("Multi-Hop Mesh Routers", Inches(4.8), Inches(3.6), [
        ("Router 1 (Field North)", "IP: 192.168.1.1 • Ingress aggregation"),
        ("Router 2 (Aggregation)", "IP: 192.168.1.2 • High-capacity trunk"),
        ("Router 3 (Field South)", "IP: 192.168.1.3 • Alternative relay node"),
        ("Gateway (Zone South)", "IP: 192.168.1.4 • Irrigation zone gateway"),
        ("Dynamic Weighted Links", "16 bidirectional weighted edges (costs 1-3)")
    ], PRIMARY_BLUE),
    ("Central Agricultural Server", Inches(8.8), Inches(3.6), [
        ("Server Node (192.168.1.100)", "Central Agricultural Cloud Sink"),
        ("CRC Checksum Verification", "Validates frame against transmission noise"),
        ("AES-256 Decryption Engine", "Recovers plaintext agronomic data"),
        ("Database & Telemetry Sink", "Updates field state, records metrics"),
        ("Single Source of Truth", "Central state synchronization hub")
    ], DARK_NAVY)
]

for title, left, width, items, accent in cols:
    add_card(slide3, left, Inches(1.6), width, Inches(5.2))
    tb = slide3.shapes.add_textbox(left + Inches(0.2), Inches(1.8), width - Inches(0.4), Inches(4.8))
    tf = tb.text_frame
    tf.word_wrap = True
    
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = accent
    p.space_after = Pt(12)
    
    for item_title, item_sub in items:
        p_item = tf.add_paragraph()
        p_item.space_after = Pt(8)
        run_h = p_item.add_run()
        run_h.text = item_title + "\n"
        run_h.font.bold = True
        run_h.font.size = Pt(11)
        run_h.font.color.rgb = DARK_NAVY
        
        run_s = p_item.add_run()
        run_s.text = item_sub
        run_s.font.size = Pt(10)
        run_s.font.color.rgb = SLATE_GRAY


# ==============================================================================
# SLIDE 4: THE 13-STAGE PACKET PROCESSING LIFECYCLE
# ==============================================================================
slide4 = prs.slides.add_slide(slide_layout)
add_header(slide4, "End-to-End Packet Processing Pipeline", "03. PACKET LIFECYCLE")

# Top Banner Explaining Sequential Pipeline
add_card(slide4, Inches(0.8), Inches(1.6), Inches(11.7), Inches(0.9), PRIMARY_BLUE, DARK_NAVY)
tb4_top = slide4.shapes.add_textbox(Inches(1.0), Inches(1.75), Inches(11.3), Inches(0.6))
tf4_top = tb4_top.text_frame
p_seq = tf4_top.paragraphs[0]
p_seq.text = "Strict Sequential Execution: Sensor Data → AES-256 → Framing → CRC-16 → Dijkstra → Leaky Bucket → Multi-Hop → CRC Check → Decrypt → Server"
p_seq.font.size = Pt(12)
p_seq.font.bold = True
p_seq.font.color.rgb = WHITE

# Two Columns: Ingress / Transmission vs Receiver / Delivery
add_card(slide4, Inches(0.8), Inches(2.7), Inches(5.6), Inches(4.1))
tb4_l = slide4.shapes.add_textbox(Inches(1.0), Inches(2.9), Inches(5.2), Inches(3.7))
tf4_l = tb4_l.text_frame
tf4_l.word_wrap = True

p = tf4_l.paragraphs[0]
p.text = "Phases 1 - 7: Origin & Ingress Transmission"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = PRIMARY_BLUE
p.space_after = Pt(8)

steps_1_7 = [
    "1. Telemetry Generation: Sensor samples environmental data (JSON string).",
    "2. Packet Creation: Header assigned (Packet_ID, Source, Dest, TTL=16).",
    "3. AES-256-CBC Encryption: Encrypts plaintext with PKCS7 & 128-bit random IV.",
    "4. Data Link Framing: Frame boundaries created via Byte Stuffing (FLAG '~').",
    "5. CRC-16 Generation: Computes 16-bit CRC-CCITT (0x1021) over frame.",
    "6. Dijkstra Routing: Optimal path computed on weighted topology graph.",
    "7. Leaky Bucket Admission: Traffic shaped; drops packet if queue exceeds capacity."
]
for s in steps_1_7:
    p = tf4_l.add_paragraph()
    p.text = s
    p.font.size = Pt(10)
    p.font.color.rgb = DARK_NAVY
    p.space_after = Pt(4)

add_card(slide4, Inches(6.8), Inches(2.7), Inches(5.7), Inches(4.1))
tb4_r = slide4.shapes.add_textbox(Inches(7.0), Inches(2.9), Inches(5.3), Inches(3.7))
tf4_r = tb4_r.text_frame
tf4_r.word_wrap = True

p = tf4_r.paragraphs[0]
p.text = "Phases 8 - 13: Multi-Hop Transit & Server Delivery"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = EMERALD_GREEN
p.space_after = Pt(8)

steps_8_13 = [
    "8. Multi-Hop Forwarding: Traverses intermediate routers; TTL decremented.",
    "9. Receiver CRC Verification: Recalculates CRC-16. If mismatch, frame is REJECTED.",
    "10. Deframing: Frame delimiters stripped; escape sequences recovered.",
    "11. AES-256 Decryption: Server decrypts ciphertext back into original JSON.",
    "12. Server Delivery: Telemetry stored in database; end-to-end latency logged.",
    "13. Metrics & Analytics Update: Throughput, packet loss ratio, and SQLite updated."
]
for s in steps_8_13:
    p = tf4_r.add_paragraph()
    p.text = s
    p.font.size = Pt(10)
    p.font.color.rgb = DARK_NAVY
    p.space_after = Pt(4)


# ==============================================================================
# SLIDE 5: CORE NETWORKING ALGORITHMS & SECURITY
# ==============================================================================
slide5 = prs.slides.add_slide(slide_layout)
add_header(slide5, "Technical Implementations: Layer 2 & 3 Protocols", "04. ALGORITHM SPECIFICATIONS")

# 4 Quadrants for the 4 core algorithms
quads = [
    ("Framing: Byte Stuffing vs Char Count", Inches(0.8), Inches(1.6), [
        "Byte Stuffing (RFC 1662 / HDLC):",
        "• FLAG = '~' (0x7E), ESC = '}' (0x7D)",
        "• Internal '~' stuffed to '}^' (0x7E ^ 0x20 = 0x5E)",
        "• Internal '}' stuffed to '}]' (0x7D ^ 0x20 = 0x5D)",
        "Character Count Framing:",
        "• Header format: 'NNNN:PAYLOAD'",
        "• Receiver validates exact character byte count"
    ], PRIMARY_BLUE),
    ("CRC-16-CCITT Error Detection", Inches(6.8), Inches(1.6), [
        "Mathematical Specification:",
        "• Polynomial: G(x) = x¹⁶ + x¹² + x⁵ + 1 (0x1021)",
        "• Initial Value: 0xFFFF | Final XOR: 0x0000",
        "• Bit-by-bit polynomial long-division trace",
        "Transmission Error Injection:",
        "• Inverts physical bit in transit",
        "• Causes receiver mismatch & immediate drop"
    ], CORAL_RED),
    ("AES-256-CBC Network Security", Inches(0.8), Inches(4.3), [
        "Confidentiality Architecture:",
        "• 256-bit (32-byte) key with PKCS7 16-byte block padding",
        "• Cryptographically random 128-bit Initialization Vector (IV)",
        "Academic Principle Distinction:",
        "• Encryption = Confidentiality (eavesdropping defense)",
        "• CRC = Integrity / Error Detection (noise defense)",
        "• Key never exposed to client or network logs"
    ], DARK_NAVY),
    ("Dijkstra Shortest Path Routing", Inches(6.8), Inches(4.3), [
        "Dynamic Graph Routing Engine:",
        "• Weighted mesh (10 nodes, 16 bidirectional links)",
        "• Min-Heap priority queue implementation",
        "Dynamic Route Adaptation:",
        "• Link costs adjustable in real-time (weights 1-20)",
        "• Route shifts automatically when alternative is cheaper",
        "• Link failure simulation triggers automated rerouting"
    ], EMERALD_GREEN)
]

for title, left, top, items, accent in quads:
    add_card(slide5, left, top, Inches(5.7), Inches(2.5))
    tb = slide5.shapes.add_textbox(left + Inches(0.2), top + Inches(0.15), Inches(5.3), Inches(2.2))
    tf = tb.text_frame
    tf.word_wrap = True
    
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = accent
    p.space_after = Pt(6)
    
    for item in items:
        p_item = tf.add_paragraph()
        p_item.text = item
        p_item.font.size = Pt(9.5)
        p_item.font.color.rgb = DARK_NAVY
        p_item.space_after = Pt(2)


# ==============================================================================
# SLIDE 6: CONGESTION CONTROL & NETWORK PERFORMANCE METRICS
# ==============================================================================
slide6 = prs.slides.add_slide(slide_layout)
add_header(slide6, "Leaky Bucket Congestion & Network Metrics", "05. CONGESTION & PERFORMANCE")

# Left Column: Leaky Bucket Mechanism
add_card(slide6, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.2))
tb6_l = slide6.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(5.2), Inches(4.8))
tf6_l = tb6_l.text_frame
tf6_l.word_wrap = True

p = tf6_l.paragraphs[0]
p.text = "Leaky Bucket Traffic Shaper"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = AMBER_YELLOW
p.space_after = Pt(10)

lb_points = [
    ("Mathematical Model: ", "Finite capacity queue buffer C with fixed output leak rate R (packets/sec). Shapes bursty variable ingress into smooth egress."),
    ("Queue State Tracking: ", "Monitors live buffer occupancy: LOW (<40%), MEDIUM (40-75%), HIGH (75-100%), and OVERFLOW (>=100%)."),
    ("Genuine Buffer Overflow: ", "When burst rate exceeds leak rate and buffer fills to capacity, incoming packets are dropped immediately at the ingress node."),
    ("Downstream Protection: ", "Dropped packets never enter the network links, demonstrating why traffic shaping prevents wide-area congestion collapse.")
]
for title, desc in lb_points:
    p = tf6_l.add_paragraph()
    p.space_after = Pt(8)
    run_t = p.add_run()
    run_t.text = "• " + title
    run_t.font.bold = True
    run_t.font.size = Pt(11)
    run_t.font.color.rgb = DARK_NAVY
    run_d = p.add_run()
    run_d.text = desc
    run_d.font.size = Pt(11)
    run_d.font.color.rgb = DARK_NAVY

# Right Column: Performance Formulas & Empirical Proof
add_card(slide6, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.2))
tb6_r = slide6.shapes.add_textbox(Inches(7.0), Inches(1.8), Inches(5.3), Inches(4.8))
tf6_r = tb6_r.text_frame
tf6_r.word_wrap = True

p = tf6_r.paragraphs[0]
p.text = "Strict Performance Accounting (No Fake Metrics)"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = PRIMARY_BLUE
p.space_after = Pt(10)

metric_points = [
    ("Packet Loss Ratio Formula: ", "Loss % = (Dropped Packets / Total Packets Sent) × 100\nCategorized by reason: Leaky Bucket overflow, CRC bit error, or link failure."),
    ("True Throughput Formula: ", "Throughput = (Delivered Payload Data in Bits) / (Elapsed Transmission Time in Seconds)\nComputed live in both bps and Kbps."),
    ("End-to-End Latency: ", "Average Delay = Σ(T_delivered - T_sent) / Total Delivered Packets\nAccumulates individual hop propagation & queuing delays."),
    ("Single Source of Truth: ", "Dashboard KPIs, time-series Chart.js graphs, SQLite database, and Packet Inspector all draw from the identical central state engine.")
]
for title, desc in metric_points:
    p = tf6_r.add_paragraph()
    p.space_after = Pt(8)
    run_t = p.add_run()
    run_t.text = "✓ " + title
    run_t.font.bold = True
    run_t.font.size = Pt(11)
    run_t.font.color.rgb = DARK_NAVY
    run_d = p.add_run()
    run_d.text = desc
    run_d.font.size = Pt(11)
    run_d.font.color.rgb = DARK_NAVY


# ==============================================================================
# SLIDE 7: NS-2 SIMULATION, TRACE ANALYSIS & CONCLUSION
# ==============================================================================
slide7 = prs.slides.add_slide(slide_layout)
add_header(slide7, "NS-2 Simulation, Trace Analysis & Viva Summary", "06. DISCRETE-EVENT SIMULATION & CONCLUSION")

# Left Column: NS-2 Simulation Experiments
add_card(slide7, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.2))
tb7_l = slide7.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(5.2), Inches(4.8))
tf7_l = tb7_l.text_frame
tf7_l.word_wrap = True

p = tf7_l.paragraphs[0]
p.text = "NS-2 Simulation & Trace Experiments"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = PRIMARY_BLUE
p.space_after = Pt(10)

ns2_points = [
    ("Authentic TCL Scripting: ", "Complete 8-node agricultural mesh model (agriculture_network.tcl) with Distance Vector / DropTail queues and NAM animation."),
    ("Experiment 1 (Low Traffic): ", "CBR 5 pkts/sec (64 bytes). Link capacity exceeds traffic: 0.0% packet loss, 0 dropped packets."),
    ("Experiment 2 (Medium Traffic): ", "CBR 25 pkts/sec (128 bytes). Moderate link utilization, minimal queuing latency."),
    ("Experiment 3 (High Congestion): ", "CBR 80 pkts/sec (256 bytes). Exceeds 0.5 Mbps bottleneck link: DropTail queue fills, causing 26.8% packet loss (201 drops)."),
    ("AWK & Python Trace Analyzers: ", "Parses standard trace format (+, -, r, d) to calculate throughput, loss %, and average end-to-end delay.")
]
for title, desc in ns2_points:
    p = tf7_l.add_paragraph()
    p.space_after = Pt(6)
    run_t = p.add_run()
    run_t.text = "• " + title
    run_t.font.bold = True
    run_t.font.size = Pt(11)
    run_t.font.color.rgb = DARK_NAVY
    run_d = p.add_run()
    run_d.text = desc
    run_d.font.size = Pt(10.5)
    run_d.font.color.rgb = DARK_NAVY

# Right Column: Project Verification & Viva Conclusion
add_card(slide7, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.2))
tb7_r = slide7.shapes.add_textbox(Inches(7.0), Inches(1.8), Inches(5.3), Inches(4.8))
tf7_r = tb7_r.text_frame
tf7_r.word_wrap = True

p = tf7_r.paragraphs[0]
p.text = "Project Summary & Viva Conclusion"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = EMERALD_GREEN
p.space_after = Pt(10)

viva_points = [
    ("Academic Authenticity: ", "Every major Computer Networks concept is technically implemented in underlying Python code and connected to the packet lifecycle."),
    ("Dual Simulation Layers: ", "1) Interactive educational web app for real-time demonstration.\n2) Real NS-2 TCL scripts and trace analyzers for discrete-event network modeling."),
    ("Transparent Environment Reporting: ", "The web UI auto-detects NS-2 presence; never fabricates execution when running on Windows."),
    ("Rigorous Automated Testing: ", "48/48 pytest cases pass, validating normal transmission, CRC error rejection, Leaky Bucket overflow, and dynamic Dijkstra route changes."),
    ("Ready for Evaluation: ", "Complete documentation, viva reference guide, SQLite storage, and 100% offline functionality.")
]
for title, desc in viva_points:
    p = tf7_r.add_paragraph()
    p.space_after = Pt(6)
    run_t = p.add_run()
    run_t.text = "✓ " + title
    run_t.font.bold = True
    run_t.font.size = Pt(11)
    run_t.font.color.rgb = DARK_NAVY
    run_d = p.add_run()
    run_d.text = desc
    run_d.font.size = Pt(10.5)
    run_d.font.color.rgb = DARK_NAVY

# Save presentation
output_path = os.path.join(os.path.dirname(__file__), "Smart_Agriculture_IoT_Network.pptx")
prs.save(output_path)
print(f"Presentation successfully generated at: {output_path}")
