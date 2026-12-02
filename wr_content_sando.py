import wr_content_transaction as tx
"""Reviewed, exact-release adapter. Uses the user's own installed registry only."""
from pathlib import Path
import re
from copy import deepcopy
import base64
import hashlib

from wr_content import EXTS, StaleFiles, read, inventory_stamp, is_menu
from wr_content_transaction import save
from wr_menu_tables import _ownership, _join_ownership, _rows, _row_map

ROOT=Path(__file__).resolve().parent


def catalogue():
    data=read(ROOT/'third_party_catalog.json',{})
    if data.get('schema')!='reviewed-packages/1':
        return {}
    return data.get('packages',{})


def releases(definition):
    yield definition
    for release in definition.get('additional_releases', []):
        yield dict(definition, **release)


def validate_reviewed(data):
    definition=catalogue().get(data.get('id'))
    if not definition:
        raise ValueError('Publicación externa no revisada')
    by_content=definition.get('companion_by_content')
    # A registry generated per installation (Sando) is judged by its content at adoption, so its hashes are the manifest's own.
    keys=('files','tracks','version','compatible_schemas')+(() if by_content else ('companion',))
    known=next((item for item in releases(definition) if all(data.get(key)==item[key] for key in keys)), None)
    def shaped(items):
        return isinstance(items,dict) and all(type(i.get('size')) is int and i['size']>0 and re.fullmatch('[a-f0-9]{64}',i.get('sha256','')) for i in items.values())
    def companion_ok(item):
        companion=data.get('companion')
        return set(companion or ())==set(item['companion']) and shaped(companion)
    if known is not None and by_content and not companion_ok(known):
        known=None
    if known is None and definition.get('files_by_content'):
        # An updated release keeps its file names and tracks; its levels and registry are judged by content at adoption, not by exact hashes.
        files=data.get('files',{})
        if (all(data.get(key)==definition[key] for key in ('tracks','compatible_schemas')) and set(files)==set(definition['files'])
                and shaped(files) and companion_ok(definition) and data.get('version')):
            known=dict(definition,files=files,version=data['version'])
    if known is None and definition.get('compatible_update_layout') == data.get('compatible_update_layout') and definition.get('compatible_update_layout'):
        files=data.get('files', {})
        if (all(data.get(key)==definition[key] for key in ('tracks','compatible_schemas','companion'))
                and set(files)==set(definition['files']) and all(files[name]==info for name,info in definition['files'].items() if name.endswith('.pak')) and str(data.get('version','')).startswith('compatible-')
                and all(type(info.get('size')) is int and info['size']>0 and re.fullmatch('[a-f0-9]{64}',info.get('sha256','')) for info in files.values())):
            known=dict(definition,files=files,version=data['version'])
    if known is None:
        # A manifest written by an older app (e.g. 0.2.5) is stale, not corrupt: it is rebuilt from the installed registry.
        raise StaleFiles('Publicación externa no revisada; se necesita actualizar su compatibilidad')
    if data.get('track')!=known['tracks'][0]:
        raise ValueError('Tramo principal externo no válido')
    return known


def registry_paths(manager,names):
    from wr_content_discovery import folders
    return [folder/name for folder in folders(manager) for name in names if (folder/name).is_file()]


def companion_paths(manager,records):
    """Only exact, reviewed registry triplets may be retired with a journal backup."""
    result=set()
    for row in records:
        data=row['data']
        if data.get('producer')!='SandoRallyReviewed':
            continue
        known=validate_reviewed(data)
        from wr_content_discovery import folders
        expected=data['companion'] if catalogue()[data['id']].get('companion_by_content') else known['companion']
        present=[folder/name for folder in folders(manager) for name in expected if (folder/name).exists()]
        if any(sum((folder/name).exists() for name in expected) not in (0,len(expected)) for folder in folders(manager)):
            raise ValueError('Registro externo incompleto; no se sustituye automáticamente')
        for path in present:
            info=expected[path.name]
            if path.is_symlink() or path.stat().st_size!=info['size'] or manager.hashes.file(path)!=info['sha256']:
                # Sando reuses one registry name for every stage it installs: a newer mod may have replaced this one's registry.
                if not path.is_symlink() and any(o['data'].get('companion',{}).get(path.name)==dict(size=path.stat().st_size,sha256=manager.hashes.file(path))
                                                 for o in records if o is not row and o['data'].get('producer')=='SandoRallyReviewed'):
                    continue
                raise ValueError('El registro externo cambió; hay que revisar sus tablas antes de sustituirlo')
            result.add(path.resolve())
    return result


def registry_info(manager,folder,names):
    return {n:dict(size=(folder/n).stat().st_size,sha256=manager.hashes.file(folder/n)) for n in names}


def installed_registry(manager,known):
    """Size and hash of the registry triplet really installed (the reviewed names if none is)."""
    for toc in registry_paths(manager,[n for n in known['companion'] if n.endswith('.utoc')]):
        if all((toc.parent/n).is_file() for n in known['companion']):
            return registry_info(manager,toc.parent,known['companion'])
    return known['companion']


def foreign_rows(tables,selected,stock):
    """Rows of a registry that are neither the mod's own nor identical to the game's original."""
    result=[]
    for relative,asset in tables.items():
        mine={r['Name'] for r in _rows(selected[relative])} if relative in selected else set()
        original={r['Name']:r for r in _rows(stock[relative])} if relative in stock else {}
        result+=[Path(relative).stem+'/'+r['Name'] for r in _rows(asset) if r['Name'] not in mine and original.get(r['Name'])!=r]
    return result


