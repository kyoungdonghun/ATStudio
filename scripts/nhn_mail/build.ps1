param([Parameter(Mandatory)][string]$OutDir,
      [string]$Cache = "$HOME/.gradle/caches/modules-2/files-2.1/com.fasterxml.jackson.core")
$ErrorActionPreference = 'Stop'
$jdk = if ($env:JAVA_HOME) { $env:JAVA_HOME } else { "$env:ProgramFiles/Java/jdk-17" }
$javac = Join-Path $jdk 'bin/javac.exe'
$jar = Join-Path $jdk 'bin/jar.exe'
if ((& $javac -version) -notmatch '^javac 17\.') { throw 'JDK 17 required' }
$deps = @{
    'jackson-annotations-2.21.jar' = '53CA085F4A150F703F49E1AABD935BD03B43E1EA3D55D135438292AF22CEF56B'
    'jackson-core-2.21.5.jar' = 'B64B5874162B503A0E58A8F7758266E8DD9F91BF49E3A59AE0B5F47589A231B7'
    'jackson-databind-2.21.5.jar' = '507418C0FAFD38B2B2CFB704521630DA613A8E4CC8381195A6F418017883E2C0'
}
if ((Test-Path -LiteralPath $OutDir) -and (Get-ChildItem -LiteralPath $OutDir -Force)) { throw 'Use an empty output directory' }
$dir = (New-Item -ItemType Directory -Force -Path $OutDir).FullName
foreach ($name in $deps.Keys) {
    $match = Get-ChildItem -LiteralPath $Cache -Filter $name -Recurse -File |
        Where-Object { (Get-FileHash -LiteralPath $_.FullName).Hash -eq $deps[$name] } |
        Select-Object -First 1
    if (!$match) { throw "Missing pinned dependency $name" }
    Copy-Item -LiteralPath $match.FullName -Destination $dir
}
$classes = (New-Item -ItemType Directory -Path "$dir/classes").FullName
& $javac --release 17 -proc:none -encoding UTF-8 -cp "$dir/*" -d $classes "$PSScriptRoot/Main.java" "$PSScriptRoot/Policy.java" "$PSScriptRoot/NhnClient.java"
if ($LASTEXITCODE) { throw 'Compilation failed' }
& $jar --create --file "$dir/nhn-mail.jar" --date=2026-12-22T00:00:00Z --main-class Main -C $classes .
if ($LASTEXITCODE) { throw 'Packaging failed' }
