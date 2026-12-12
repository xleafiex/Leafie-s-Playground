"""Stage optional Harwood and Novy data in a fresh local era directory. Never distribute donor art."""
import argparse
from pathlib import Path
import shutil
from import_liberty_city import FMT, SECTOR, read_entry, index_images
from liberty_city_peds import PedestrianRig, chunks, chunk, payload, BONES

def full_body(raw, name):
    for kind, version, body in chunks(raw):
        if kind != 16:
            continue
        frames = [payload(data, 0x253f2fe).rstrip(b'\x00').decode('ascii').lower()
                  for tag, _, data in chunks(payload(body, 14)) if tag == 3]
        if frames and frames[0] == name and set(BONES).issubset(frames):
            return chunk(kind, version, body)
    raise ValueError('Missing complete GTA III pedestrian: '+name)

def stage(iii, vice, data, dest):
    if dest.exists() or data.resolve() in dest.resolve().parents:
        raise ValueError("Choose a new empty staging path outside game data")
    era = data / "era"
    donor = index_images(iii, ("gta3",))
    rig = PedestrianRig(read_entry(index_images(vice, ("gta3",))["male01.dff"]))
    if any(line.strip().split(',')[0].strip() in ('5183','5184')
           for path in data.rglob('*.ide') for line in path.read_text('latin1').splitlines()):
        raise ValueError('Reserved optional ped slots occupied')
    models = {}
    for name in ('darkel','novy'):
        models['iii_'+name+'.dff'] = rig.convert(full_body(read_entry(donor[name+'.dff']), name))
        models['iii_'+name+'.txd'] = read_entry(donor[name+'.txd'])
    directory = (era/'era.dir').read_bytes()
    existing = {raw.split(b'\0')[0].decode('ascii').lower() for _,_,raw in FMT.iter_unpack(directory)}
    if existing.intersection(models):
        raise ValueError('Duplicate model names')
    ide = (era/'era.ide').read_text('latin1')
    if ide.count('\npeds\n') != 1:
        raise ValueError("Expected a single ped section")
    ide = ide.replace('\npeds\n', '\npeds\n5183, iii_novy, iii_novy, CIVMALE, STAT_STREET_GUY, man, 0, null, 0, 0\n5184, iii_darkel, iii_darkel, CIVMALE, STAT_TRAMP_MALE, man, 0, null, 0, 0\n')
    lines = (era/'rosters.dat').read_text('latin1').splitlines()
    replaced = 0
    males = {a[0] for line in ide.splitlines() if len(a:=[t.strip() for t in line.split(',')])>=4 and a[3]=='CIVMALE'}
    for i,line in enumerate(lines):
        slots=line.split()
        if slots[:1]!=['peds']:
            continue
        # One repeated slot in alternating groups; never remove a unique model.
        if sum(s.startswith('peds ') for s in lines[:i])%2:
            continue
        slot=next((j for j in range(len(slots)-1,0,-1) if slots[j] in males and slots[j] in slots[1:j]),None)
        if slot:
            slots[slot]='5183'
            lines[i]=' '.join(slots)
            replaced+=1
    if not replaced:
        raise ValueError("No duplicated civilian slot found")
    dest.mkdir(parents=True)
    for filename in ('era.img','vehicles.col','carcols.dat'):
        shutil.copyfile(era/filename,dest/filename)
    with (dest/'era.img').open('ab') as img:
        for name, body in models.items():
            assert img.tell()%SECTOR==0
            length=(len(body)+SECTOR-1)//SECTOR
            directory+=FMT.pack(img.tell()//SECTOR,length,name.encode('ascii'))
            img.write(body.ljust(length*SECTOR,b'\0'))
    (dest/'era.dir').write_bytes(directory)
    (dest/'era.ide').write_text(ide,'latin1')
    (dest/'rosters.dat').write_text('\n'.join(lines)+'\n','latin1')
    print('Novy slots:',replaced,'staged:',{k:len(v) for k,v in models.items()})

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('iii','vice','data','dest'):
        ap.add_argument(key,type=Path)
    stage(**vars(ap.parse_args()))
