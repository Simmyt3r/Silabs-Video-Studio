import json,tempfile,unittest,shutil,importlib.util,subprocess
from pathlib import Path
from studio.timeline import scene,validate_scene,save,load,from_storyboard,import_media
class TimelineTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'project.json'; s=scene('Opening',duration=4);save(p,{'name':'Film','text':'Idea','scenes':[s]});self.assertEqual(load(p)['scenes'][0]['title'],'Opening')
    def test_invalid(self):
        for fields in ({'duration':float('nan')},{'duration':0},{'image':'../outside.png'},{'motion':'bad'}):
            with self.subTest(fields=fields):self.assertRaises(ValueError,validate_scene,scene(**fields))
    def test_storyboard(self):
        rows=from_storyboard('```json\n{"scenes":[{"title":"Hi","duration":5,"dialogue":"Hello"}]}\n```');self.assertEqual(rows[0]['title'],'Hi');self.assertEqual(rows[0]['dialogue'],'Hello')
    def test_old_project(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'project.json';p.write_text('{"name":"old","text":"hi"}');self.assertEqual(load(p)['scenes'],[])
    def test_import(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);p=d/'source.png';p.write_bytes(b'hi');name=import_media(d,p);self.assertEqual((d/name).read_bytes(),b'hi')
    @unittest.skipUnless(importlib.util.find_spec('imageio_ffmpeg') and importlib.util.find_spec('PIL'),'render dependencies not installed')
    def test_real_export(self):
        from studio.render import render_timeline,ffmpeg
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);out=d/'test.mp4';render_timeline(d,[scene('One',dialogue='Hello',duration=1,motion='zoom-in'),scene('Two',duration=1,motion='pan-left')],out,640,360);self.assertGreater(out.stat().st_size,1000);subprocess.run([ffmpeg(),'-v','error','-i',str(out),'-f','null','-'],check=True)

