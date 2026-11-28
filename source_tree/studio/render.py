"""Deterministic offline timeline renderer, including silent scenes and placeholder art."""
import subprocess, tempfile, os, textwrap, wave
from pathlib import Path
try: from .timeline import validate_scene
except ImportError: from timeline import validate_scene

def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

def call(args):
    subprocess.run([ffmpeg(),'-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)

def draw_text(draw, xy, text, size, fill):
    from PIL import ImageFont
    try: font=ImageFont.truetype(str(Path(__file__).resolve().parent/'assets'/'DejaVuSans.ttf'),size)
    except OSError:
        try: font=ImageFont.truetype('arial.ttf' if os.name=='nt' else 'DejaVuSans.ttf',size)
        except OSError: font=ImageFont.load_default()
    draw.multiline_text(xy,text,font=font,fill=fill,spacing=6)

def placeholder(s,path,w,h):
    from PIL import Image,ImageDraw
    im=Image.new('RGB',(w,h),'#142641'); d=ImageDraw.Draw(im)
    d.ellipse((w*.65,-h*.35,w*1.1,h*.5),fill='#24546b'); d.ellipse((-w*.15,h*.55,w*.4,h*1.15),fill='#18465a')
    draw_text(d,(int(w*.08),int(h*.16)),textwrap.fill(s['title'],30),max(20,w//24),'white')
    draw_text(d,(int(w*.08),int(h*.43)),textwrap.fill(s['visual'][:300],55),max(12,w//48),'#b9e0e8'); im.save(path)

def captions(s,path,w,h):
    from PIL import Image,ImageDraw
    im=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(im)
    if s['dialogue']:
        text=textwrap.fill(s['dialogue'][:250],max(20,w//18)); lines=text.splitlines()[:4]; size=max(12,w//40); height=(size+10)*len(lines)+28
        d.rounded_rectangle((int(w*.04),h-height-12,int(w*.96),h-12),radius=10,fill=(12,20,32,220));draw_text(d,(int(w*.07),h-height), '\n'.join(lines),size,'white')
    im.save(path)

def video_has_audio(path):
    """Probe an imported clip with the same bundled FFmpeg used for rendering."""
    result = subprocess.run([ffmpeg(), '-hide_banner', '-i', str(path)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                            text=True, encoding='utf-8', errors='replace')
    return 'Audio:' in result.stderr


def render_timeline(project, scenes, output, width=1280, height=720, fps=25, caption=True, characters=None):
    """Render PNG backgrounds, locally generated AI clips, and consistent puppet actors."""
    project=Path(project); output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
    if not scenes: raise ValueError('Add at least one scene')
    if (width,height) not in ((1280,720),(1920,1080),(720,1280),(640,360)): raise ValueError('Unsupported resolution')
    if fps not in (24,25,30): raise ValueError('Unsupported FPS')
    try: from .characters import validate_character, voice_levels, write_avatar_frames
    except ImportError: from characters import validate_character, voice_levels, write_avatar_frames
    characters={c['id']:validate_character(c) for c in (characters or [])}
    with tempfile.TemporaryDirectory(prefix='silabs-render-',dir=output.parent) as tmp:
        tmp=Path(tmp); clips=[]
        for i,raw in enumerate(scenes):
            s=validate_scene(raw); print(f'Rendering scene {i+1}/{len(scenes)}: {s["title"]}',flush=True)
            frames=round(s['duration']*fps); duration=frames/fps; denominator=max(1,frames-1)
            args=['-filter_complex_threads','1']
            if s['video']:
                video=project/s['video']
                if not video.is_file(): raise FileNotFoundError(f'Video missing for {s["title"]}: {s["video"]}')
                args+=['-stream_loop','-1','-i',video]
                base=(f'[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,'
                      f'crop={width}:{height},fps={fps},trim=duration={duration},'
                      'setpts=PTS-STARTPTS,setsar=1[v]')
            else:
                image=project/s['image'] if s['image'] else tmp/f'placeholder-{i}.png'
                if not s['image']: placeholder(s,image,width,height)
                if not image.is_file(): raise FileNotFoundError(f'Image missing for {s["title"]}: {s["image"]}')
                args+=['-i',image]
                motion={'still':('1','iw/2-iw/zoom/2'),
                        'zoom-in':(f'1+0.12*on/{denominator}','iw/2-iw/zoom/2'),
                        'zoom-out':(f'1.12-0.12*on/{denominator}','iw/2-iw/zoom/2'),
                        'pan-left':('1.12',f'(iw-iw/zoom)*(1-on/{denominator})'),
                        'pan-right':('1.12',f'(iw-iw/zoom)*on/{denominator}')}[s['motion']]
                base=(f"[0:v]scale={width*2}:{height*2}:force_original_aspect_ratio=increase,"
                      f"crop={width*2}:{height*2},zoompan=z='{motion[0]}':x='{motion[1]}':"
                      f"y='ih/2-ih/zoom/2':d={frames}:s={width}x{height}:fps={fps},setsar=1[v]")
            layers=[base]; video_label='[v]'; index=1
            audio=project/s['audio'] if s['audio'] else None
            if audio and not audio.is_file(): raise FileNotFoundError(f'Audio missing for {s["title"]}: {s["audio"]}')
            if s['character_id']:
                actor=characters.get(s['character_id'])
                if actor is None:raise ValueError(f'Scene {s["title"]} refers to a missing character')
                avatar_w=min(240,max(160,width//4));avatar_h=round(avatar_w*310/240)
                mouth_audio=audio or (project/s['video'] if s['video'] and video_has_audio(project/s['video']) else None)
                levels=voice_levels(mouth_audio,frames,fps,ffmpeg())
                actor_dir=tmp/f'actor-{i:03}';write_avatar_frames(actor_dir,actor,levels,size=(avatar_w,avatar_h))
                args+=['-framerate',str(fps),'-start_number','0','-i',actor_dir/'%06d.png']
                x=width-avatar_w-max(10,width//32);y=height-avatar_h-max(8,height//32)
                layers.append(f'{video_label}[{index}:v]overlay={x}:{y}:format=auto[avatar]')
                video_label='[avatar]';index+=1
            if caption:
                overlay=tmp/f'caption-{i}.png'; captions(s,overlay,width,height)
                args+=['-i',overlay]
                layers.append(f'{video_label}[{index}:v]overlay=0:0:format=auto[out]')
                video_label='[out]';index+=1
            if audio:
                args+=['-i',audio];audio_map=f'{index}:a:0';index+=1
            elif s['video'] and video_has_audio(project/s['video']):
                audio_map='0:a:0'
            else:
                args+=['-f','lavfi','-i','anullsrc=r=48000:cl=stereo'];audio_map=f'{index}:a:0';index+=1
            clip=tmp/f'clip-{i:03}.mp4'
            args+=['-filter_complex',';'.join(layers),'-map',video_label,'-map',audio_map,
                   '-af','apad','-t',str(duration),'-c:v','libx264','-threads','2',
                   '-preset','fast','-crf','20','-pix_fmt','yuv420p','-c:a','aac',
                   '-ar','48000','-ac','2',clip]
            call(args);clips.append(clip)
        manifest=tmp/'concat.txt'
        manifest.write_text(''.join(f"file '{p.name}'\n" for p in clips),encoding='utf-8')
        final=tmp/'final.mp4'
        call(['-f','concat','-safe','1','-i',manifest,'-c','copy','-movflags','+faststart',final])
        os.replace(final,output)
    return output

