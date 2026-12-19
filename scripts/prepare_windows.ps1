# Setup worker of the Windows launcher: builds Mega Man X7 (USA) on this PC from the player's own disc image.
# The launcher starts it with stdout and stderr in setup.log. It prints "progress <0-1> <step>" lines, which the launcher
# shows on its status line and RecompLauncher on its setup bar.
#
#   -Image <file>      the player's .iso (first setup, or a new copy)
#   -Reuse <folder>    build from the disc image an earlier installation kept, instead of -Image
#   -Patch <file>      a mod's xdelta patch: applied to the retail disc given by -Image or -Reuse, and the mod is built
#   -BuildRoot <dir>   where installations live: <dir>\SLUS-20487 is made and filled
#   -Managed           started by RecompLauncher: a wrong file is also named in a "wrong-input game <reason>" line
#   -Built             the launcher found a finished build: return at once when the same image is given again
#
# The game may be the retail disc or a known mod of it (check_disc.py's EDITIONS): the "ready" marker's second line names
# the one built, so the launcher gives a mod its own memory card and saves.
# Steps: check that the image is the USA disc (or a known mod's), copy the translator's source into the installation, link the image into
# it, fetch the portable build tools (ps2-native-recomp's scripts\portable.ps1: pinned files from their publishers,
# each checked against its SHA-256), then run scripts\build_game.sh there.
param([string]$Image, [string]$Reuse, [string]$Patch, [Parameter(Mandatory = $true)][string]$BuildRoot, [switch]$Managed, [switch]$Built)
$ErrorActionPreference = 'Stop'
# A parent PowerShell 7 process may pass a module path without the Windows PowerShell modules.
$env:PSModulePath = "$PSHOME\Modules;$env:PSModulePath"
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)

$Serial = 'SLUS-20487'
$BootName = 'SLUS_204.87'
$BootSize = 3553328
$BootSha256 = 'd19dd2e618fa62ed81aa6534d9d3d34155c2866cc0f9a4e31849d63f97deab53'
$DiscSize = 1273069568
# The known mods' programs (check_disc.py's EDITIONS, which also checks a patched disc whole): SHA-256 -> id, name.
$Editions = @{
    '67402532661a6d2cf0492b4ebd29d7427b68c68f1473457c902fedfe39f560ee' = @('ns152', "N's Edition 1.5.2")
}
$Game = 'mmx7'

function Say([string]$text) { [Console]::Out.WriteLine($text); [Console]::Out.Flush() }
function Step([double]$fraction, [string]$label) {
    Say ('progress {0} {1}' -f $fraction.ToString([Globalization.CultureInfo]::InvariantCulture), $label)
}

# The wrong file is the player's to fix: RecompLauncher reopens the row of the input named after "wrong-input".
class WrongDisc : Exception { WrongDisc([string]$message) : base($message) {} }

function Read-Bytes([IO.Stream]$stream, [long]$offset, [int]$count) {
    $buffer = New-Object byte[] $count
    $stream.Position = $offset
    $done = 0
    while ($done -lt $count) {
        $read = $stream.Read($buffer, $done, $count - $done)
        if ($read -le 0) { throw [WrongDisc]::new('The disc image ends early. Make a complete image of your disc.') }
        $done += $read
    }
    , $buffer
}

