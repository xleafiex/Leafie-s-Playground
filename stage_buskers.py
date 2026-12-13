"""Append authenticated-format local GTA III PS2 buskers to a private staged era copy."""
import argparse, struct, shutil
from pathlib import Path
from import_liberty_city import index_images, read_entry, FMT, SECTOR
from liberty_city_peds import PedestrianRig, payload, chunks, chunk, BONES

def body(data, name):
    # These PS2 DFFs have stale outer sizes. Read the actual 16 complete
    # child atomics from this member only; never read into another member.
    top = list(chunks(data[12:]))
    if struct.unpack_from('<I',data)[0]!=16 or sum(t==20 for t,_,_ in top)!=16:
        raise ValueError('Expected one full PS2 body')
    frames = next(b for t,_,b in top if t==14)
    names = [payload(e,0x253f2fe).rstrip(b'\0').decode().lower() for t,_,e in chunks(frames) if t==3]
    if names[0]!=name or set(names[1:])!=set(BONES):
        raise ValueError('Unsupported body rig')
    mapped=[struct.unpack_from('<II',payload(b,1)) for t,_,b in top if t==20]
    if sorted(k for k,_ in mapped)!=list(range(1,17)) or sorted(j for _,j in mapped)!=list(range(16)):
        raise ValueError('Incomplete part mapping')
    def geometry(t,v,b):
        if t==1:
            if struct.unpack_from('<I',b)[0]!=53:
                raise ValueError('Unexpected PS2 geometry')
            b=struct.pack('<I',0x10034)+b[4:]
        return chunk(t,v,b)
    def part(t,v,b):
        if t==15:
            b=b''.join(geometry(*c) for c in chunks(b))
        return chunk(t,v,b)
    return chunk(16,772,b''.join(chunk(t,v,b''.join(part(*c) for c in chunks(b)) if t==26 else b)
                                 for t,v,b in top))

def texture(data, name):
    fields=list(chunks(payload(payload(data,22),21)))
    if fields[0][2][:4]!=b'PS2\0' or fields[1][2].rstrip(b'\0').lower()!=name.encode():
        raise ValueError('Unexpected texture name or platform')
    (_,_,meta),(_,_,raster)=chunks(fields[3][2])
    if struct.unpack_from('<4I',meta)!=(128,128,8,0x2504) or len(raster)!=17408:
        raise ValueError('Expected unswizzled PAL8 PS2 texture')
    palette=bytearray()
    for i in range(256):
        j=(i&231)|((i&8)<<1)|((i&16)>>1)
        r,g,b,a=raster[16384+j*4:16388+j*4]
        palette.extend((r,g,b,min(255,(a*255+64)//128)))
    native=struct.pack('<II32s32sIIHH4B',8,0x1102,name.encode(),b'',0x2600,0,128,128,8,1,4,0)
    native+=palette+struct.pack('<I',16384)+raster[:16384]
    emit=lambda tag,b:chunk(tag,0x0800ffff,b)
    return emit(22,emit(1,struct.pack('<I',1))+emit(21,emit(1,native)+emit(3,b''))+emit(3,b''))

def stage(iso, vice, era, data, dest):
    if dest.exists() or data.resolve() in dest.resolve().parents or era.resolve() in dest.resolve().parents:
        raise ValueError('Choose new staging folder outside inputs')
    if any(line.strip().split(',')[0].strip() in ('5185','5186','5187','5188')
           for path in list(data.rglob('*.ide'))+[era/'era.ide'] for line in path.read_text('latin1').splitlines()):
        raise ValueError('Optional slots occupied')
    rig=PedestrianRig(read_entry(index_images(vice,('gta3',))['male01.dff']))
    with iso.open('rb') as f:
        size=iso.stat().st_size
        def read(sec,num):
            if not 0 < num <= 4*1024*1024 or sec*2048+num > size:
                raise ValueError('Unexpected ISO extent')
            f.seek(sec*2048)
            return f.read(num)
        p=read(16,2048)
        if p[1:6]!=b'CD001':
            raise ValueError('Expected ISO9660')
        def pair(b):
            return struct.unpack_from('<I',b,2)[0],struct.unpack_from('<I',b,10)[0]
        def members(extent):
            block=read(*extent)
            pos=0
            while pos<len(block):
                if not block[pos]:
                    pos=(pos//2048+1)*2048
                    continue
                e=block[pos:pos+block[pos]]
                pos+=len(e)
                if len(e)<34 or len(e)<33+e[32]:
                    raise ValueError('Malformed directory entry')
                name=e[33:33+e[32]].split(b';')[0].decode('ascii')
                if name not in (chr(0),chr(1)):
                    yield name,pair(e)
        root=dict(members(pair(p[156:])))
        files=dict(members(root['MODELS']))
        start,length=files['GTA3.IMG']
        models={r.split(bytes(1))[0].lower().decode():(o,k)
                for o,k,r in struct.iter_unpack('<II24s',read(*files['GTA3.DIR']))}
        def raw(name):
            o,k=models[name]
            if (o+k)*2048>length:
                raise ValueError('Invalid IMG member extent')
            return read(start+o,k*2048)

        entries={}
        rows=[]
        for i in range(1,5):
            n=f'busker{i}'
            entries['iii_'+n+'.dff']=rig.convert(body(raw(n+'.dff'),n))
            entries['iii_'+n+'.txd']=texture(raw(n+'.txd'),n)
            rows.append(f'{5184+i}, iii_{n}, iii_{n}, CIVMALE, STAT_STREET_GUY, man, 0, null, 0, 0')
    directory=(era/'era.dir').read_bytes()
    if any(rawname.split(b'\0')[0].decode().lower() in entries for o,k,rawname in FMT.iter_unpack(directory)):
        raise ValueError('Already installed')
    ide=(era/'era.ide').read_text('latin1')
    if ide.count('\npeds\n')!=1:raise ValueError('Expected one ped section')
    ide=ide.replace('\npeds\n','\npeds\n'+'\n'.join(rows)+'\n')
    lines=(era/'rosters.dat').read_text('latin1').splitlines()
    males={a[0] for line in ide.splitlines() if len(a:=[t.strip() for t in line.split(',')])>=4 and a[3]=='CIVMALE'}
    count=0
    for k,line in enumerate(lines):
        slots=line.split()
        if not slots or slots[0]!='peds' or '5183' in slots:continue
        j=next((j for j in range(len(slots)-1,0,-1) if slots[j] in males and slots[j] in slots[1:j]),None)
        if j:
            slots[j]=str(5185+count%4)
            lines[k]=' '.join(slots)
            count+=1
    if count<4:raise ValueError('Not enough duplicate civilian slots')
    dest.mkdir(parents=True)
    for component in ('era.img','vehicles.col','carcols.dat'):
        shutil.copyfile(era/component,dest/component)
    with (dest/'era.img').open('ab') as image:
        for n,b in entries.items():
            size=(len(b)+SECTOR-1)//SECTOR
            directory+=FMT.pack(image.tell()//SECTOR,size,n.encode())
            image.write(b.ljust(size*SECTOR,b'\0'))
    (dest/'era.dir').write_bytes(directory)
    (dest/'era.ide').write_text(ide,'latin1')
    (dest/'rosters.dat').write_text('\n'.join(lines)+'\n','latin1')
    print('Staged',count,'rotation slots', {k:len(v) for k,v in entries.items()})

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('iso','vice','era','data','dest'):
        ap.add_argument(key,type=Path)
    stage(**vars(ap.parse_args()))
