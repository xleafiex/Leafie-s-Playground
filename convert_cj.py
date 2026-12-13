"""Convert five local GTA SA player clips into an optional, isolated CJ bank."""
from pathlib import Path
import struct,sys,math
def bank(sa,target,converter):
    names={'walk_player','run_player','sprint_civi','idle_stance','walk_start'}
    raw=sa/'anim/ped.ifp'
    tags=converter.VC_BONES|{2000,2001}
    clips=converter.convert_ifp(raw,target,'lp_cj',names=names,bone_filter=lambda _:converter.VC_BONES|{44,54},bone_remap={44:2000,54:2001})
    assert len(clips)==5 and {c['name'].lower() for c in clips}==names
    def children(d,k=0):
        while k<len(d):
            typ,n=struct.unpack_from('<4sI',d,k)
            yield typ,d[k+8:k+8+n]
            k+=8+((n+3)&~3)
        assert k==len(d)
    data=target.read_bytes()
    parts=list(children(data[8:]))
    out=converter.chunk(*parts[0])
    for i in range(1,len(parts),2):
        name=parts[i][1].split(b'\0')[0].lower()
        out+=converter.chunk(b'NAME',b'cj_'+name+b'\0')+converter.chunk(*parts[i+1])
        tracks={}
        for typ,v in list(children(parts[i+1][1]))[1:]:
            info,keys=list(children(v))
            frames,_,_,bone=struct.unpack_from('<4I',info[1],28)
            assert frames and bone not in tracks
            tracks[bone]=list(struct.iter_unpack('<8f' if keys[0]==b'KRT0' else '<5f',keys[1]))
            assert len(tracks[bone])==frames
        assert set(tracks)==tags
        print(name,len(tracks),[len(tracks[b]) for b in (21,22,23,24,31,32,33,34)])
    data=converter.chunk(b'ANPK',out)
    target.write_bytes(data)
    h=2166136261
    for x in data:h=((h^x)*16777619)&0xffffffff
    print(len(data),hex(h))
if __name__=='__main__':
    sys.path.insert(0,str(Path(sys.argv[1])/'leaf-modules/bmx'))
    import convert_assets
    bank(Path(sys.argv[2]),Path(sys.argv[3]),convert_assets)

