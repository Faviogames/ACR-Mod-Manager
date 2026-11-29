"""Reviewed Sando recipe import; native rows/textures always come from this game."""
from copy import deepcopy
from pathlib import Path
import base64
import hashlib
import json
import re
import struct
import zlib

import wr_content_transaction as tx
from wr_content import MAIN, TABLES, read, validate_references
from wr_content_physics import rename
from wr_content_tools import run
from wr_menu_tables import _rows, _row_map, _field, _reference, _by_table


def package_folder(folder):
    folder = Path(folder)
    for candidate in (folder/'files/stage', folder/'stage', folder):
        if (candidate/'pakchunk99-ChileBioBio_P.utoc').is_file() and (candidate.parent/'stage.json').is_file():
            return candidate
    return folder


def metadata_folder(folder):
    folder = Path(folder)
    return folder.parent if folder.name == 'stage' and (folder.parent/'stage.json').is_file() else None


def checked_bytes(path, expected, root):
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError('Archivo de Sando ausente o enlazado: '+str(path))
    if path.stat().st_size!=expected['size']:raise ValueError('Tamaño del archivo Sando incorrecto: '+path.name)
    raw=path.read_bytes()
    if len(raw)!=expected['size'] or hashlib.sha256(raw).hexdigest()!=expected['sha256']:
        raise ValueError('Metadatos o imagen de Sando sin revisar: '+path.name)
    return raw


