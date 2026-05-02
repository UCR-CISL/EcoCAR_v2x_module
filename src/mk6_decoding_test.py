import socket
import argparse
from datetime import datetime
from v2x_decoder import V2XDecoder
from CAVmessages import J2735_decode

def format_header_output(header):
    """Format V2X header for display and logging"""
    lines = [
        "V2X PACKET HEADER",
        "=" * 50,
        f"Magic:        {header.magic} (V2X1)",
        f"Version:      {header.version}",
        f"Header Len:   {header.header_len} bytes",
        f"Message Type: {header.msg_type.name} ({header.msg_type.value})",
        f"Payload Len:  {header.payload_len} bytes",
        f"Timestamp:    {header.timestamp_ms} ms",
        f"PSID:         {header.psid}",
        f"Channel:      {header.channel}",
        f"Source MAC:   {header.src_mac}",
        f"Reserved:     {header.reserved}",
        "=" * 50
    ]
    return lines

def udp_listener(host='192.168.1.2', port=7777, log_file=None):
    """
    UDP listener that listens on localhost:7777 and decodes V2X packets
    
    Args:
        host: Host address to listen on
        port: Port number to listen on
        log_file: Optional file path to save decoded packets and messages
    """
    # Create a UDP socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    # Bind the socket to the port
    server_address = (host, port)
    sock.bind(server_address)
    
    print(f"UDP listener started on {host}:{port}")
    if log_file:
        print(f"Logging to: {log_file}")
    print("Waiting for V2X messages... (Press Ctrl+C to stop)\n")
    
    log_fp = None
    if log_file:
        try:
            log_fp = open(log_file, 'a')
            log_fp.write(f"\n{'='*60}\n")
            log_fp.write(f"Listener started: {datetime.now().isoformat()}\n")
            log_fp.write(f"{'='*60}\n\n")
        except IOError as e:
            print(f"Warning: Could not open log file {log_file}: {e}")
            log_fp = None
    
    try:
        packet_count = 0
        while True:
            # Receive data and the sender's address
            data, address = sock.recvfrom(4096)
            packet_count += 1
            
            # Format output
            timestamp = datetime.now().isoformat()
            output_lines = [
                f"\n{'='*60}",
                f"[{timestamp}] Packet #{packet_count}: Received {len(data)} bytes from {address}",
                f"{'='*60}"
            ]
            
            # Print to console
            for line in output_lines:
                print(line)
            
            # Log to file
            if log_fp:
                for line in output_lines:
                    log_fp.write(line + '\n')
            
            # Try to decode as V2X packet
            header, payload = V2XDecoder.decode_packet(data)
            if header:
                # Print and log header
                header_output = format_header_output(header)
                for line in header_output:
                    print(line)
                    if log_fp:
                        log_fp.write(line + '\n')
                
                if payload:
                    payload_info = f"\nPayload ({len(payload)} bytes):\n  Hex: {payload[:64].hex()}{'...' if len(payload) > 64 else ''}"
                    print(payload_info)
                    if log_fp:
                        log_fp.write(payload_info + '\n')
                    
                    # Attempt to decode J2735 message from payload
                    try:
                        j2735_message = J2735_decode(payload.hex(), save=False)
                        j2735_output = "\nDecoded J2735 Message:\n" + j2735_message.json
                        print(j2735_output)
                        if log_fp:
                            log_fp.write(j2735_output + '\n')
                    except Exception as e:
                        error_msg = f"Failed to decode J2735 message: {e}"
                        print(error_msg)
                        if log_fp:
                            log_fp.write(error_msg + '\n')
            else:
                error_output = [
                    "Failed to decode as V2X packet",
                    f"Raw data (first 256 bytes): {data[:256]}"
                ]
                for line in error_output:
                    print(line)
                    if log_fp:
                        log_fp.write(line + '\n')
            
            # Flush log file after each packet
            if log_fp:
                log_fp.flush()
    except KeyboardInterrupt:
        print("\n\nShutting down UDP listener...")
    finally:
        sock.close()
        if log_fp:
            log_fp.write(f"\nListener stopped: {datetime.now().isoformat()}\n")
            log_fp.close()
        print("Socket closed")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description='V2X UDP listener with J2735 message decoder'
    )
    parser.add_argument(
        '--host',
        default='192.168.1.2',
        help='Host address to listen on (default: 192.168.1.2)'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=7777,
        help='Port number to listen on (default: 7777)'
    )
    parser.add_argument(
        '--log',
        dest='log_file',
        help='Enable logging to specified file'
    )
    
    args = parser.parse_args()
    udp_listener(host=args.host, port=args.port, log_file=args.log_file)
