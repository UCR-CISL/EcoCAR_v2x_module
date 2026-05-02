import struct
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple

class MessageType(Enum):
    """V2X message types"""
    MAP = 18
    SPaT = 19
    BSM = 20

@dataclass
class V2XHeader:
    """V2X packet header structure"""
    magic: str
    version: int
    header_len: int
    msg_type: MessageType
    payload_len: int
    timestamp_ms: int
    psid: int
    channel: int
    src_mac: str
    reserved: int

class V2XDecoder:
    """Decoder for V2X packets with 32-byte header and J2735 payload"""
    
    HEADER_SIZE = 32
    MAGIC_NUMBER = 0x56325831  # "V2X1"
    VERSION = 1
    
    @staticmethod
    def decode_mac(mac_bytes: bytes) -> str:
        """Convert 6-byte MAC address to string format"""
        return ':'.join(f'{b:02x}' for b in mac_bytes)
    
    @staticmethod
    def decode_packet(data: bytes) -> Tuple[Optional[V2XHeader], Optional[bytes]]:
        """
        Decode a V2X packet into header and payload
        
        Args:
            data: Raw packet data bytes
            
        Returns:
            Tuple of (V2XHeader, payload_bytes) or (None, None) if invalid
        """
        if len(data) < V2XDecoder.HEADER_SIZE:
            print(f"Error: Packet too small ({len(data)} bytes, need {V2XDecoder.HEADER_SIZE})")
            return None, None
        
        try:
            # Unpack header (32 bytes) - big-endian (network byte order)
            # Format: I H H H H Q I B 6s B
            # Uses htonl/htons encoding (network byte order from C code)
            header_data = struct.unpack(
                '>IHHHHQIB6sB',
                data[:V2XDecoder.HEADER_SIZE]
            )
            
            magic, version, header_len, msg_type, payload_len, \
            timestamp_ms, psid, channel, src_mac_bytes, reserved = header_data
            
            # Validate magic number
            if magic != V2XDecoder.MAGIC_NUMBER:
                print(f"Error: Invalid magic number: 0x{magic:08x} (expected 0x{V2XDecoder.MAGIC_NUMBER:08x})")
                return None, None
            
            # Validate version
            if version != V2XDecoder.VERSION:
                print(f"Error: Invalid version: {version} (expected {V2XDecoder.VERSION})")
                return None, None
            
            # Validate header length
            if header_len != V2XDecoder.HEADER_SIZE:
                print(f"Error: Invalid header length: {header_len} (expected {V2XDecoder.HEADER_SIZE})")
                return None, None
            
            # Validate message type
            try:
                msg_type_enum = MessageType(msg_type)
            except ValueError:
                print(f"Error: Invalid message type: {msg_type}")
                return None, None
            
            # Extract payload
            payload = data[V2XDecoder.HEADER_SIZE:V2XDecoder.HEADER_SIZE + payload_len]
            
            if len(payload) != payload_len:
                print(f"Warning: Payload size mismatch ({len(payload)} bytes vs declared {payload_len})")
            
            # Create header object
            header = V2XHeader(
                magic=f"0x{magic:08x}",
                version=version,
                header_len=header_len,
                msg_type=msg_type_enum,
                payload_len=payload_len,
                timestamp_ms=timestamp_ms,
                psid=psid,
                channel=channel,
                src_mac=V2XDecoder.decode_mac(src_mac_bytes),
                reserved=reserved
            )
            
            return header, payload
            
        except struct.error as e:
            print(f"Error: Failed to unpack header: {e}")
            return None, None
    
    @staticmethod
    def print_header(header: V2XHeader) -> None:
        """Pretty print the V2X header"""
        print("=" * 50)
        print("V2X PACKET HEADER")
        print("=" * 50)
        print(f"Magic:        {header.magic} (V2X1)")
        print(f"Version:      {header.version}")
        print(f"Header Len:   {header.header_len} bytes")
        print(f"Message Type: {header.msg_type.name} ({header.msg_type.value})")
        print(f"Payload Len:  {header.payload_len} bytes")
        print(f"Timestamp:    {header.timestamp_ms} ms")
        print(f"PSID:         {header.psid}")
        print(f"Channel:      {header.channel}")
        print(f"Source MAC:   {header.src_mac}")
        print(f"Reserved:     {header.reserved}")
        print("=" * 50)


if __name__ == "__main__":
    # Example: Create a test packet
    import time
    
    # Create a simple test packet
    magic = 0x56325831  # "V2X1"
    version = 1
    header_len = 32
    msg_type = 20  # BSM
    payload_len = 100
    timestamp_ms = int(time.time() * 1000)
    psid = 0x74
    channel = 172
    src_mac = bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff])
    reserved = 0
    
    # Pack header (big-endian to match C encoding)
    header_bytes = struct.pack(
        '>IHHHHQIB6sB',
        magic, version, header_len, msg_type, payload_len,
        timestamp_ms, psid, channel, src_mac, reserved
    )
    
    # Add dummy payload
    payload = b'\x00' * payload_len
    test_packet = header_bytes + payload
    
    # Decode and print
    print(f"Test packet size: {len(test_packet)} bytes\n")
    header, payload = V2XDecoder.decode_packet(test_packet)
    
    if header:
        V2XDecoder.print_header(header)
        print(f"\nPayload size: {len(payload)} bytes")
        print(f"First 32 bytes of payload: {payload[:32].hex()}")