def png_rgba(raw):
    """Only the reviewed 8-bit noninterlaced RGB/RGBA files; bounded decoding."""
    if raw[:8]!=b'\x89PNG\r\n\x1a\n' or len(raw)>8*1024*1024: raise ValueError('PNG de Sando inválido')
    pos=8;compressed=bytearray();header=None
    while pos<len(raw):
        size=struct.unpack_from('>I',raw,pos)[0];kind=raw[pos+4:pos+8];end=pos+8+size
        if end+4>len(raw) or zlib.crc32(raw[pos+4:end])&0xffffffff!=struct.unpack_from('>I',raw,end)[0]:
            raise ValueError('PNG truncado o CRC inválido')
        block=raw[pos+8:end]
        if kind==b'IHDR':header=struct.unpack('>2I5B',block)
        elif kind==b'IDAT':compressed.extend(block)
        elif kind==b'IEND':break
        pos=end+4
    if not header:raise ValueError('PNG sin cabecera')
    width,height,depth,color,compression,filtering,interlace=header
    if not (0<width<=2048 and 0<height<=2048 and depth==8 and color in (2,6) and compression==filtering==interlace==0):
        raise ValueError('Formato PNG de Sando no soportado')
    channels=3 if color==2 else 4;stride=width*channels;expected=(stride+1)*height
    decoder=zlib.decompressobj();scan=decoder.decompress(bytes(compressed),expected+1)
    if len(scan)!=expected or not decoder.eof or decoder.unconsumed_tail or decoder.unused_data:raise ValueError('Tamaño PNG inválido')
    result=bytearray();previous=bytearray(stride)
    def paeth(a,b,c):
        p=a+b-c;da,db,dc=abs(p-a),abs(p-b),abs(p-c)
        return a if da<=db and da<=dc else b if db<=dc else c
    for y in range(height):
        start=y*(stride+1);mode=scan[start];row=bytearray(scan[start+1:start+1+stride])
        if mode>4:raise ValueError('Filtro PNG desconocido')
        for x in range(stride):
            left=row[x-channels] if x>=channels else 0;above=previous[x];corner=previous[x-channels] if x>=channels else 0
            add=(0,left,above,(left+above)//2,paeth(left,above,corner))[mode]
            row[x]=(row[x]+add)&255
        for x in range(0,stride,channels):result.extend((row[x],row[x+1],row[x+2],row[x+3] if channels==4 else 255))
        previous=row
    return width,height,bytes(result)


def replace_pixels(template, png):
    data=deepcopy(template);width,height,rgba=png_rgba(png);export=data['Exports'][0]
    size=next(p for p in export['Data'] if p['Name']=='ImportedSize')['Value'][0]['Value']
    if size!=[width,height]:raise ValueError('La imagen cambió de dimensiones; necesita revisión')
    extra=bytearray(base64.b64decode(export['Extras']));prefix=export['SerialSize']-len(extra)
    if extra.count(b'PF_B8G8R8A8\0')!=1:raise ValueError('La plantilla UI nativa no es BGRA8')
    resources=data.get('DataResources') or []
    if not resources:raise ValueError('La plantilla UI no tiene píxeles internos')
    for resource in resources:
        start=resource['SerialOffset']-prefix;count=resource['SerialSize'];end=start+count
        if not (0<=start<end<=len(extra)-12) or resource['LegacyBulkDataFlags']!=72:
            raise ValueError('Bulk UI nativo no soportado')
        w,h,d=struct.unpack_from('<3i',extra,end)
        if d!=1 or not 0<w<=width or not 0<h<=height or count!=w*h*4:raise ValueError('Mip UI inválido')
        pixels=bytearray(count)
        for y in range(h):
            for x in range(w):
                src=((y*height//h)*width+x*width//w)*4;dst=(y*w+x)*4
                pixels[dst:dst+4]=bytes((rgba[src+2],rgba[src+1],rgba[src],rgba[src+3]))
        extra[start:end]=pixels
    export['Extras']=base64.b64encode(extra).decode()
    return data


def text(prop,value):
    prop.update(HistoryType='None',Namespace=None,CultureInvariantString=value,Value=None)
    prop.pop('TableId',None)


def reference(prop,table,row):
    _field(prop,'Table')['Value']=table;_field(prop,'Row')['Value']=row


def references(prop,table,rows,sample=None):
    sample=deepcopy(prop['Value'][0] if prop['Value'] else sample)
    if sample is None:raise ValueError('Plantilla DBReference ausente')
    prop.pop('DummyStruct',None)
    prop['Value']=[]
    for index,row in enumerate(rows):
        item=deepcopy(sample);item['Name']=str(index);reference(item,table,row);prop['Value'].append(item)


def soft(prop,package):
    path=prop['Value']['AssetPath'];path.update(PackageName=package,AssetName=package.rsplit('/',1)[-1])


def f32(number):return struct.unpack('<f',struct.pack('<f',number))[0]


def registration_rows(baseline, recipe):
    tables=deepcopy(baseline)
    for asset in tables.values():asset['Exports'][0]['Table']['Data']=[]
    def clone(table,key,new):
        row=deepcopy(_row_map(baseline,table)[key]);row['Name']=new
        _rows(_by_table(tables,table)).append(row);return row
    location=None
    for stage in recipe['stages']:
        track=clone('DT_Tracks',stage['clone_track'],stage['track_row'])
        text(_field(track,'Name'),stage['track_name']);reference(_field(track,'Asset'),'Levels',stage['level_row'])
        reference(_field(track,'Location'),'TracksLocations',stage['location_row'])
        references(_field(track,'Variants'),'TracksVariants',[v['row'] for v in stage['variants']])
        references(_field(track,'RaceEventTypes'),'RaceEventTypes',stage['race_event_types'],_field(track,'Asset'))
        original=_reference(_field(_row_map(baseline,'DT_Tracks')[stage['clone_track']],'Asset'))[1]
        level=clone('DT_Levels',original,stage['level_row']);soft(_field(level,'Value'),stage['level_package'])
        for variant in stage['variants']:
            row=clone('DT_TracksVariants',variant['clone'],variant['row'])
            text(_field(row,'Name'),variant['short_name']);text(_field(row,'StageName'),variant['stage_name'])
            reference(_field(row,'Track'),'Tracks',stage['track_row'])
            _field(row,'Length')['Value']=f32(variant['length_km'])
            elevation=_field(row,'Elevation')['Value'][0]['Value'];elevation.update(X=variant['elevation_m'][0],Y=variant['elevation_m'][1])
            _field(row,'ElevationAtStart')['Value']['Value']=f32(variant['elevation_start_m'])
            _field(row,'AverageRoadWidness')['Value']=f32(variant['road_width_m'])
            for name,value in zip(('Latitude','Longitude'),variant['start_lat_lon']):_field(_field(row,'StartLocation'),name)['Value']=round(value*360000)
            reference(_field(row,'WeatherConfig'),'WeatherTrackConfigs',variant['weather_row'])
            layers=_field(row,'DataLayers');common=_field(_field(layers,'Common'),'Value');common.update(Value=[],DummyStruct=None)
            _field(layers,'RaceEventTypes')['Value']=[]
            sectors=_field(row,'Sectors');sample=deepcopy(sectors['Value'][0]);sectors['Value']=[]
            for index,length in enumerate(variant['sectors_km']):
                sector=deepcopy(sample);sector['Name']=str(index);_field(sector,'Length')['Value']=f32(length);sectors['Value'].append(sector)
        if stage['new_location']:
            location=clone('DT_TracksLocations',stage['clone_location'],stage['location_row'])
            text(_field(location,'Name'),stage['location_title']);text(_field(location,'HistoryAndTrivia'),stage['location_description'])
            reference(_field(location,'Country'),'Countries',stage['location_country'])
            reference(_field(location,'Logo'),'TracksLocationsLogos',stage['location_row'])
            reference(_field(location,'BackgroundImage'),'TracksLocationsBackgrounds',stage['location_row'])
            reference(_field(location,'DefaultVariant'),'TracksVariants',stage['variants'][0]['row'])
            for table,slot in (('DT_TracksLocationsLogos','Logo'),('DT_TracksLocationsBackgrounds','Background')):
                row=clone(table,stage['clone_location'],stage['location_row'])
                soft(_field(row,'Value'),'/Game/Data/UITextures/Tracks/'+stage['location_tex']+slot)
    if location is None:raise ValueError('Receta Sando sin ubicación')
    references(_field(location,'Tracks'),'Tracks',[stage['track_row'] for stage in recipe['stages']])
    return {path:asset for path,asset in tables.items() if _rows(asset)}


def read_metadata(folder):
    base=metadata_folder(folder)
    if base is None:raise ValueError('Selecciona la carpeta completa de Sando con files/stage.json')
    if (base/'stage.json').stat().st_size>256*1024:raise ValueError('Metadatos Sando demasiado grandes')
    if (base/'stage.json').is_symlink() or not (base/'stage.json').resolve().is_relative_to(base.resolve()):raise ValueError('Metadatos Sando enlazados')
    metadata=read(base/'stage.json')
    if not isinstance(metadata,dict):raise ValueError('Metadatos Sando inválidos')
    return base,metadata


def prepare(manager, folder, identity, destination):
    from wr_content_sando import catalogue,releases
    from wr_content_reviewed import check_files
    base,metadata=read_metadata(folder)
    version=metadata.get('version','')
    if not isinstance(version,str) or len(version)>32 or not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',version):raise ValueError('Versión Sando inválida')
    candidates=[v for v in releases(catalogue()['sando_cl_biobio']) if v.get('recipe_import')]
    known=next((v for v in candidates if v['version']==version),candidates[0] if candidates else None)
    if known is None or metadata.get('id')!='cl_biobio' or metadata.get('format')!=1 or metadata.get('acr_builds')!=['26756580']:
        raise ValueError('Versión del paquete Sando sin revisar')
    if identity['schema'] not in known['compatible_schemas']:raise ValueError('Sando no es compatible con esta build')
    check_files(manager,folder,known['files'])
    spec=known['recipe_import']
    raw=checked_bytes(folder/'registration.json',spec['registration'],base);recipe=json.loads(raw)
    listing=manager.tools.listing(folder/(known['stem']+'.utoc'))
    if any(path in TABLES for path in listing) or any('acr/Content/Levels/'+track+'.umap' not in listing for track in known['tracks']):
        raise ValueError('El nivel Sando no coincide con el registro revisado')
    pngs={slot:checked_bytes(base/path,info,base) for slot,(path,info) in ((slot,(item['path'],item)) for slot,item in spec['images'].items())}
    manager.log('Preparando BioBio desde su registro original, sin instalar el gestor de Sando…')
    with tx.temporary_directory(manager.state,prefix='sando-') as temporary:
        scratch=Path(temporary);native=scratch/'native'
        baseline,_=manager.tools.extract_stock(native,scratch);selected=registration_rows(baseline,recipe)
        assets={};first=recipe['stages'][0]
        with manager.tools.stock_view(scratch) as view:
            for table,slot in (('DT_TracksLocationsLogos','Logo'),('DT_TracksLocationsBackgrounds','Background')):
                template=_field(_row_map(baseline,table)[first['clone_location']],'Value')['Value']['AssetPath']['PackageName']
                run(manager.tools.ret,'to-legacy',view,native,'-f',template.removeprefix('/Game/'),'--version','UE5_6','--no-shaders')
                source=native/'acr/Content'/(template.removeprefix('/Game/')+'.uasset')
                target='/Game/Data/UITextures/Tracks/'+first['location_tex']+slot
                texture=rename(replace_pixels(manager.tools.dump(source,scratch),pngs[slot]),template,target)
                output=scratch/'authored/acr/Content'/(target.removeprefix('/Game/')+'.uasset')
                manager.tools.write(texture,output,scratch)
                for path in (output,output.with_suffix('.uexp')):
                    data=path.read_bytes();assets[path.relative_to(scratch/'authored').as_posix()]=dict(size=len(data),sha256=hashlib.sha256(data).hexdigest(),data=base64.b64encode(data).decode())
        data=dict(schema='stage-content/1',producer='SandoRallyReviewed',id='sando_cl_biobio',track=known['tracks'][0],tracks=known['tracks'],
                  version=version,recipe_sha256=spec['registration']['sha256'],files=known['files'],compatible_schemas=known['compatible_schemas'],companion=known['companion'],
                  built_with='ACR 26756580',penalty_seconds=None,display_name='Chile BioBio + Reverse',author='Sando Rally',compatibility_scope='menu',
                  catalog_origin='reviewed-sando-recipe/1',credits=known['credits'],licence=known['licence'],tables=selected,assets=assets)
        data['source_images']={slot:dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),data=base64.b64encode(raw).decode()) for slot,raw in pngs.items()}
        png=pngs['Background'];data['preview']=dict(size=len(png),sha256=hashlib.sha256(png).hexdigest(),data=base64.b64encode(png).decode(),kind='location')
        tx.save(destination,data);manager.load_manifest(destination,identity,files_root=folder)
    return destination


def _canonical(row, asset):
    from wr_content_imports import remap_row
    destination={'Imports':[]};row=remap_row(row,asset,destination)
    def clean(value):
        if isinstance(value,dict):return {k:clean(v) for k,v in value.items() if v is not None}
        if isinstance(value,list):return [clean(v) for v in value]
        return value
    return clean([row,destination['Imports']])


def validate_generated_registry(manager, data, known, toc):
    """Retire a generated registry only if ALL its rows/images match the reviewed merge."""
    from wr_content_catalog import read_menu
    from wr_menu_tables import merge_menu_tables
    spec=known.get('recipe_import')
    if data.get('catalog_origin')!='reviewed-sando-recipe/1' or not spec:
        raise ValueError('El registro externo cambió; añade la carpeta completa de Sando 0.4.5')
    signatures=[manager.hashes.file(toc.with_suffix(ext)) for ext in ('.pak','.utoc','.ucas')]
    key=hashlib.sha256(json.dumps([signatures,data['tables'],data.get('source_images'),manager.identity()],sort_keys=True).encode()).hexdigest()
    validated=getattr(manager,'_sando_validated_registries',set())
    if key in validated:return
    allowed=TABLES|{'acr/Content/Data/UITextures/Tracks/T_SandoChile'+slot+'.uasset' for slot in ('Logo','Background')}
    contents=manager.tools.listing(toc)
    required={MAIN+path for path in data['tables']}
    extras=set(contents)-allowed
    if not required<=set(contents) or any(not path.startswith(MAIN+'TrackSelection/DT_') for path in extras):
        raise ValueError('El registro Sando también contiene archivos no soportados; se conserva: '+str(toc))
    run(manager.tools.ret,'verify',toc)
    with tx.temporary_directory(manager.state,prefix='sando-') as temporary:
        scratch=Path(temporary);baseline,_=manager.tools.extract_stock(scratch/'native',scratch)
        expected,_=merge_menu_tables(baseline,data['tables'],data['tracks'])
        donor=read_menu(manager,toc,scratch/'donor')
        for relative in extras:
            native=scratch/'native'/relative;source=scratch/'donor'/relative
            if not native.is_file() or not source.is_file():
                raise ValueError('El registro Sando contiene archivos no soportados; se conserva: '+str(toc))
            path=relative[len(MAIN):]
            expected[path]=manager.tools.dump(native,scratch);donor[path]=manager.tools.dump(source,scratch)
        for path,asset in donor.items():
            target=expected[path]
            if len(asset['Exports'])!=1 or len(target['Exports'])!=1:
                raise ValueError('El registro Sando contiene exports no soportados; se conserva: '+str(toc))
            a,b=asset['Exports'][0],target['Exports'][0]
            class_ref=lambda export:dict(Name='Class',**{'$type':'UAssetAPI.PropertyTypes.Objects.ObjectPropertyData, UAssetAPI'},Value=export['ClassIndex'])
            if (a['$type']!=b['$type'] or a['ObjectName']!=b['ObjectName']
                    or _canonical(class_ref(a),asset)!=_canonical(class_ref(b),target)
                    or _canonical({'Value':a.get('Data')},asset)!=_canonical({'Value':b.get('Data')},target)):
                raise ValueError('El registro Sando contiene tablas modificadas; se conserva: '+str(toc))
            wanted={row['Name']:_canonical(row,expected[path]) for row in _rows(expected[path])}
            actual={row['Name']:_canonical(row,asset) for row in _rows(asset)}
            if len(actual)!=len(_rows(asset)) or actual!=wanted:
                raise ValueError('El registro Sando contiene cambios u otros tramos; se conserva: '+str(toc))
        for slot in ('Logo','Background'):
            record=data.get('source_images',{}).get(slot,{})
            raw=base64.b64decode(record.get('data',''),validate=True)
            if len(raw)!=spec['images'][slot]['size'] or hashlib.sha256(raw).hexdigest()!=spec['images'][slot]['sha256']:
                raise ValueError('Falta la imagen original verificada de Sando: '+slot)
            width,height,rgba=png_rgba(raw);bgra=bytearray(rgba);bgra[0::4],bgra[2::4]=rgba[2::4],rgba[0::4]
            asset=scratch/'donor/acr/Content/Data/UITextures/Tracks'/('T_SandoChile'+slot+'.uasset')
            texture=manager.tools.dump(asset,scratch);export=texture['Exports'][0];extra=base64.b64decode(export['Extras'])
            resource=texture['DataResources'][0];start=resource['SerialOffset']-(export['SerialSize']-len(extra));end=start+resource['SerialSize']
            if not 0<=start<end<=len(extra)-12 or struct.unpack_from('<3i',extra,end)!=(width,height,1) or extra[start:end]!=bgra:
                raise ValueError('El registro Sando contiene imágenes modificadas; se conserva: '+str(toc))
    validated.add(key);manager._sando_validated_registries=validated
