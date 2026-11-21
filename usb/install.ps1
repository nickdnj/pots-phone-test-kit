# POTS exhibit phone installer. Started by INSTALL.bat (run as administrator).
# Works offline: everything it needs is on the USB stick next to this file.
# Requires Windows 8.1 / 10 / 11 (uses the built-in PowerShell network and task cmdlets).

$ErrorActionPreference = 'Stop'
$src  = Split-Path -Parent $MyInvocation.MyCommand.Path
$dest = 'C:\exhibit'
$ip   = '192.168.10.1'
$task = 'POTS Exhibit Phone'

function Step($t) { Write-Host ""; Write-Host "== $t ==" -ForegroundColor Cyan }

try {
    Step "Checking this PC"
    $os = Get-CimInstance Win32_OperatingSystem
    $arch = if ([Environment]::Is64BitOperatingSystem) { 'amd64' } else { 'win32' }
    Write-Host "$($os.Caption) build $($os.BuildNumber), $arch"

    Step "Stopping any copy that is already running"
    if (Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue) {
        Stop-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue
    }
    Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.ExecutablePath -like "$dest\python\*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force; Write-Host "stopped PID $($_.ProcessId)" }
    Start-Sleep -Seconds 1

    Step "Copying files to $dest"
    New-Item -ItemType Directory -Force $dest | Out-Null
    Copy-Item -Recurse -Force "$src\exhibit\*" $dest
    if (Test-Path "$dest\python") { Remove-Item -Recurse -Force "$dest\python" }
    Copy-Item -Recurse -Force "$src\python\$arch" "$dest\python"
    $ver = & "$dest\python\python.exe" -c "import sys; print(sys.version.split()[0])"
    if ($LASTEXITCODE -ne 0) { throw "the bundled Python did not start" }
    Write-Host "Python $ver ready"
    & "$dest\python\python.exe" "$dest\native\sipplay.py" --check --audio "$dest\audio"
    if ($LASTEXITCODE -ne 0) { throw "the exhibit failed its self-check (audio files?)" }

    Step "Firewall: allowing the phone box to reach the exhibit"
    foreach ($n in 'Exhibit SIP', 'Exhibit RTP', 'Exhibit Python') {
        Get-NetFirewallRule -DisplayName $n -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    }
    New-NetFirewallRule -DisplayName 'Exhibit SIP' -Direction Inbound -Protocol UDP -LocalPort 5060 -Action Allow -Profile Any | Out-Null
    New-NetFirewallRule -DisplayName 'Exhibit RTP' -Direction Inbound -Protocol UDP -LocalPort 10000-10100 -Action Allow -Profile Any | Out-Null
    New-NetFirewallRule -DisplayName 'Exhibit Python' -Direction Inbound -Program "$dest\python\python.exe" -Action Allow -Profile Any | Out-Null
    Write-Host "3 rules added"

    Step "Network port cabled to the HT801"
    $adapters = @(Get-NetAdapter -Physical | Sort-Object Name)
    $adapters | Format-Table Name, InterfaceDescription, Status -AutoSize | Out-Host
    $wired = @($adapters | Where-Object { $_.Name -notmatch 'Wi-?Fi|Wireless|Bluetooth' -and $_.InterfaceDescription -notmatch 'Wireless|Wi-?Fi|Bluetooth' })
    $up = @($wired | Where-Object Status -eq 'Up')
    $default = if ($up.Count -eq 1) { $up[0].Name } elseif ($wired.Count -ge 1) { $wired[0].Name } else { '' }
    Write-Host "Type the Name of the port whose cable goes to the HT801."
    Write-Host "Press Enter for [$default], or type SKIP to leave the network alone."
    $name = Read-Host "Port"
    if ([string]::IsNullOrWhiteSpace($name)) { $name = $default }
    if ($name -ne 'SKIP') {
        $ad = Get-NetAdapter -Name $name -ErrorAction SilentlyContinue
        if (-not $ad) { throw "no network port named '$name'" }
        $gw = Get-NetIPConfiguration -InterfaceAlias $name -ErrorAction SilentlyContinue
        if ($gw -and $gw.IPv4DefaultGateway) {
            Write-Host "WARNING: '$name' is connected to a router ($($gw.IPv4DefaultGateway.NextHop))." -ForegroundColor Yellow
            Write-Host "If this is the PC's normal network connection, changing it will cut the PC off that network." -ForegroundColor Yellow
            if ((Read-Host "Change it anyway? (y/N)") -notmatch '^[yY]') { throw "stopped at your request; nothing on the network was changed" }
        }
        & netsh interface ipv4 set address name="$name" static $ip 255.255.255.0 | Out-Host
        if ($LASTEXITCODE -ne 0) { throw "could not set $ip on '$name'" }
        Write-Host "'$name' is now $ip (no router, no internet: phone box only)"
    }

    Step "Keep the PC awake (a sleeping PC means a dead phone)"
    & powercfg /change standby-timeout-ac 0
    & powercfg /change hibernate-timeout-ac 0
    Write-Host "sleep and hibernate turned off while on mains power (the screen may still turn off)"

    Step "Start automatically when the PC turns on"
    $a = New-ScheduledTaskAction -Execute "$dest\start-exhibit.bat"
    $t = New-ScheduledTaskTrigger -AtStartup
    $s = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries `
         -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew `
         -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)
    $p = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
    Register-ScheduledTask -TaskName $task -Action $a -Trigger $t -Settings $s -Principal $p -Force | Out-Null
    Start-ScheduledTask -TaskName $task
    Write-Host "task '$task' registered and started"
    Start-Sleep -Seconds 4
    if (Test-Path "$dest\exhibit.log") { Get-Content "$dest\exhibit.log" -Tail 3 | Out-Host }

    Step "DONE"
    Write-Host "HT801 settings (web page, from this PC once cabled: http://192.168.10.2):"
    Write-Host "  Network Settings > Ethernet Settings: Statically configured, IP 192.168.10.2   Subnet 255.255.255.0   Default Router 192.168.10.1"
    Write-Host "  Port Settings > FXS PORT: Primary SIP Server 192.168.10.1 (Off-hook Auto-Dial 100)"
    Write-Host "Watch the exhibit:  double-click C:\exhibit\show-log.bat"
    Write-Host "Lift the handset: you should hear dial tone, dialing, then the story."
}
catch {
    Write-Host ""
    Write-Host "INSTALL FAILED: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
