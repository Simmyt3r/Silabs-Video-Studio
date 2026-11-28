"""Reusable, deterministic project-local vector actors.

These actors remain consistent between scenes. Lip movement is audio-level based;
this is NOT phoneme recognition or face tracking.
"""
import math
import re
import uuid
import wave
from array import array
from pathlib import Path

COLORS = {'skin': '#B77C58', 'hair': '#202638', 'shirt': '#168C91'}


def character(name='New character', **kwargs):
    item = {'id': uuid.uuid4().hex, 'name': name, 'description': '', **COLORS}
    item.update(kwargs)
    return validate_character(item)


def validate_character(raw):
    if not isinstance(raw, dict):
        raise ValueError('Character must be an object')
    item = {'id': raw.get('id'), 'name': raw.get('name'), 'description': raw.get('description', '')}
    for key in COLORS:
        item[key] = raw.get(key, COLORS[key])
    if not isinstance(item['id'], str) or not re.fullmatch(r'[0-9a-f]{32}', item['id']):
        raise ValueError('Invalid character ID')
    if not isinstance(item['name'], str) or not 1 <= len(item['name'].strip()) <= 80:
        raise ValueError('Character name must be 1–80 characters')
    if not isinstance(item['description'], str) or len(item['description']) > 800:
        raise ValueError('Character description is too long')
    for key in COLORS:
        if not isinstance(item[key], str) or not re.fullmatch(r'#[0-9A-Fa-f]{6}', item[key]):
            raise ValueError(f'Invalid {key} color; use #RRGGBB')
    item['name'] = item['name'].strip()
    return item


def voice_levels(audio_file, frame_count, fps, ffmpeg_path=None):
    """Return 0/1/2 mouth positions. Decode WAV/MP3/etc locally via FFmpeg."""
    if not audio_file:
        return [0] * frame_count
    import subprocess
    import tempfile
    if not ffmpeg_path:
        from imageio_ffmpeg import get_ffmpeg_exe
        ffmpeg_path = get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix='silabs-voice-') as directory:
        dest = Path(directory) / 'audio.wav'
        subprocess.run([str(ffmpeg_path), '-hide_banner', '-loglevel', 'error', '-y',
                        '-i', str(audio_file), '-vn', '-ac', '1', '-ar', '16000',
                        '-acodec', 'pcm_s16le', str(dest)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        with wave.open(str(dest), 'rb') as w:
            if w.getnchannels() != 1 or w.getsampwidth() != 2:
                raise ValueError('Audio decoder produced unsupported WAV format')
            samples = array('h', w.readframes(w.getnframes()))
    import sys
    if sys.byteorder == 'big':
        samples.byteswap()
    step = 16000 / fps
    rms = []
    for i in range(frame_count):
        start = round(i * step)
        stop = min(len(samples), round((i + 1) * step))
        if start >= stop:
            rms.append(0.0)
        else:
            chunk = samples[start:stop]
            rms.append(math.sqrt(sum(v*v for v in chunk) / len(chunk)))
    if not rms or max(rms) < 180:
        return [0] * frame_count
    voiced = sorted(v for v in rms if v >= 180)
    high = voiced[min(len(voiced)-1, round((len(voiced)-1)*.85))]
    high = max(500, high)
    return [0 if v < max(180, high*.12) else (1 if v < high*.55 else 2) for v in rms]


def avatar_frame(actor, mouth=0, size=(240, 310)):
    """Draw an original stylized puppet with configurable stable visual identity."""
    from PIL import Image, ImageDraw
    actor = validate_character(actor)
    w, h = size
    im = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    sx, sy = w/240, h/310
    def b(x0,y0,x1,y1):
        return (round(x0*sx),round(y0*sy),round(x1*sx),round(y1*sy))
    d.ellipse(b(24,230,216,412), fill=actor['shirt'], outline='#14353A', width=max(2,round(3*sx)))
    d.rounded_rectangle(b(99,204,142,258),radius=round(10*sx),fill=actor['skin'])
    d.ellipse(b(48,34,195,227), fill=actor['skin'], outline='#47352C', width=max(2,round(2*sx)))
    d.pieslice(b(45,18,198,125),180,360,fill=actor['hair'])
    d.ellipse(b(70,115,86,126),fill='#252329')
    d.ellipse(b(156,115,172,126),fill='#252329')
    d.arc(b(107,127,135,163), 0, 110, fill='#754835', width=max(2,round(2*sx)))
    if mouth == 0:
        d.arc(b(97,167,147,182),0,180,fill='#4B2024',width=max(3,round(4*sx)))
    elif mouth == 1:
        d.ellipse(b(106,167,141,186),fill='#6D2A32')
        d.line((round(111*sx),round(170*sy),round(137*sx),round(170*sy)),fill='#FFE5D9',width=max(2,round(3*sx)))
    else:
        d.ellipse(b(108,162,138,198),fill='#5C1E2C')
        d.ellipse(b(116,185,132,195),fill='#C7627B')
    return im


def write_avatar_frames(directory, actor, levels, size=(240, 310)):
    """Write RGBA image sequence for FFmpeg overlay (called only for actor scenes)."""
    directory.mkdir(parents=True, exist_ok=True)
    variants = {n: avatar_frame(actor, n, size=size) for n in (0,1,2)}
    for index, state in enumerate(levels):
        variants[state].save(directory / f'{index:06}.png')