def owned_rows(tables,tracks):
    """Keep only the rows that belong to the given tracks; the rest of a full registry is native."""
    owned=_join_ownership(*(_ownership(tables,t) for t in tracks))
    selected={}
    for relative,asset in tables.items():
        name=Path(relative).stem
        keys=set(owned['locations'] if name.startswith('DT_TracksLocations') else owned.get(name,[]))
        part=deepcopy(asset)
        part['Exports'][0]['Table']['Data']=[r for r in _rows(asset) if r['Name'] in keys]
        if _rows(part):selected[relative]=part
    return selected


def adopt_installed(manager,identity):
    from wr_content_catalog import read_menu
    from wr_content import TABLES
    import tempfile
    from wr_content_discovery import folders
    for stage_id,definition in catalogue().items():
        stem=definition['stem']
        name_=definition.get('display_name','Sando')
        for folder in folders(manager):
            known=definition
            toc=folder/(stem+'.utoc')
            if not toc.is_file():
                continue
            cached=manager.state/'catalog'/(stem+'.stage.json')
            if cached.is_file():
                try:
                    manager.load_manifest(cached,identity,files_root=folder)
                    saved=read(cached,{}).get('companion',{})
                    # Sando writes a different registry on each installation: a changed one is judged again, by content.
                    if not definition.get('companion_by_content') or all(manager.hashes.file(p)==saved.get(p.name,{}).get('sha256') for p in registry_paths(manager,saved)):
                        continue
                    # Sando reuses one registry name for every stage: if it now belongs to another adopted stage, this one's saved rows stay valid.
                    if any(registry_paths(manager,o) and all(manager.hashes.file(p)==o[p.name]['sha256'] for p in registry_paths(manager,o))
                           for i,d in catalogue().items() if i!=stage_id
                           for o in [read(manager.state/'catalog'/(d['stem']+'.stage.json'),{}).get('companion',{})] if set(o)==set(saved)):
                        continue
                except StaleFiles:
                    pass
            if known.get('adapter')=='explicit-paths/1':
                from wr_content_reviewed import adopt_one
                adopt_one(manager,folder,identity,stage_id,known)
                continue
            before=inventory_stamp(folder)
            if identity['schema'] not in known['compatible_schemas']:
                raise ValueError(name_+' no es compatible con esta build')
            if definition.get('files_by_content'):
                files={}
                for ext in EXTS:
                    path=toc.with_suffix(ext)
                    if path.is_symlink() or not path.is_file():
                        raise ValueError('Paquete incompleto: '+path.name)
                    files[path.name]=dict(size=path.stat().st_size,sha256=manager.hashes.file(path))
                # A newer release is accepted by content: same level, no menu tables of its own, and a registry that passes the row checks below.
                known=dict(known,files=files,version=known['version'] if files==known['files'] else 'compatible-'+files[stem+'.utoc']['sha256'][:12])
            for name,info in known['files'].items():
                path=folder/name
                if path.is_symlink() or not path.is_file() or path.stat().st_size!=info['size'] or manager.hashes.file(path)!=info['sha256']:
                    raise ValueError('Versión de '+name_+' sin revisar: '+name)
            contents=manager.tools.listing(toc)
            if any(p in TABLES for p in contents) or any('acr/Content/Levels/'+track+'.umap' not in contents for track in known['tracks']):
                raise ValueError('El contenido de '+name_+' no coincide con la publicación revisada')
            data=dict(schema='stage-content/1',producer='SandoRallyReviewed',id=stage_id,
                      track=known['tracks'][0],tracks=known['tracks'],version=known['version'],
                      files=known['files'],compatible_schemas=known['compatible_schemas'],
                      built_with='ACR 26756580',companion=installed_registry(manager,known),penalty_seconds=None,
                      display_name=name_,author='Sando Rally',
                      compatibility_scope='menu',catalog_origin='reviewed-sando-local/1',
                      credits=known['credits'],licence=known['licence'])
            companions=companion_paths(manager,[dict(data=data)])
            source=next((p for p in companions if p.suffix=='.utoc'),None)
            if source is None:
                raise ValueError('Primera integración de '+name_+': se necesita su registro original instalado')
            manager.log('Integrando '+name_+' desde tus archivos originales…')
            with tx.temporary_directory(manager.state,prefix='sando-') as temporary:
                scratch=Path(temporary)
                tables=read_menu(manager,source,scratch)
                if cached.is_file() and not set(_row_map(tables,'DT_Tracks'))&set(known['tracks']):
                    continue  # a newer Sando install replaced the shared registry; the rows saved for this stage stay valid
                selected=owned_rows(tables,known['tracks'])
                foreign=foreign_rows(tables,selected,manager.tools.extract_stock(scratch/'stock',scratch)[0])
                if foreign:
                    raise ValueError('El registro de Sando trae datos que no son de '+name_+' ('+', '.join(foreign[:3])+'); no se sustituye')
                if set(_row_map(selected,'DT_Tracks'))!=set(known['tracks']):
                    raise ValueError('El registro no contiene todos los tramos de '+name_)
                assets={}
                for path in (scratch/'acr/Content/Data/UITextures').rglob('*'):
                    if path.is_file():
                        raw=path.read_bytes()
                        assets[path.relative_to(scratch).as_posix()]=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),data=base64.b64encode(raw).decode())
                data.update(tables=selected,assets=assets)
            preview=manager.mods/'files/data/ui/location_background.png'
            if preview.is_file() and preview.stat().st_size<=8*1024*1024:
                raw=preview.read_bytes()
                data['preview']=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),data=base64.b64encode(raw).decode(),kind='location')
            if before!=inventory_stamp(folder):
                raise RuntimeError('Los archivos de '+name_+' cambiaron durante la integración')
            save(cached,data)
            try:
                manager.load_manifest(cached,identity,files_root=folder)
            except BaseException:
                cached.unlink()
                raise
            manager.hashes.save()
