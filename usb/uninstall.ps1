# Removes the POTS exhibit phone: stops it, removes the start-up task and firewall rules,
# and optionally returns the HT801 network port to automatic (DHCP) and deletes C:\exhibit.
$dest = 'C:\exhibit'; $task = 'POTS Exhibit Phone'
if (Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue) {
    Stop-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $task -Confirm:$false
    Write-Host "removed task '$task'"
}
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
    Where-Object { $_.ExecutablePath -like "$dest\python\*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force; Write-Host "stopped PID $($_.ProcessId)" }
foreach ($n in 'Exhibit SIP', 'Exhibit RTP', 'Exhibit Python') {
    Get-NetFirewallRule -DisplayName $n -ErrorAction SilentlyContinue | Remove-NetFirewallRule
}
Write-Host "removed firewall rules"
Get-NetAdapter -Physical | Format-Table Name, InterfaceDescription, Status -AutoSize | Out-Host
$name = Read-Host "Port to return to automatic (DHCP) addressing, or Enter to leave it as is"
if ($name) { & netsh interface ipv4 set address name="$name" dhcp | Out-Host; Write-Host "'$name' set back to DHCP" }
if ((Read-Host "Delete $dest too? (y/N)") -match '^[yY]') { Remove-Item -Recurse -Force $dest; Write-Host "deleted $dest" }
Write-Host "Uninstall finished."
