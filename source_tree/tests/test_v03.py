"""Regression tests for real offline media assembly and character identity."""
import json
import math
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from array import array
from studio.characters import character, voice_levels, avatar_frame
from studio.timeline import scene, save, load, from_paragraphs, validate_scene

class CharacterTests(unittest.TestCase):
    def test_identity_persists_and_old_projects_work(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'project.json';a=character('Ada',description='Yellow jacket',shirt='#F9C846')
            s=scene('Hello',character_id=a['id'])
            save(path,dict(name='Interview',text='Idea',scenes=[s],characters=[a]))
            recovered=load(path)
            self.assertEqual(recovered['characters'][0],a)
            self.assertEqual(recovered['scenes'][0]['character_id'],a['id'])
            with self.assertRaises(ValueError):save(path,dict(name='Broken',text='',scenes=[s],characters=[]))
    def test_invalid_actor(self):
        for raw in ({'shirt':'red'}, {'name':''}, {'skin':'#f00'}):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):character(**({'name':'Ada'}|raw))
    def test_original_actor_frames(self):
        a=character('Ada')
        closed=avatar_frame(a,0);open_=avatar_frame(a,2)
        self.assertEqual(closed.size,open_.size)
        self.assertNotEqual(closed.tobytes(),open_.tobytes())
    def test_non_ai_story(self):
        rows=from_paragraphs('The child finds a kite. The kite flies away. Everyone searches.')
        self.assertEqual(len(rows),3)
        self.assertEqual(rows[1]['dialogue'],'The kite flies away.')
        self.assertEqual(len({r['id'] for r in rows}),3)

try:
    import imageio_ffmpeg
    from PIL import Image
    RENDER=True
except ImportError:
    RENDER=False

@unittest.skipUnless(RENDER,'Pillow and imageio-ffmpeg required')
class RenderTests(unittest.TestCase):
    def test_mouth_audio_levels(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'voice.wav'
            rate=16000;count=rate*2
            samples=array('h',(0 if i<rate else int(11000*math.sin(i/10)) for i in range(count)))
            with wave.open(str(source),'wb') as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(samples.tobytes())
            lev=voice_levels(source,50,25)
            self.assertTrue(all(x==0 for x in lev[:25]))
            self.assertTrue(any(x>0 for x in lev[25:]))
    def test_mixed_mp4_character_render_and_sound(self):
        from studio.render import render_timeline, ffmpeg, video_has_audio
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);video=d/'imported.mp4';output=d/'result.mp4';a=character('Luka',shirt='#A34BCD')
            subprocess.run([ffmpeg(),'-hide_banner','-loglevel','error','-y',
                            '-f','lavfi','-i','color=c=green:s=320x180:r=25:d=1',
                            '-f','lavfi','-i','sine=frequency=440:sample_rate=16000:duration=1',
                            '-c:v','libx264','-c:a','aac','-shortest',str(video)],check=True)
            self.assertTrue(video_has_audio(video))
            rows=[scene('Imported film',video='imported.mp4',character_id=a['id'],duration=1,motion='still'),
                  scene('Picture',character_id=a['id'],dialogue='The end',duration=1)]
            render_timeline(d,rows,output,640,360,characters=[a])
            self.assertGreater(output.stat().st_size,4000)
            subprocess.run([ffmpeg(),'-v','error','-i',str(output),'-f','null','-'],check=True)

if __name__=='__main__':unittest.main()

