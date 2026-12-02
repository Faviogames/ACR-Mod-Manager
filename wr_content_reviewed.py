"""Local adoption of exact reviewed releases with explicit level and UI paths."""
from copy import deepcopy
from pathlib import Path
import base64
import hashlib
import shutil

import wr_content_transaction as tx
from wr_content import read, EXTS, MAIN, TABLES, inventory_stamp, validate_references
from wr_menu_tables import _rows, _row_map


def level_paths(data):
    if data.get('producer') == 'SandoRallyReviewed':
        from wr_content_sando import validate_reviewed
        known = validate_reviewed(data)
        if known.get('level_paths'):
            return known['level_paths']
    return ['acr/Content/Levels/'+t+'.umap' for t in data.get('tracks',[data['track']])]


def ui_packages():
    from wr_content_sando import catalogue
    return {path for known in catalogue().values() for path in known.get('ui_packages',[])}


def check_files(manager, folder, expected):
    for name,info in expected.items():
        path=folder/name
        if path.is_symlink() or not path.is_file() or path.stat().st_size!=info['size'] or manager.hashes.file(path)!=info['sha256']:
            raise ValueError('Publicación externa incompleta o sin revisar: '+name)


def prepare_one(manager, folder, identity, stage_id, known, destination):
    from wr_content_catalog import read_menu
    if identity['schema'] not in known['compatible_schemas']:
        raise ValueError('Mod externo incompatible con esta build: '+stage_id)
    check_files(manager,folder,known['files'])
    contents=manager.tools.listing(folder/(known['stem']+'.utoc'))
    if any(p in TABLES for p in contents) or not set(known['level_paths'])<=set(contents):
        raise ValueError('El contenido del nivel no coincide con la publicación revisada')
    from wr_content_discovery import folders
    candidates=list(dict.fromkeys([folder,folder.parent/known.get('installer_registry','.'),*folders(manager)]))
    source=next((p for p in candidates if all((p/name).is_file() for name in known['companion'])),None)
    if source is None:
        raise ValueError('Primera integración: falta el registro original de '+known['display_name'])
    from wr_content_sando import registry_info, foreign_rows
    by_content=known.get('companion_by_content')
    if not by_content: check_files(manager,source,known['companion'])
    stamp=(inventory_stamp(folder),inventory_stamp(source))
    toc=source/next(n for n in known['companion'] if n.endswith('.utoc'))
    manager.log('Integrando '+known['display_name']+' desde sus archivos originales…')
    with tx.temporary_directory(manager.state,prefix='adopt-') as temp:
        scratch=Path(temp)
        tables=read_menu(manager,toc,scratch)
        selected={}
        for relative,asset in tables.items():
            keys=set(known['rows'].get(Path(relative).stem,[]))
            part=deepcopy(asset)
            part['Exports'][0]['Table']['Data']=[r for r in _rows(asset) if r['Name'] in keys]
            if set(r['Name'] for r in _rows(part))!=keys:raise ValueError('Faltan filas revisadas en '+relative)
            if keys:selected[relative]=part
        if by_content:
            foreign=foreign_rows(tables,selected,manager.tools.extract_stock(scratch/'stock',scratch)[0])
            if known.get('merged_registry'):
                # This installer copies other mods' rows into its list; the manager rebuilds those from its own records.
                ours=managed_rows(manager)
                foreign=[row for row in foreign if row not in ours]
            if foreign: raise ValueError('El registro de '+known['display_name']+' trae datos ajenos al mod ('+', '.join(foreign[:3])+'); no se sustituye')
        if known.get('location_name'):
            for row in _rows(selected['TrackSelection/DT_TracksLocations.uasset']):
                next(v for v in row['Value'] if v['Name']=='Name')['CultureInvariantString']=known['location_name']
        assets={}
        for package in known['ui_packages']:
            paths=[p for p in (scratch/Path(package).parent).glob(Path(package).name+'.*') if p.suffix in ('.uasset','.uexp','.ubulk','.uptnl')]
            if not any(p.suffix=='.uasset' for p in paths):raise ValueError('Falta imagen original: '+package)
            for path in paths:
                raw=path.read_bytes()
                assets[path.relative_to(scratch).as_posix()]=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),data=base64.b64encode(raw).decode())
        data=dict(schema='stage-content/1',producer='SandoRallyReviewed',id=stage_id,
                  track=known['tracks'][0],tracks=known['tracks'],version=known['version'],files=known['files'],
                  compatible_schemas=known['compatible_schemas'],companion=registry_info(manager,source,known['companion']) if by_content else known['companion'],
                  built_with='ACR 26756580',penalty_seconds=None,display_name=known['display_name'],
                  author=known['author'],compatibility_scope='menu',catalog_origin='reviewed-external-local/1',
                  credits=known['credits'],licence=known['licence'],tables=selected,assets=assets)
        if known.get('_compatible_update'): data['compatible_update_layout']=known['compatible_update_layout']
        assert set(_row_map(selected,'DT_Tracks'))==set(known['tracks'])
        if stamp!=(inventory_stamp(folder),inventory_stamp(source)):raise RuntimeError('El mod cambió durante la integración')
        tx.save(destination,data)
        manager.load_manifest(destination,identity,files_root=folder)
    return destination


