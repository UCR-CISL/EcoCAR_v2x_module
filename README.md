# EcoCar V2X Module

This module provides a UDP listener that receives V2X messages, decodes them using the J2735 standard, and logs the decoded information or pushes it to a ROS topic for further processing. 

J2735 decoding module is based on [usdot-fhwa-stol](https://github.com/usdot-fhwa-stol/j2735decoder/tree/develop).

## Setup
1. create env for the module and install dependencies:
```
cd ecocar_v2x_module
conda env create -n ros_env python=3.10
conda activate ros_env
pip install -r requirements.txt
pip install wheels/j2735_202409-*.whl
pip install pycrate==0.7.11
pip install json2xml==5.2.1
```

## Usage
1. Push the modified version of ```example1609``` to the MK6.
2. modify the obu.cfg to enable `EcoCarRX` and setup the UDP port and host IP address.
```

EcoCarRx = {
    # Enable Example.APP.EcoCarRx and this ForwardEnable flag to forward
    # MAP(18), SPaT(19), and BSM(20) WSMP/J2735 payloads to a laptop.
    ForwardEnable = false;
    ForwardIP = "127.0.0.1";
    ForwardPort = 5005;
    RxInterval = 500;
  };
```
3. Run example 1609 on the MK6.
4. On the host machine, run `mk6_decoding_test.py` and `ros2_v2x_bridge.py` to receive and decode the messages.


## MK6 UDP Packet Format
Each UDP datagram is:

```[v2x_forward_header_t: 32 bytes][raw J2735 payload]```

Header fields, all multi-byte integers in network byte order:

```
0   uint32 magic        0x56325831 ("V2X1")
4   uint16 version      1
6   uint16 header_len   32
8   uint16 msg_type     18 MAP, 19 SPaT, 20 BSM
10  uint16 payload_len
12  uint64 timestamp_ms Unix epoch ms
20  uint32 psid
24  uint8  channel
25  uint8  src_mac[6]
31  uint8  reserved[1]
32  payload bytes
```