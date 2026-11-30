param([Parameter(Mandatory=$true)][string]$AppFolder)
$ErrorActionPreference = 'Stop'
$folder = (Resolve-Path -LiteralPath $AppFolder).Path
$python = Join-Path $folder '.venv\Scripts\pythonw.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Run Setup_AirHand.bat first.' }
$shell = New-Object -ComObject WScript.Shell
$shortcutPath = Join-Path ([Environment]::GetFolderPath('Desktop')) 'AirHand.lnk'
if (Test-Path -LiteralPath $shortcutPath) { throw 'AirHand.lnk already exists. Rename or remove it before creating a new shortcut.' }
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $python
$shortcut.Arguments = '"' + (Join-Path $folder 'launch.py') + '"'
$shortcut.WorkingDirectory = $folder
$shortcut.IconLocation = (Join-Path $folder 'assets\airhand.ico') + ',0'
$shortcut.Description = 'AirHand Desktop - webcam gesture control'
$shortcut.Save()
Write-Host 'Created AirHand shortcut on your Desktop.'