def managed_rows(manager):
    return {Path(relative).stem+'/'+row['Name']
            for path in (manager.state/'catalog').glob('*.stage.json')
            for relative,asset in read(path,{}).get('tables',{}).items() for row in _rows(asset)}


def prepare_incoming(manager,folder,identity,destination):
    from wr_content_sando import catalogue
    result=[]
    for stage_id,known in catalogue().items():
        if known.get('adapter')=='explicit-paths/1' and (folder/(known['stem']+'.utoc')).is_file():
            known=select_release(manager,folder,known)
            result.append(prepare_one(manager,folder,identity,stage_id,known,destination/(known['stem']+'.stage.json')))
    return result


def adopt_one(manager,folder,identity,stage_id,known):
    cached=manager.state/'catalog'/(known['stem']+'.stage.json')
    known=select_release(manager,folder,known)
    if update_cached(manager,folder,identity,known,cached): return
    prepare_one(manager,folder,identity,stage_id,known,cached)


def layout_digest(contents):
    import json
    return hashlib.sha256(json.dumps(sorted(contents.items()), separators=(',', ':')).encode()).hexdigest()


def verify_layout(manager, folder, known):
    expected = known.get('compatible_update_layout')
    if not expected: return
    toc = folder/(known['stem']+'.utoc')
    contents = manager.tools.listing(toc)
    if layout_digest(contents) != expected:
        raise ValueError('La actualización cambió la estructura del mod; requiere revisión: '+known['stem'])


def select_release(manager, folder, definition):
    from wr_content_sando import releases
    for known in releases(definition):
        try: check_files(manager, folder, known['files'])
        except ValueError: continue
        return known
    if definition.get('files_by_content'):
        # Built on each player's PC, so hashes differ: level, absence of tables and registry rows are checked at adoption.
        files = {}
        for name in definition['files']:
            path = folder/name
            if path.is_symlink() or not path.is_file() or path.stat().st_size <= 0:
                raise ValueError('Paquete externo incompleto: '+str(path))
            files[name] = dict(size=path.stat().st_size, sha256=manager.hashes.file(path))
        from wr_content_tools import run
        run(manager.tools.ret, 'verify', folder/(definition['stem']+'.utoc'))
        # shortcut: the built files carry no version, so the reviewed one is shown; revisit when the author releases another.
        return dict(definition, files=files)
    if not definition.get('compatible_update_layout'):
        raise ValueError('Publicación externa incompleta o sin revisar: '+definition['stem'])
    files = {}
    for name in definition['files']:
        path = folder/name
        if path.is_symlink() or not path.is_file() or path.stat().st_size <= 0:
            raise ValueError('Paquete externo incompleto: '+str(path))
        files[name] = dict(size=path.stat().st_size, sha256=manager.hashes.file(path))
        if path.suffix=='.pak' and files[name]!=definition['files'][name]:
            raise ValueError('El contenedor pak cambió; necesita revisión: '+name)
    verify_layout(manager, folder, definition)
    from wr_content_tools import run
    run(manager.tools.ret, 'verify', folder/(definition['stem']+'.utoc'))
    known = dict(definition, files=files, version='compatible-'+files[definition['stem']+'.utoc']['sha256'][:12])
    known['_compatible_update'] = True
    manager.log('Actualización del nivel compatible con la estructura y registro conocidos: '+definition['display_name'])
    return known


def update_cached(manager, folder, identity, known, cached):
    from wr_content_sando import validate_reviewed
    previous = read(cached, None)
    if previous is None: return False
    old = validate_reviewed(previous)
    if known.get('companion_by_content'):
        from wr_content_sando import registry_paths
        if any(manager.hashes.file(p)!=previous['companion'][p.name]['sha256'] for p in registry_paths(manager,previous['companion'])): return False
    elif previous['companion'] != known['companion']: return False
    if old.get('rows') != known.get('rows') or old.get('level_paths') != known.get('level_paths'):
        return False
    check_files(manager, folder, known['files'])
    verify_layout(manager, folder, known)
    updated = deepcopy(previous)
    updated.update(version=known['version'], files=known['files'])
    updated.pop('compatible_update_layout', None)
    if known.get('_compatible_update'): updated['compatible_update_layout'] = known['compatible_update_layout']
    with tx.temporary_directory(manager.state, prefix='adopt-') as temporary:
        target = Path(temporary)/cached.name
        tx.save(target, updated)
        manager.load_manifest(target, identity, files_root=folder)
        tx.save(cached, updated)
    return True
