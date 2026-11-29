import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from wr_content import Manager, Hashes
from wr_content_discovery import folders, relocation, containers
from wr_content_reviewed import select_release, layout_digest
from wr_content_sando import validate_reviewed
import wr_content_transaction as tx


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.paks=self.root/'Paks';self.paks.mkdir()
        self.manager=Manager(dict(mods=str(self.paks/'~mods'),disabled=str(self.root/'disabled'),state=str(self.root/'state'),
                                  game_paks=str(self.paks),retoc='unused',uatool='unused',mapping='unused'),log=lambda *_:None,progress=lambda *_:None)
        self.native=self.paks/'pakchunk0-Windows.utoc';self.native.write_bytes(b'GAME ORIGINAL')

    def tearDown(self):self.temp.cleanup()

    def record(self, folder, stem='pakchunk99-WrcgTest_P'):
        folder.mkdir(parents=True,exist_ok=True)
        files={}
        for ext in ('.pak','.utoc','.ucas'):
            name=stem+ext;(folder/name).write_bytes(('level'+ext).encode());files[name]={}
        return dict(path=self.root/'state/catalog'/(stem+'.stage.json'), folder=folder, internal=True,active=True,data=dict(files=files))

    def test_root_nested_unknown_and_backups(self):
        self.record(self.paks)
        nested=self.paks/'France';self.record(nested,'zz_acrxs_s_acrxsthi04_P')
        self.record(self.paks/'~mods/backup','pakchunk99-WrcgOld_P')
        unknown=self.paks/'OtherAuthor';unknown.mkdir();(unknown/'unknown.utoc').write_bytes(b'unknown')
        found=folders(self.manager)
        self.assertIn(self.paks,found);self.assertIn(nested,found);self.assertIn(unknown,found)
        self.assertNotIn(self.paks/'~mods/backup',found)
        self.assertNotIn(self.native,list(containers(self.manager)))
        scope=self.manager.package_scope
        for target in (self.native,self.paks/'global.ucas',unknown/'unknown.utoc',self.paks/'~mods/backup/pakchunk99-WrcgOld_P.utoc'):
            self.assertFalse(scope.allows(target))
            with self.assertRaises(ValueError):tx.checked_target(target,(scope,))
        self.assertTrue(scope.allows(nested/'zz_acrxs_s_acrxsthi04_P.utoc'))

    def test_relocation_and_rollback_preserve_native_and_unknown(self):
        row=self.record(self.paks/'France','zz_acrxs_s_acrxsthi04_P')
        other=self.paks/'other.utoc';other.write_bytes(b'other')
        before={p:p.read_bytes() for p in (self.native,other)}
        changes=relocation(self.manager,[row])
        journal=tx.publish(changes,self.manager.state,self.manager.roots,lambda:True,running=lambda:False,snapshots=self.manager.snapshots)
        for name in row['data']['files']:
            self.assertFalse((row['folder']/name).exists());self.assertTrue((self.manager.mods/name).exists())
        tx.rollback(journal,self.manager.roots,running=lambda:False,snapshots=self.manager.snapshots)
        for name in row['data']['files']:
            self.assertTrue((row['folder']/name).exists());self.assertFalse((self.manager.mods/name).exists())
        for path,raw in before.items():self.assertEqual(path.read_bytes(),raw)

    def test_manual_imports_are_not_normalized_or_deleted(self):
        incoming=self.record(self.root/'download')
        self.record(self.manager.mods)
        (self.manager.mods/next(iter(incoming['data']['files']))).write_bytes(b'old release')
        self.assertEqual(relocation(self.manager,[incoming]),{})
        for name in incoming['data']['files']:self.assertTrue((incoming['folder']/name).exists())

    def test_duplicates_do_not_overwrite_different_versions(self):
        row=self.record(self.paks)
        self.record(self.manager.mods)
        changes=relocation(self.manager,[row]);self.assertEqual(len(changes),3)
        (self.manager.mods/next(iter(row['data']['files']))).write_bytes(b'newer')
        with self.assertRaises(ValueError):relocation(self.manager,[row])

    def test_biobio_registry_is_found_in_paks_and_never_retired_if_changed(self):
        from wr_content_sando import companion_paths,adopt_installed
        from types import SimpleNamespace
        stem='pakchunk99-ChileBioBio_P';self.record(self.paks,stem)
        cached=self.manager.state/'catalog'/(stem+'.stage.json');cached.parent.mkdir(exist_ok=True);cached.write_text('{}')
        known=dict(stem=stem,files={},tracks=['BioBio'],version='fixture',compatible_schemas=['fixture'],companion={})
        for ext in ('.pak','.utoc','.ucas'):
            name='pakchunk99-SandoRegistry_2_P'+ext;path=self.paks/name;path.write_bytes(b'registry')
            known['companion'][name]=dict(size=8,sha256=hashlib.sha256(b'registry').hexdigest())
        data=dict(known,id='sando_cl_biobio',track='BioBio',producer='SandoRallyReviewed')
        with patch('wr_content_sando.catalogue',return_value={'sando_cl_biobio':known}),patch.object(self.manager,'load_manifest',return_value=data) as load:
            adopt_installed(self.manager,{'schema':'fixture'})
            load.assert_called_once_with(cached,{'schema':'fixture'},files_root=self.paks)
            self.assertEqual(len(companion_paths(self.manager,[dict(data=data)])),3)
            # Sando writes a different registry per installation: judged by content once, then its own hashes are the manifest's.
            known['companion_by_content']=True
            new=dict((n,dict(size=10,sha256=hashlib.sha256(b'registry-2').hexdigest())) for n in known['companion'])
            for n in new:(self.paks/n).write_bytes(b'registry-2')
            self.assertEqual(len(companion_paths(self.manager,[dict(data=dict(data,companion=new))])),3)
            with self.assertRaises(ValueError):companion_paths(self.manager,[dict(data=dict(data,companion=dict(new,**{'pakchunk99-SandoRegistry_2_P.pak':dict(size=10,sha256='0'*64)})))])
            known.pop('companion_by_content')
            for n in known['companion']:(self.paks/n).write_bytes(b'registry')
            (self.paks/'pakchunk99-SandoRegistry_2_P.utoc').write_bytes(b'changed registry')
            with self.assertRaises(ValueError):companion_paths(self.manager,[dict(data=data)])
        self.assertEqual(self.native.read_bytes(),b'GAME ORIGINAL')

    def test_manifest_from_retired_release_is_stale_not_fatal(self):
        from wr_content import StaleFiles
        from wr_content_sando import validate_reviewed
        known=dict(files={},tracks=['T'],version='0.4.5',compatible_schemas=['s'],companion={'a':1})
        old=dict(known,id='sando_cl_biobio',track='T',companion={'old':1},catalog_origin='reviewed-sando-recipe/1')
        with patch('wr_content_sando.catalogue',return_value={'sando_cl_biobio':known}):
            with self.assertRaises(StaleFiles):validate_reviewed(old)

    def test_registry_rows_must_be_the_mods_or_the_games_originals(self):
        from wr_content_sando import foreign_rows
        table=lambda *rows:dict(Exports=[dict(Table=dict(Data=[dict(Name=n,Value=v) for n,v in rows]))])
        rel='TrackSelection/DT_Tracks.uasset'
        stock={rel:table(('Native',[1]))}
        self.assertEqual(foreign_rows({rel:table(('Native',[1]),('Mine',[]))},{rel:table(('Mine',[]))},stock),[])
        self.assertEqual(foreign_rows({rel:table(('Native',[2]),('Other',[]))},{},stock),['DT_Tracks/Native','DT_Tracks/Other'])

    def test_full_registry_keeps_only_the_mod_rows(self):
        from wr_content_sando import owned_rows
        ref=lambda t,r:dict(Name='Location',StructType='DBReference',Value=[dict(Name='Table',Value=t),dict(Name='Row',Value=r)])
        table=lambda *rows:dict(Exports=[dict(Table=dict(Data=[dict(Name=n,Value=v) for n,v in rows]))])
        tables={'TrackSelection/DT_Tracks.uasset':table(('Native',[]),('Mine',[ref('TracksLocations','LocMine')])),
                'TrackSelection/DT_TracksLocations.uasset':table(('LocNative',[]),('LocMine',[]))}
        kept=owned_rows(tables,['Mine'])
        self.assertEqual([r['Name'] for r in kept['TrackSelection/DT_Tracks.uasset']['Exports'][0]['Table']['Data']],['Mine'])
        self.assertEqual([r['Name'] for r in kept['TrackSelection/DT_TracksLocations.uasset']['Exports'][0]['Table']['Data']],['LocMine'])
        self.assertEqual(len(tables['TrackSelection/DT_Tracks.uasset']['Exports'][0]['Table']['Data']),2)

    def test_scan_groups_identical_installed_copies(self):
        row=self.record(self.paks);self.record(self.manager.mods)
        stem='pakchunk99-WrcgTest_P';cached=self.manager.state/'catalog'/(stem+'.stage.json')
        cached.parent.mkdir(exist_ok=True);cached.write_text('{}')
        data=dict(id='fixture_stage',track='Stage',files=row['data']['files'],compatible_schemas=['fixture'])
        with patch.object(self.manager,'load_manifest',return_value=data):
            rows=self.manager.scan({'schema':'fixture'})
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['folder'],self.manager.mods)
        self.assertEqual(rows[0]['duplicate_folders'],[self.paks])

    def test_running_game_and_failed_publication_leave_sources_intact(self):
        row=self.record(self.paks)
        changes=relocation(self.manager,[row])
        with self.assertRaises(RuntimeError):tx.publish(changes,self.manager.state,self.manager.roots,lambda:True,running=lambda:True,snapshots=self.manager.snapshots)
        count=0
        def fail(source,target):
            nonlocal count
            count+=1
            if count==2:raise OSError('fixture failure')
            import os
            os.replace(source,target)
        with self.assertRaises(OSError):tx.publish(changes,self.manager.state,self.manager.roots,lambda:True,running=lambda:False,replace=fail,snapshots=self.manager.snapshots)
        for name in row['data']['files']:self.assertTrue((self.paks/name).exists());self.assertFalse((self.manager.mods/name).exists())
        self.assertEqual(self.native.read_bytes(),b'GAME ORIGINAL')


