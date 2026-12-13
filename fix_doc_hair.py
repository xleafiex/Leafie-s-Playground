"""Stage a Doc-only raster metadata fix using a local, legally supplied lpactors pair."""
import argparse,hashlib,struct
from pathlib import Path
def correct(data):
    raw = bytearray(data)
    if raw.count(b'hair_young\0') != 1:
        raise ValueError('expected one hair_young texture')
    off = raw.index(b'hair_young\0')
    if raw[off+32:off+38]!=b'haira\0' or struct.unpack_from('<I',raw,off-8)[0]!=8:
        raise ValueError('unexpected texture header')
    fmt,alpha,w,h,depth,levels,typ,dxt,size=struct.unpack_from('<IIHH4BI',raw,off+64)
    if (alpha,w,h,depth,levels,typ,dxt,size)!=(1,128,128,16,1,4,1,8192) or fmt not in (256,512):
        raise ValueError('not the supported alpha DXT1 texture')
    pixels=raw[off+84:off+84+size]
    transparent=sum((v>>s&3)==3 for a,b,v in struct.iter_unpack('<HHI',pixels) if a<=b for s in range(0,32,2))
    if transparent!=8388:
        raise ValueError('unexpected mask')
    # D3D8 DXT1 decoded via the D3D11 conversion path loses alpha if this says 565.
    raw[off+65]=1
    return bytes(raw), off+65
def stage(source,out):
    if source.resolve()==out.resolve():
        raise ValueError('stage to a new directory')
    index=(source/'lpactors.dir').read_bytes()
    old=(source/'lpactors.img').read_bytes()
    [(a,b)]=[(a*2048,b*2048) for a,b,n in struct.iter_unpack('<II24s',index) if n.split(b'\0')[0].lower()==b'lpdoc.txd']
    original=old[a:a+b]
    fixed,byte=correct(original)
    assert correct(fixed)[0]==fixed
    patched=old[:a]+fixed+old[a+b:]
    assert old[:a+byte]==patched[:a+byte] and old[a+byte+1:]==patched[a+byte+1:]
    out.mkdir(parents=True,exist_ok=False)
    (out/'lpactors.dir').write_bytes(index)
    (out/'lpactors.img').write_bytes(patched)
    print('offset',a+byte,'original',old[a+byte],'new',patched[a+byte])
    for blob in (old,patched):print(hashlib.sha256(blob).hexdigest())
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    stage(args.source,args.out)
