"""Build-time only. Download model files and record immutable resolved revisions."""
import argparse,json,shutil
from pathlib import Path
from huggingface_hub import HfApi,snapshot_download
SPECS=[('qwen','Qwen/Qwen2.5-3B-Instruct-GGUF',['qwen2.5-3b-instruct-q4_k_m.gguf','README.md','LICENSE*']),('sd15','stable-diffusion-v1-5/stable-diffusion-v1-5',['model_index.json','README.md','LICENSE*','**/*.json','**/*.txt','**/*.fp16.safetensors']),('wan','Wan-AI/Wan2.1-T2V-1.3B-Diffusers',['model_index.json','README.md','LICENSE*','**/*.json','**/*.safetensors','**/*.model','**/*.txt']),('piper','rhasspy/piper-voices',['en/en_US/lessac/medium/*','README.md','LICENSE*'])]
REQUIRED={'qwen':['qwen2.5-3b-instruct-q4_k_m.gguf'],'sd15':['model_index.json','unet/diffusion_pytorch_model.fp16.safetensors','vae/diffusion_pytorch_model.fp16.safetensors'],'wan':['model_index.json','transformer/config.json','vae/config.json','text_encoder/config.json'],'piper':['en/en_US/lessac/medium/en_US-lessac-medium.onnx','en/en_US/lessac/medium/en_US-lessac-medium.onnx.json']}
def main():
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--edition',choices=('standard','professional'),default='professional');p.add_argument('--lock',type=Path);a=p.parse_args();a.root.mkdir(parents=True,exist_ok=True)
    pinned={r['name']:r for r in json.loads(a.lock.read_text(encoding='utf-8'))} if a.lock else {};lock=[]
    for name,repo,patterns in SPECS:
        if name=='wan' and a.edition=='standard':continue
        if a.lock and (name not in pinned or pinned[name]['source']!=repo):raise ValueError(f'Model lock missing or mismatched: {name}')
        rev=pinned[name]['revision'] if a.lock else HfApi().model_info(repo).sha
        print(f'Downloading {name} @ {rev}',flush=True);snapshot_download(repo_id=repo,revision=rev,local_dir=a.root/name,allow_patterns=patterns)
        missing=[f for f in REQUIRED[name] if not (a.root/name/f).is_file()]
        if name=='sd15' and not list((a.root/name/'text_encoder').glob('*.fp16.safetensors')):missing.append('text_encoder/*.fp16.safetensors')
        if missing:raise RuntimeError(f'{name}: missing {missing}')
        shutil.rmtree(a.root/name/'.cache',ignore_errors=True);lock.append({'name':name,'source':repo,'revision':rev,'include':patterns})
    (a.root/'model-lock.json').write_text(json.dumps(lock,indent=2),encoding='utf-8')
if __name__=='__main__':main()

