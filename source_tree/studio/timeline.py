"""Local storyboard model; no AI dependencies, safe project-relative media paths."""
import json, math, os, re, uuid, shutil
from pathlib import Path
MOTIONS = ('still', 'zoom-in', 'zoom-out', 'pan-left', 'pan-right')

def scene(name='New scene', **kwargs):
    return dict(id=uuid.uuid4().hex, title=name, visual='', dialogue='', image='', audio='', video='', character_id='', duration=5, motion='zoom-in', **{}) | kwargs

def validate_scene(s):
    if not isinstance(s, dict): raise ValueError('Scene must be an object')
    r=scene(); r.update({k:s[k] for k in r if k in s})
    for k in ('id','title','visual','dialogue','image','audio','video','character_id','motion'):
        if not isinstance(r[k],str): raise ValueError(f'{k} must be text')
    if not re.fullmatch(r'[a-f0-9]{32}', r['id']): raise ValueError('Invalid scene ID')
    if isinstance(r['duration'],bool): raise ValueError('Invalid duration')
    r['duration']=float(r['duration'])
    if not math.isfinite(r['duration']) or not 0.5<=r['duration']<=120: raise ValueError('Duration must be 0.5–120 seconds')
    if r['motion'] not in MOTIONS: raise ValueError('Invalid motion')
    if r['character_id'] and not re.fullmatch(r'[0-9a-f]{32}',r['character_id']): raise ValueError('Invalid character ID')
    for k in ('image','audio','video'):
        if r[k] and (not re.fullmatch(r'[a-zA-Z0-9_.-]+',r[k]) or r[k] in ('.','..')): raise ValueError('Media must be a project-relative filename')
    return r

def load(path):
    data=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data,dict): raise ValueError('Invalid project')
    rows=[validate_scene(s) for s in data.get('scenes',[])]
    if len({s['id'] for s in rows})!=len(rows): raise ValueError('Duplicate scene ID')
    try: from .characters import validate_character
    except ImportError: from characters import validate_character
    actors=[validate_character(c) for c in data.get('characters',[])]
    if len({a['id'] for a in actors})!=len(actors):raise ValueError('Duplicate character ID')
    if any(s['character_id'] and s['character_id'] not in {a['id'] for a in actors} for s in rows):raise ValueError('Scene references missing character')
    return dict(name=str(data.get('name','Untitled')),text=str(data.get('text','')),scenes=rows,characters=actors)

def save(path, data):
    rows=[validate_scene(s) for s in data['scenes']]
    if len({s['id'] for s in rows})!=len(rows): raise ValueError('Duplicate scene ID')
    try: from .characters import validate_character
    except ImportError: from characters import validate_character
    actors=[validate_character(c) for c in data.get('characters',[])]
    if len({a['id'] for a in actors})!=len(actors):raise ValueError('Duplicate character ID')
    if any(s['character_id'] and s['character_id'] not in {a['id'] for a in actors} for s in rows):raise ValueError('Scene references missing character')
    tmp=path.with_name(path.name+'.tmp')
    tmp.write_text(json.dumps(dict(name=data['name'],text=data['text'],scenes=rows,characters=actors),indent=2,ensure_ascii=False),encoding='utf-8'); os.replace(tmp,path)

def import_media(project, source):
    source=Path(source); suffix=source.suffix.lower()
    if suffix not in ('.png','.jpg','.jpeg','.webp','.wav','.mp3','.m4a','.ogg','.mp4','.mov','.webm','.mkv'): raise ValueError('Unsupported media type')
    name=uuid.uuid4().hex+suffix; shutil.copyfile(source,project/name); return name

def from_storyboard(raw):
    raw=raw.strip(); raw=re.sub(r'^```(?:json)?\s*|\s*```$','',raw,flags=re.I)
    data=json.loads(raw); rows=data.get('scenes',[]) if isinstance(data,dict) else data
    if not isinstance(rows,list) or not 1<=len(rows)<=40: raise ValueError('Storyboard must include 1–40 scenes')
    return [validate_scene(scene(title if isinstance(title,str) else f'Scene {i+1}', visual=r.get('visual',''),dialogue=r.get('dialogue',''),duration=r.get('duration',5),motion=r.get('motion','zoom-in'))) for i,r in enumerate(rows) for title in [r.get('title',f'Scene {i+1}')]]


def from_paragraphs(text):
    """Produce a basic, reproducible storyboard without an AI model."""
    chunks=[p.strip() for p in re.split(r'\n\s*\n',text.strip()) if p.strip()]
    if len(chunks)==1:
        chunks=[p.strip() for p in re.split(r'(?<=[.!?])\s+',chunks[0]) if p.strip()]
    if not chunks: raise ValueError('Enter a story or narration first')
    if len(chunks)>40: raise ValueError('A film can contain at most 40 scenes; shorten the text')
    rows=[]
    for i,words in enumerate(chunks):
        heading=words[:47]+('…' if len(words)>47 else '')
        rows.append(scene(f'{i+1}. {heading}', visual=words[:800], dialogue=words[:800],
                          duration=round(min(20,max(3,len(words.split())/2.2)),1)))
    return rows

