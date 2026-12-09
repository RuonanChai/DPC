"""Read-only RAD parser (header + chunk properties). Mirrors spark-lib rad.rs decoders."""
import struct,json,zlib,numpy as np
A={"hobbiton":"/home/ruonanchai/research/DLS/spark-main/paper_materials/tijerin_w6_hobbiton-lod.rad",
"poland":"/home/ruonanchai/research/DLS/spark-main/paper_materials/poland-lod.rad",
"cozy":"/home/ruonanchai/research/DLS/spark-main/paper_materials/cozy-spaceship_2-lod.rad",
"coit":"/home/ruonanchai/research/DLS/spark-main/examples/streaming-lod/coit-40m-sh1-lod.rad"}
def header(p):
    f=open(p,'rb'); h=f.read(8); n=struct.unpack('<I',h[4:])[0]; m=json.loads(f.read(n)); base=8+((n+7)//8)*8
    return f,m,base
def chunk_raw(f,m,base,ci):
    c=m['chunks'][ci]; f.seek(base+c['offset']); return f.read(c['bytes'])
def chunk(raw):
    k=struct.unpack('<I',raw[4:8])[0]; cm=json.loads(raw[8:8+k]); p0=8+((k+7)//8)*8+8
    # payload starts after aligned meta + u64 payload bytes
    out={}
    for pr in cm['properties']:
        b=raw[p0+pr['offset']:p0+pr['offset']+pr['bytes']]
        if pr.get('compression')=='gz': b=zlib.decompress(b,-15)
        out[pr['property']]=(pr,b)
    return cm,out