# Reads the top folder of an ISO 9660 image (2048-byte sectors) and checks SYSTEM.CNF and the game's program. Returns the
# edition: @(id, name), retail or a known mod.
function Test-Disc([string]$path) {
    if (![IO.File]::Exists($path)) { throw "The disc image is not there: $path" }
    $notIso = 'This file is not a PlayStation 2 disc image in .iso form. Convert a CHD or CSO copy of your disc to ISO first.'
    $stream = [IO.File]::Open($path, 'Open', 'Read', 'ReadWrite')
    try {
        if ($stream.Length -lt 20 * 2048) { throw [WrongDisc]::new($notIso) }
        $volume = Read-Bytes $stream (16 * 2048) 2048
        if ($volume[0] -ne 1 -or [Text.Encoding]::ASCII.GetString($volume, 1, 5) -ne 'CD001') { throw [WrongDisc]::new($notIso) }
        $rootSector = [BitConverter]::ToUInt32($volume, 158)
        $rootBytes = [BitConverter]::ToUInt32($volume, 166)
        if ($rootBytes -eq 0 -or $rootBytes -gt 1MB) { throw [WrongDisc]::new($notIso) }
        $folder = Read-Bytes $stream ([long]$rootSector * 2048) ([int]$rootBytes)
        $files = @{}
        $at = 0
        while ($at -lt $folder.Length) {
            $length = $folder[$at]
            if ($length -eq 0) { $at = ([int][Math]::Floor($at / 2048) + 1) * 2048; continue }   # records never cross a sector
            if ($at + 33 + $folder[$at + 32] -gt $folder.Length) { break }
            if (($folder[$at + 25] -band 2) -eq 0) {
                $name = [Text.Encoding]::ASCII.GetString($folder, $at + 33, $folder[$at + 32]).ToUpperInvariant()
                $files[($name -replace ';\d+$', '')] = @([BitConverter]::ToUInt32($folder, $at + 2), [BitConverter]::ToUInt32($folder, $at + 10))
            }
            $at += $length
        }
        if (!$files.ContainsKey('SYSTEM.CNF') -or $files['SYSTEM.CNF'][1] -gt 4096) {
            throw [WrongDisc]::new('This image has no SYSTEM.CNF, so it is not a PlayStation 2 game disc.')
        }
        $config = [Text.Encoding]::ASCII.GetString((Read-Bytes $stream ([long]$files['SYSTEM.CNF'][0] * 2048) ([int]$files['SYSTEM.CNF'][1])))
        $boot = ''
        if ($config -match '(?im)^\s*BOOT2\s*=\s*cdrom0:\\+([^;\s]+)') { $boot = $Matches[1].ToUpperInvariant() }
        if ($boot -ne $BootName) {
            $found = if ($boot) { $boot } else { 'another disc' }
            throw [WrongDisc]::new("This disc is $found. Select your Mega Man X7 (USA) disc, $Serial.")
        }
        $modified = "The game program on this disc differs from the USA retail disc ($Serial) and from every mod setup knows. Use an image made from your own disc: Mega Man X7 (USA) or Mega Man X7 N's Edition 1.5.2."
        if (!$files.ContainsKey($BootName) -or $files[$BootName][1] -ne $BootSize) { throw [WrongDisc]::new($modified) }
        $program = Read-Bytes $stream ([long]$files[$BootName][0] * 2048) $BootSize
        $sha = [Security.Cryptography.SHA256]::Create()
        try { $digest = -join ($sha.ComputeHash($program) | ForEach-Object { $_.ToString('x2') }) } finally { $sha.Dispose() }
        if ($digest -eq $BootSha256) { $edition = @('retail', 'Mega Man X7 (USA)') }
        elseif ($Editions.ContainsKey($digest)) { $edition = $Editions[$digest] }
        else { throw [WrongDisc]::new($modified) }
        if ($stream.Length -ne $DiscSize) {
            Say "Note: this image is $($stream.Length) bytes; the known good copy of the disc is $DiscSize. The game program matches, so setup goes on."
        }
        , $edition
    } finally { $stream.Dispose() }
}

Add-Type -Namespace MegaManX7 -Name Native -MemberDefinition @'
[DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
public static extern bool CreateHardLink(string newFile, string existingFile, IntPtr security);
'@

# The game reads its data from the image while it runs, so the installation keeps one: a hard link (no extra space, and it
# stays when the player's own file is moved or deleted), or a copy when the image is on another drive.
function Set-DiscImage([string]$from, [string]$to) {
    if ([IO.Path]::GetFullPath($from) -eq [IO.Path]::GetFullPath($to)) { return }
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($to))
    $pending = "$to.part"
    if ([IO.File]::Exists($pending)) { [IO.File]::Delete($pending) }
    if (![MegaManX7.Native]::CreateHardLink($pending, $from, [IntPtr]::Zero)) {
        $needed = ([IO.FileInfo]$from).Length
        $drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot([IO.Path]::GetFullPath($to)))
        if ($drive.AvailableFreeSpace -lt $needed + 3GB) {
            throw ("Not enough free space on {0} to keep a copy of the disc image: {1:N1} GB free, about {2:N1} GB needed. Free some space, or put the image on the same drive as the game folder." -f $drive.Name, ($drive.AvailableFreeSpace / 1GB), (($needed + 3GB) / 1GB))
        }
        Say 'Copying the disc image into the game folder (it is on another drive)'
        [IO.File]::Copy($from, $pending, $true)
    }
    if ([IO.File]::Exists($to)) { [IO.File]::Delete($to) }
    [IO.File]::Move($pending, $to)
}

