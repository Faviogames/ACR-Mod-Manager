import wr_content_transaction as tx
"""Reviewed, exact-release adapter. Uses the user's own installed registry only."""
from pathlib import Path
from copy import deepcopy
import base64
import hashlib

from wr_content import EXTS, read, inventory_stamp, is_menu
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
    known=next((item for item in releases(definition)
                if all(data.get(key)==item[key] for key in ('files','tracks','version','compatible_schemas','companion'))), None)
    if data.get('catalog_origin')=='reviewed-sando-recipe/1':
        known=None
        import re
        for release in releases(definition):
            spec=release.get('recipe_import')
            if (spec and data.get('recipe_sha256')==spec['registration']['sha256']
                    and isinstance(data.get('version'),str) and len(data['version'])<=32 and re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',data['version'])
                    and all(data.get(key)==release[key] for key in ('files','tracks','compatible_schemas','companion'))):
                known=dict(release,version=data['version']);break
    if known is None and definition.get('compatible_update_layout') == data.get('compatible_update_layout') and definition.get('compatible_update_layout'):
        import re
        files=data.get('files', {})
        if (all(data.get(key)==definition[key] for key in ('tracks','compatible_schemas','companion'))
                and set(files)==set(definition['files']) and all(files[name]==info for name,info in definition['files'].items() if name.endswith('.pak')) and str(data.get('version','')).startswith('compatible-')
                and all(type(info.get('size')) is int and info['size']>0 and re.fullmatch('[a-f0-9]{64}',info.get('sha256','')) for info in files.values())):
            known=dict(definition,files=files,version=data['version'])
    if known is None:
        raise ValueError('Publicación externa no revisada; se necesita actualizar su compatibilidad')
    if data.get('track')!=known['tracks'][0]:
        raise ValueError('Tramo principal externo no válido')
    return known


def companion_paths(manager,records):
    """Only exact, reviewed registry triplets may be retired with a journal backup."""
    result=set()
    for row in records:
        data=row['data']
        if data.get('producer')!='SandoRallyReviewed':
            continue
        known=validate_reviewed(data)
        expected=known['companion']
        from wr_content_discovery import folders
        present=[folder/name for folder in folders(manager) for name in expected if (folder/name).exists()]
        if any(sum((folder/name).exists() for name in expected) not in (0,len(expected)) for folder in folders(manager)):
            raise ValueError('Registro externo incompleto; no se sustituye automáticamente')
        for folder in folders(manager):
            paths=[folder/name for name in expected if (folder/name).exists()]
            if not paths:continue
            for path in paths:
                if path.is_symlink():raise ValueError('Registro externo enlazado: '+str(path))
            exact=all(path.stat().st_size==expected[path.name]['size'] and manager.hashes.file(path)==expected[path.name]['sha256'] for path in paths)
            if not exact:
                from wr_content_sando_recipe import validate_generated_registry
                validate_generated_registry(manager,data,known,next(path for path in paths if path.suffix=='.utoc'))
            result.update(path.resolve() for path in paths)
    return result


def adopt_installed(manager,identity):
    from wr_content_catalog import read_menu
    from wr_content import TABLES
    import tempfile
    from wr_content_discovery import folders
    for stage_id,definition in catalogue().items():
        stem=definition['stem']
        for folder in folders(manager):
            known=definition
            toc=folder/(stem+'.utoc')
            if not toc.is_file():
                continue
            cached=manager.state/'catalog'/(stem+'.stage.json')
            if stage_id=='sando_cl_biobio':
                from wr_content_sando_recipe import metadata_folder,read_metadata,prepare
                if metadata_folder(folder):
                    _,metadata=read_metadata(folder)
                    previous=read(cached,{})
                    if previous.get('catalog_origin')=='reviewed-sando-recipe/1' and previous.get('version')==metadata.get('version'):
                        manager.load_manifest(cached,identity,files_root=folder)
                    else:prepare(manager,folder,identity,cached)
                    continue
            if cached.is_file():
                try:
                    manager.load_manifest(cached,identity,files_root=folder)
                    continue
                except ValueError as error:
                    if not str(error).startswith(('SHA256 incorrecto:', 'Archivo ausente o tamaño incorrecto:')): raise
            if known.get('adapter')=='explicit-paths/1':
                from wr_content_reviewed import adopt_one
                adopt_one(manager,folder,identity,stage_id,known)
                continue
            before=inventory_stamp(folder)
            if identity['schema'] not in known['compatible_schemas']:
                raise ValueError('Chile BioBio no es compatible con esta build')
            for name,info in known['files'].items():
                path=folder/name
                if path.is_symlink() or not path.is_file() or path.stat().st_size!=info['size'] or manager.hashes.file(path)!=info['sha256']:
                    raise ValueError('Versión de Chile BioBio sin revisar: '+name)
            contents=manager.tools.listing(toc)
            if any(p in TABLES for p in contents) or any('acr/Content/Levels/'+track+'.umap' not in contents for track in known['tracks']):
                raise ValueError('El contenido de Chile BioBio no coincide con la publicación revisada')
            data=dict(schema='stage-content/1',producer='SandoRallyReviewed',id=stage_id,
                      track=known['tracks'][0],tracks=known['tracks'],version=known['version'],
                      files=known['files'],compatible_schemas=known['compatible_schemas'],
                      built_with='ACR 26756580',companion=known['companion'],penalty_seconds=None,
                      display_name='Chile BioBio + Reverse',author='Sando Rally',
                      compatibility_scope='menu',catalog_origin='reviewed-sando-local/1',
                      credits=known['credits'],licence=known['licence'])
            companions=companion_paths(manager,[dict(data=data)])
            source=next((p for p in companions if p.suffix=='.utoc'),None)
            if source is None:
                raise ValueError('Primera integración de Chile: se necesita su registro original instalado')
            manager.log('Integrando Chile BioBio y Reverse desde tus archivos originales…')
            with tx.temporary_directory(manager.state,prefix='sando-') as temporary:
                scratch=Path(temporary)
                tables=read_menu(manager,source,scratch)
                owned=_join_ownership(*(_ownership(tables,t) for t in known['tracks']))
                selected={}
                for relative,asset in tables.items():
                    name=Path(relative).stem
                    keys=set(owned['locations'] if name.startswith('DT_TracksLocations') else owned.get(name,[]))
                    part=deepcopy(asset)
                    part['Exports'][0]['Table']['Data']=[r for r in _rows(asset) if r['Name'] in keys]
                    if _rows(part):selected[relative]=part
                if set(_row_map(selected,'DT_Tracks'))!=set(known['tracks']):
                    raise ValueError('El registro no contiene las dos direcciones de Chile')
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
                raise RuntimeError('Los archivos de Chile cambiaron durante la integración')
            save(cached,data)
            try:
                manager.load_manifest(cached,identity,files_root=folder)
            except BaseException:
                cached.unlink()
                raise
            manager.hashes.save()
