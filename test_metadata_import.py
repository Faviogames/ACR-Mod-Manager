import unittest,struct,zlib,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from wr_content_presentation import cooked_preview,retain_installed

class MetadataImportTests(unittest.TestCase):
    def texture(self):
        return (b'header'+struct.pack('<4i',2,1,1,12)+b'PF_B8G8R8A8\x00'+struct.pack('<3i',0,1,0)
                +bytes([3,2,1,255,30,20,10,128])+struct.pack('<7I',2,1,1,0,0,0,0x9e2a83c1))

    def test_verified_authored_texture_converts_bgra_to_rgba_with_png_crc(self):
        png=cooked_preview(self.texture());self.assertIsNotNone(png)
        self.assertEqual(png[:8],b'\x89PNG\r\n\x1a\n')
        offset=8;chunks={}
        while offset<len(png):
            size=struct.unpack_from('>I',png,offset)[0];kind=png[offset+4:offset+8]
            value=png[offset+8:offset+8+size];crc=struct.unpack_from('>I',png,offset+8+size)[0]
            self.assertEqual(crc,zlib.crc32(kind+value)&0xffffffff)
            chunks[kind]=value;offset+=12+size
        self.assertEqual(zlib.decompress(chunks[b'IDAT']),bytes([0,1,2,3,255,10,20,30,128]))

    def test_unsupported_truncated_or_ambiguous_texture_is_not_guessed(self):
        raw=self.texture()
        for value in (b'',raw[:-1],raw+b'x',raw.replace(b'PF_B8G8R8A8',b'PF_UNKNOWN'),raw+raw):
            self.assertIsNone(cooked_preview(value))

    def test_new_exporter_menu_is_read_after_managed_menu_and_retained(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);mods=root/'mods';mods.mkdir();state=root/'state';state.mkdir()
            current=mods/'pakchunk99-WrcgTables_P.utoc'
            donor=mods/'pakchunk99-WrcgZZStageMenu_P.utoc'
            current.touch();donor.touch();(mods/'other-mod.utoc').touch()
            manager=SimpleNamespace(mods=mods,state=state)
            with patch('wr_content_catalog.read_menu',return_value={}) as reader,patch('wr_content_catalog.retain_menu') as saved,patch('wr_content_presentation.preserve') as merge:
                retain_installed(manager,[],{})
            self.assertEqual([call.args[1] for call in reader.call_args_list],[current,donor])
            saved.assert_called_once_with(manager,donor)
            self.assertEqual(merge.call_count,2)

if __name__=='__main__':unittest.main()
