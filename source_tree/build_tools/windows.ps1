param([ValidateSet('standard','professional')][string]$Edition='professional')
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$drive = (Get-Item .).PSDrive
if ($drive.Free -lt $(if ($Edition -eq 'standard') { 45GB } else { 100GB })) { throw 'Complete build requires at least 100 GiB free. Use a larger or self-hosted Windows x64 runner.' }
Remove-Item payload, release, build-runtime -Recurse -Force -ErrorAction SilentlyContinue
$target = Join-Path (Get-Location) 'payload'
New-Item -ItemType Directory -Force $target, "$target/runtime", "$target/studio", release | Out-Null
python -m pip install --disable-pip-version-check pyinstaller huggingface_hub Pillow
python build_tools/models.py "$target/models" --edition $Edition
Invoke-WebRequest 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip' -OutFile python-embed.zip
Expand-Archive python-embed.zip "$target/runtime" -Force
Remove-Item python-embed.zip
@('python311.zip','.','Lib/site-packages','import site') | Set-Content "$target/runtime/python311._pth" -Encoding ascii
$site = "$target/runtime/Lib/site-packages"
if ($Edition -eq 'standard') { $torchIndex = 'https://download.pytorch.org/whl/cpu' } else { $torchIndex = 'https://download.pytorch.org/whl/cu126' }
python -m venv build-runtime
$buildPython = Join-Path (Get-Location) "build-runtime/Scripts/python.exe"
& $buildPython -m pip install --no-cache-dir --index-url $torchIndex torch==2.7.1 torchvision==0.22.1
& $buildPython -m pip install --no-cache-dir --only-binary=:all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu -r requirements-runtime.txt
New-Item -ItemType Directory -Force $site | Out-Null
Copy-Item build-runtime/Lib/site-packages/* $site -Recurse -Force
Copy-Item studio/*.py "$target/studio/"
Copy-Item README.md "$target/README.md"
& "$target/runtime/python.exe" -c "import torch, llama_cpp, piper, diffusers, transformers, imageio_ffmpeg; print('Local runtime imports OK')"
& $buildPython -m pip list --path $site --format=json | Set-Content "$target/runtime-lock.json" -Encoding utf8
python -m PyInstaller --clean --noconfirm --onefile --windowed --name SilabsVideoStudio --distpath $target studio/app.py
python -m PyInstaller --clean --noconfirm --onefile --windowed --name Setup --distpath release build_tools/setup_gui.py
python build_tools/pack.py $target release
python build_tools/verify_bundle.py release