function Copy-Tree([string]$from, [string]$to) {
    $from = [IO.Path]::GetFullPath($from).TrimEnd('\')
    foreach ($file in [IO.Directory]::EnumerateFiles($from, '*', 'AllDirectories')) {
        $target = Join-Path $to $file.Substring($from.Length + 1)
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target))
        [IO.File]::Copy($file, $target, $true)
    }
}

function Get-TextDigest([string[]]$files) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $all = New-Object IO.MemoryStream
        foreach ($file in $files) { $bytes = [IO.File]::ReadAllBytes($file); $all.Write($bytes, 0, $bytes.Length) }
        return (-join ($sha.ComputeHash($all.ToArray()) | ForEach-Object { $_.ToString('x2') })).Substring(0, 16)
    } finally { $sha.Dispose() }
}

$result = 1
$locks = @()
try {
    if (![Environment]::Is64BitOperatingSystem -or $env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { throw 'The build needs an x64 Windows PC.' }
    if ([Environment]::OSVersion.Version.Major -lt 10) { throw 'The build needs Windows 10 or newer.' }
    if (!$Image -and !$Reuse) { throw 'Give the disc image (-Image) or an installation to build from (-Reuse).' }
    if ($Patch) {
        $Patch = [IO.Path]::GetFullPath($Patch)
        if (![IO.File]::Exists($Patch)) { throw "The patch is not there: $Patch" }
        $head = New-Object byte[] 4
        $file = [IO.File]::OpenRead($Patch)
        try { [void]$file.Read($head, 0, 4) } finally { $file.Dispose() }
        if (($head -join ',') -ne '214,195,196,0') { throw [WrongDisc]::new("This file is not an xdelta patch. Select the mod's .xdelta file, or a disc image.") }
    }

    $source = Split-Path -Parent $PSScriptRoot
    $translator = Join-Path $source 'ps2-native-recomp'
    if (![IO.Directory]::Exists($translator)) { $translator = Join-Path $source 'src\ps2-native-recomp' }
    if (![IO.File]::Exists((Join-Path $translator 'scripts\port.sh'))) { throw 'The launcher files are incomplete. Run the launcher again to restore them.' }
    $root = [IO.Path]::GetFullPath($BuildRoot)
    $region = Join-Path $root $Serial
    $gameFolder = Join-Path $region "games\$Game"
    $disc = Join-Path $gameFolder 'disc.iso'
    $marker = Join-Path $region 'ready'
    $stampFile = Join-Path $region 'verified-input.txt'

    Step 0.02 "Checking the disc image ($Serial)"
    $stamp = ''
    if ($Image) {
        $Image = [IO.Path]::GetFullPath($Image)
        if (![IO.File]::Exists($Image)) { throw "The disc image is not there: $Image" }
        $info = [IO.FileInfo]$Image
        $stamp = "$Image|$($info.Length)|$($info.LastWriteTimeUtc.Ticks)"
        if ($Patch) { $patchInfo = [IO.FileInfo]$Patch; $stamp += "|$Patch|$($patchInfo.Length)|$($patchInfo.LastWriteTimeUtc.Ticks)" }
        $same = [IO.File]::Exists($stampFile) -and [IO.File]::ReadAllText($stampFile) -eq $stamp
        if ($Built -and $same -and [IO.File]::Exists($marker)) { Step 1 'Already built'; exit 0 }
        $base = $Image
    } else {
        $base = Join-Path ([IO.Path]::GetFullPath($Reuse)) "games\$Game\disc.iso"
        if (![IO.File]::Exists($base)) { throw 'That installation no longer has its disc image. Select your disc image again.' }
    }
    $edition = Test-Disc $base
    if ($Patch -and $edition[0] -ne 'retail') {
        throw [WrongDisc]::new("A patch goes on the unmodified USA retail disc, and this image is already a mod's. Select the image made from your own $Serial disc.")
    }
    Say "Identified $Serial, $($edition[1])"

    [void][IO.Directory]::CreateDirectory($region)
    $locks += [IO.File]::Open((Join-Path $region 'build.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
    if ([IO.File]::Exists($marker)) { [IO.File]::Delete($marker) }
    $drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($region))
    $needed = if ($Patch) { 1GB + ([IO.FileInfo]$base).Length } else { 1GB }   # a patched disc is a new file in the installation
    if ($drive.AvailableFreeSpace -lt $needed) {
        throw ("Not enough free space on {0}: {1:N1} GB free, about {2:N1} GB needed for the game's build." -f $drive.Name, ($drive.AvailableFreeSpace / 1GB), ($needed / 1GB))
    }

    Step 0.03 'Preparing the game folder'
    Copy-Tree $translator $region
    if ($Patch) { }   # the patched disc is written there once Python is fetched, below
    elseif ($Image) { Set-DiscImage $Image $disc }
    else {
        $earlier = Join-Path ([IO.Path]::GetFullPath($Reuse)) "games\$Game"
        Set-DiscImage (Join-Path $earlier 'disc.iso') $disc
        # Vector programs recorded while the earlier build was played are compiled into this one.
        foreach ($unit in 'vu1', 'vu0') {
            $recorded = Join-Path $earlier $unit
            if ([IO.Directory]::Exists($recorded) -and [IO.Path]::GetFullPath($earlier) -ne [IO.Path]::GetFullPath($gameFolder)) {
                Copy-Tree $recorded (Join-Path $gameFolder $unit)
            }
        }
    }

    $cache = $env:MMX7_TOOL_CACHE
    if (!$cache) { $cache = Join-Path $env:LOCALAPPDATA 'Mega Man X7 Recomp\Tools' }
    $cache = [IO.Path]::GetFullPath($cache)
    $portable = Join-Path $cache 'portable'
    [void][IO.Directory]::CreateDirectory($cache)
    # Files saved by hand, for a PC without internet: the tool and library downloads under their own names.
    $downloads = Join-Path $region 'downloads'
    if ($env:MMX7_TOOL_ARCHIVES) {
        [void][IO.Directory]::CreateDirectory($downloads)
        foreach ($file in [IO.Directory]::EnumerateFiles([IO.Path]::GetFullPath($env:MMX7_TOOL_ARCHIVES))) {
            [IO.File]::Copy($file, (Join-Path $downloads ([IO.Path]::GetFileName($file))), $true)
        }
    }

    Step 0.04 'Fetching the build tools (compiler, CMake, Ninja, Python, Git shell)'
    $toolsLock = $null
    for ($i = 0; !$toolsLock; $i++) {
        try { $toolsLock = [IO.File]::Open((Join-Path $cache 'tools.lock'), 'OpenOrCreate', 'ReadWrite', 'None') }
        catch [IO.IOException] {
            if ($i -eq 0) { Say 'Another setup is fetching the build tools. Waiting for it.' }
            Start-Sleep -Seconds 2
        }
    }
    $locks += $toolsLock
    $shell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    & $shell -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File (Join-Path $region 'scripts\portable.ps1') -Dir $portable
    if ($LASTEXITCODE -ne 0) { throw 'The build tools could not be fetched or unpacked: the lines above say why. After a failed download, check the internet connection and run setup again; it continues where it stopped.' }

    # The graphics and window libraries are fetched once and kept beside the tools for later builds.
    $libraries = Join-Path $cache ('libraries-' + (Get-TextDigest @('fetch_wgpu.sh', 'fetch_sdl2.sh', 'fetch_dxc.sh' | ForEach-Object { Join-Path $region "scripts\$_" })))
    $thirdParty = Join-Path $region 'third_party'
    if ([IO.Directory]::Exists($libraries) -and ![IO.Directory]::Exists($thirdParty)) { Copy-Tree $libraries $thirdParty }
    $toolsLock.Dispose()

    # Only the portable tools and Windows itself are on the PATH from here on (env.ps1 also clears compiler and Python
    # variables of the player's own setup, so they cannot change the build).
    & { . (Join-Path $portable 'env.ps1') -Quiet -Keep 'PS2_JOBS' }
    if ($Patch) {
        Step 0.15 "Applying the patch to your disc"
        [void][IO.Directory]::CreateDirectory($gameFolder)
        # Its reasons come on stderr; under 'Stop', Windows PowerShell would end at the first such line.
        $ErrorActionPreference = 'Continue'
        $applied = & (Join-Path $portable 'python\python.exe') -I (Join-Path $PSScriptRoot 'check_disc.py') --patch $base $Patch $disc 2>&1 | ForEach-Object { "$_" }
        $code = $LASTEXITCODE
        $ErrorActionPreference = 'Stop'
        $applied | Where-Object { $_ -notmatch '^edition ' } | ForEach-Object { Say $_ }
        if ($code -eq 3) { throw [WrongDisc]::new((($applied | Where-Object { $_ -notmatch '^edition ' }) -join ' ')) }
        if ($code -ne 0) { throw 'The patch could not be applied: the lines above say why.' }
        $edition = Test-Disc $disc
    }
    $bash = Join-Path $portable 'mingit\usr\bin\bash.exe'
    $options = @()
    if (@(Get-ChildItem -LiteralPath (Join-Path $gameFolder 'vu1') -Filter '*.bin' -ErrorAction SilentlyContinue).Count -gt 0) { $options += '--no-explore' }
    & $bash (Join-Path $PSScriptRoot 'build_game.sh').Replace('\', '/') $region.Replace('\', '/') @options
    if ($LASTEXITCODE -ne 0) { throw 'The build stopped. The lines above say where.' }

    foreach ($needed in "build\native-$Game\ps2run.exe", "build\native-$Game\SDL2.dll", "games\$Game\disc.iso") {
        if (![IO.File]::Exists((Join-Path $region $needed))) { throw "The build ended without $needed." }
    }
    if (![IO.Directory]::Exists($libraries) -and [IO.Directory]::Exists($thirdParty)) {
        $pending = "$libraries.$PID.tmp"
        try { Copy-Tree $thirdParty $pending; [IO.Directory]::Move($pending, $libraries) }
        catch { if ([IO.Directory]::Exists($pending)) { Remove-Item -LiteralPath $pending -Recurse -Force } }
    }
    if ([IO.Directory]::Exists($downloads)) { Remove-Item -LiteralPath $downloads -Recurse -Force }

    [IO.File]::WriteAllText("$marker.tmp", "$Serial`n$($edition[0])`n")
    # A build from a kept disc (a rebuild, or a patch on it) leaves no stamp, so choosing the image of an earlier build
    # again builds it again instead of finding it built.
    if ($stamp) { [IO.File]::WriteAllText($stampFile, $stamp) } elseif ([IO.File]::Exists($stampFile)) { [IO.File]::Delete($stampFile) }
    [IO.File]::Move("$marker.tmp", $marker)
    Step 1 'Ready to play'
    $result = 0
} catch {
    $reason = $_.Exception.Message
    if ($_.Exception -is [WrongDisc] -or $_.Exception.InnerException -is [WrongDisc]) {
        if ($_.Exception.InnerException -is [WrongDisc]) { $reason = $_.Exception.InnerException.Message }
        if ($Managed) { Say "wrong-input game $reason" }
    }
    Say "Windows setup: $reason"
    $result = 1
} finally {
    foreach ($lock in $locks) { try { $lock.Dispose() } catch {} }
}
exit $result
