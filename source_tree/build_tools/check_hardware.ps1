$ErrorActionPreference = 'Stop'

$os = Get-CimInstance Win32_OperatingSystem
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$systemDrive = $env:SystemDrive
$ramGiB = [math]::Round($os.TotalVisibleMemorySize / 1MB, 1)

Write-Output '=== SILABS VIDEO STUDIO — HARDWARE PREFLIGHT ==='
Write-Output ("Windows: {0} (build {1})" -f $os.Caption, $os.BuildNumber)
Write-Output ("CPU: {0}" -f $cpu.Name)
Write-Output ("CPU cores / logical processors: {0} / {1}" -f $cpu.NumberOfCores, $cpu.NumberOfLogicalProcessors)
Write-Output ("Installed usable RAM: {0} GiB" -f $ramGiB)
Write-Output ("System drive: {0}" -f $systemDrive)

Write-Output "`n--- Fixed disks ---"
Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' |
    Select-Object DeviceID,
        @{Name='Free_GiB';Expression={[math]::Round($_.FreeSpace / 1GB, 1)}},
        @{Name='Size_GiB';Expression={[math]::Round($_.Size / 1GB, 1)}} |
    Format-Table -AutoSize | Out-String | Write-Output

Write-Output '--- Display adapters (WMI memory may be capped on some systems) ---'
Get-CimInstance Win32_VideoController |
    Select-Object Name,
        @{Name='Reported_VRAM_GiB';Expression={if ($_.AdapterRAM) {[math]::Round($_.AdapterRAM / 1GB, 1)} else {'Unknown'}}},
        DriverVersion |
    Format-Table -AutoSize | Out-String | Write-Output

$nvidiaSmi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
if ($nvidiaSmi) {
    Write-Output '--- NVIDIA GPU details (authoritative VRAM) ---'
    & nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
} else {
    Write-Output 'nvidia-smi not found. If the PC has an NVIDIA GPU, install/update its NVIDIA driver before the Professional build.'
}

Write-Output "`nNo information was uploaded. Copy this report into the ChatGPT conversation."