class UpdatePolicyTests(unittest.TestCase):
    def test_changed_binary_same_layout_is_accepted_but_changed_layout_is_not(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp);stem='zz_acrxs_s_acrxsthi04_P'; files={}
            for ext in ('.pak','.utoc','.ucas'):
                path=folder/(stem+ext);path.write_bytes(b'new version')
                files[path.name]=dict(size=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()) if ext=='.pak' else dict(size=1,sha256='a'*64)
            contents={'acr/Content/AcrXs/Stages/AcrXsThi04/AcrXsThi04.umap':'same-id'}
            known=dict(stem=stem,files=files,version='3.3',display_name='Fixture',compatible_update_layout=layout_digest(contents))
            from types import SimpleNamespace
            manager=SimpleNamespace(hashes=Hashes(folder,lambda *_:None),log=lambda *_:None,tools=SimpleNamespace(ret='unused',listing=lambda _:contents))
            with patch('wr_content_tools.run',return_value='verified') as verify:
                selected=select_release(manager,folder,known)
                self.assertTrue(selected['_compatible_update']);self.assertTrue(selected['version'].startswith('compatible-'))
                verify.assert_called_once()
            manager.tools.listing=lambda _:dict(contents,**{'acr/Content/Data/Database/Main/Common/DT_Levels.uasset':'foreign'})
            with self.assertRaises(ValueError):select_release(manager,folder,known)

    def test_both_exact_releases_and_changed_registry_guard(self):
        from wr_content_sando import catalogue,releases
        definition=catalogue()['oxmod_thierache_s1']
        versions=[]
        for known in releases(definition):
            data=dict(known,id='oxmod_thierache_s1',track=known['tracks'][0])
            versions.append(validate_reviewed(data)['version'])
            data['companion']={}
            with self.assertRaises(ValueError):validate_reviewed(data)
        self.assertEqual(versions,['3.3','3.4'])


if __name__=='__main__':unittest.main()
