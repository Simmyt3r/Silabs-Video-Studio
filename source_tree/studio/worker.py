"""Local inference subprocess. No remote providers or automatic downloads."""
import os,sys,json,wave,subprocess
from pathlib import Path
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',DO_NOT_TRACK='1')
ROOT=Path(__file__).resolve().parents[1]; MODELS=ROOT/'models'

def required(p):
    if not p.exists(): raise FileNotFoundError(f'Bundled asset missing: {p.name}. Reinstall the complete offline package.')
    return p

def run(task):
    kind=task['kind']; prompt=task.get('prompt',''); out=Path(task['output']); out.parent.mkdir(parents=True,exist_ok=True)
    if kind=='diagnostics':
        import shutil, platform
        info={'platform':platform.platform(),'free_GiB':round(shutil.disk_usage(ROOT).free/1024**3,1),'models':{n:(MODELS/n).is_dir() for n in ('qwen','sd15','wan','piper')}}
        try:
            import torch
            info['CUDA']=torch.cuda.is_available()
            if info['CUDA']:info['GPU']=torch.cuda.get_device_name(0);info['VRAM_GiB']=round(torch.cuda.get_device_properties(0).total_memory/1024**3,1)
        except Exception as e:info['torch_error']=str(e)
        out.write_text(json.dumps(info,indent=2),encoding='utf-8')
    elif kind=='timeline':
        try: from .render import render_timeline
        except ImportError: from render import render_timeline
        render_timeline(Path(task['project']),task['scenes'],out,width=task.get('width',1280),height=task.get('height',720),characters=task.get('characters',[]))
    elif kind in ('script','storyboard'):
        from llama_cpp import Llama
        model=Llama(model_path=str(required(MODELS/'qwen/Qwen3-4B-Q4_K_M.gguf')),n_ctx=8192,n_gpu_layers=0,verbose=False)
        result=model.create_chat_completion(messages=[{'role':'system','content':('Return only JSON with a scenes array. Each scene has title, visual, dialogue, duration (seconds, 2–20), motion (still, zoom-in, zoom-out, pan-left, pan-right). Create 3–8 scenes.' if kind=='storyboard' else 'You are an animation director. Write a concise ordered storyboard including each scene, visual description, action and dialogue.')},{'role':'user','content':prompt+'\n/no_think'}],max_tokens=1800,temperature=0.7,top_p=0.8)
        content=result['choices'][0]['message']['content']
        if kind=='storyboard':
            try: from .timeline import from_storyboard
            except ImportError: from timeline import from_storyboard
            content=json.dumps(from_storyboard(content),ensure_ascii=False,indent=2)
        out.write_text(content,encoding='utf-8')
    elif kind=='voice_all':
        from piper import PiperVoice
        voice=PiperVoice.load(str(required(MODELS/'piper/en/en_US/lessac/medium/en_US-lessac-medium.onnx')))
        mapping={}
        for item in task['scenes']:
            if item.get('dialogue','').strip() and not item.get('audio'):
                file=Path(task['project'])/('voice-'+item['id']+'.wav')
                temp=file.with_suffix('.wav.tmp')
                with wave.open(str(temp),'wb') as w:voice.synthesize_wav(item['dialogue'],w)
                os.replace(temp,file);mapping[item['id']]=file.name
                print('Narrated scene '+item['title'],flush=True)
        out.write_text(json.dumps(mapping,indent=2),encoding='utf-8')
    elif kind=='image':
        import torch
        from diffusers import StableDiffusionPipeline
        gpu=torch.cuda.is_available(); pipe=StableDiffusionPipeline.from_pretrained(str(required(MODELS/'sd15')),local_files_only=True,variant='fp16',torch_dtype=torch.float16 if gpu else torch.float32,use_safetensors=True)
        pipe.to('cuda' if gpu else 'cpu'); pipe(prompt,num_inference_steps=20).images[0].save(out)
    elif kind=='video':
        import torch
        required(MODELS/'wan/model_index.json')
        if not torch.cuda.is_available(): raise RuntimeError('Wan requires a compatible NVIDIA GPU for this build. Use still animation instead.')
        from diffusers import WanPipeline,AutoencoderKLWan
        from diffusers.utils import export_to_video
        path=required(MODELS/'wan'); vae=AutoencoderKLWan.from_pretrained(str(path),subfolder='vae',torch_dtype=torch.float32,local_files_only=True)
        pipe=WanPipeline.from_pretrained(str(path),vae=vae,torch_dtype=torch.bfloat16,local_files_only=True)
        pipe.enable_model_cpu_offload(); pipe.vae.enable_tiling(); frames=pipe(prompt=prompt,height=480,width=832,num_frames=33,num_inference_steps=25).frames[0]; export_to_video(frames,str(out),fps=16)
    elif kind=='voice':
        from piper import PiperVoice
        path=required(MODELS/'piper/en/en_US/lessac/medium/en_US-lessac-medium.onnx'); voice=PiperVoice.load(str(path))
        with wave.open(str(out),'wb') as w: voice.synthesize_wav(prompt,w)
    elif kind=='render':
        import imageio_ffmpeg
        image=required(Path(task['image'])); audio=required(Path(task['audio'])); ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run([ffmpeg,'-y','-loop','1','-i',str(image),'-i',str(audio),'-vf',"scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,zoompan=z='min(zoom+0.0005,1.1)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1280x720:fps=25",'-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-shortest',str(out)],check=True)
    else: raise ValueError('Unknown task')
    print(str(out),flush=True)

if __name__=='__main__': run(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
