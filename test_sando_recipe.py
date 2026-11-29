from copy import deepcopy
import base64
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zlib

import wr_content_sando_recipe as recipe
from wr_content_sando import catalogue,validate_reviewed


def png(width=2,height=1,color=6,pixels=bytes((255,0,0,255,0,255,0,128)),interlace=0):
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    channels=4 if color==6 else 3;stride=width*channels
    data=b''.join(b'\0'+pixels[y*stride:(y+1)*stride] for y in range(height))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',width,height,8,color,0,0,interlace))+chunk(b'IDAT',zlib.compress(data))+chunk(b'IEND',b'')


class SandoRecipeTests(unittest.TestCase):
    def test_root_files_and_stage_folder_are_accepted_without_executing_anything(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);stage=root/'files/stage';stage.mkdir(parents=True)
            (root/'files/stage.json').write_text('{}');(stage/'pakchunk99-ChileBioBio_P.utoc').touch()
            for folder in (root,root/'files',stage):self.assertEqual(recipe.package_folder(folder),stage)
            self.assertEqual(recipe.metadata_folder(stage),root/'files')
            self.assertIsNone(recipe.metadata_folder(root))

    def test_png_rgb_rgba_and_alpha(self):
        self.assertEqual(recipe.png_rgba(png()),(2,1,bytes((255,0,0,255,0,255,0,128))))
        self.assertEqual(recipe.png_rgba(png(color=2,pixels=bytes((1,2,3,4,5,6))))[2],bytes((1,2,3,255,4,5,6,255)))

    def test_corrupt_interlaced_and_oversized_pngs_are_rejected(self):
        bad=bytearray(png());bad[40]^=1
        for raw in (bytes(bad),png(interlace=1),png(width=3000),b'not png'):
            with self.assertRaises((ValueError,struct.error)):recipe.png_rgba(raw)

    def test_pixels_replace_only_bulk_and_keep_template_unchanged(self):
        prefix=b'PF_B8G8R8A8\0';pixels=b'0'*8;tail=struct.pack('<3i',2,1,1)
        extra=prefix+pixels+tail
        template=dict(Exports=[dict(Data=[dict(Name='ImportedSize',Value=[dict(Value=[2,1])])],Extras=base64.b64encode(extra).decode(),SerialSize=len(extra))],DataResources=[dict(SerialOffset=len(prefix),SerialSize=8,LegacyBulkDataFlags=72)])
        before=deepcopy(template);out=recipe.replace_pixels(template,png())
        self.assertEqual(base64.b64decode(out['Exports'][0]['Extras']),prefix+bytes((0,0,255,255,0,255,0,128))+tail)
        self.assertEqual(template,before)
        bad=deepcopy(template);bad['DataResources'][0]['LegacyBulkDataFlags']=1
        with self.assertRaises(ValueError):recipe.replace_pixels(bad,png())

    def test_source_hash_and_path_must_match(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);path=root/'registration.json';path.write_bytes(b'{}')
            expected=dict(size=2,sha256=hashlib.sha256(b'{}').hexdigest())
            self.assertEqual(recipe.checked_bytes(path,expected,root),b'{}')
            for info in (dict(expected,size=100),dict(expected,sha256='0'*64)):
                with self.assertRaises(ValueError):recipe.checked_bytes(path,info,root)
            with self.assertRaises(ValueError):recipe.checked_bytes(path,expected,root/'other')

    def test_future_version_requires_same_binary_and_reviewed_recipe(self):
        known=catalogue()['sando_cl_biobio'];release=dict(known,**known['additional_releases'][0])
        data=dict(release,id='sando_cl_biobio',track=release['tracks'][0],version='0.4.6',catalog_origin='reviewed-sando-recipe/1',recipe_sha256=release['recipe_import']['registration']['sha256'])
        self.assertEqual(validate_reviewed(data)['version'],'0.4.6')
        for key,value in (('recipe_sha256','f'*64),('version','bad'),('files',{}),('tracks',['unreviewed'])):
            bad=deepcopy(data);bad[key]=value
            with self.assertRaises(ValueError):validate_reviewed(bad)

    def test_exact_version_does_not_bypass_bad_recipe_marker(self):
        known=catalogue()['sando_cl_biobio'];release=dict(known,**known['additional_releases'][0])
        data=dict(release,id='sando_cl_biobio',track=release['tracks'][0],catalog_origin='reviewed-sando-recipe/1',recipe_sha256='f'*64)
        with self.assertRaises(ValueError):validate_reviewed(data)

    def test_generated_registry_guard_cannot_bypass_legacy_review(self):
        from types import SimpleNamespace
        with self.assertRaises(ValueError):recipe.validate_generated_registry(SimpleNamespace(),{}, {},Path('registry.utoc'))


if __name__=='__main__':unittest.main()
