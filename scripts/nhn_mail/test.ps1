$ErrorActionPreference = 'Stop'
$work = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ("nhn-test-" + [guid]::NewGuid()))
try {
    $dist = Join-Path $work.FullName 'dist'
    & "$PSScriptRoot/build.ps1" -OutDir $dist
    if ($LASTEXITCODE -ne 0) { throw 'Offline build failed' }
    $jdk = if ($env:JAVA_HOME) { $env:JAVA_HOME } else { "$env:ProgramFiles/Java/jdk-17" }
    & "$jdk/bin/javac.exe" --release 17 -proc:none -encoding UTF-8 -cp "$dist/*" -d $work.FullName "$PSScriptRoot/test/OfflineTest.java"
    if ($LASTEXITCODE -ne 0) { throw 'Test compilation failed' }
    $separator = [IO.Path]::PathSeparator
    $jars = (Get-ChildItem -LiteralPath $dist -Filter "*.jar").FullName -join $separator
    & "$jdk/bin/java.exe" -cp "$($work.FullName)$separator$dist/*" OfflineTest "$jars"
    if ($LASTEXITCODE -ne 0) { throw 'Offline tests failed' }
}
finally {
    if ($work.Parent.FullName -eq ([IO.DirectoryInfo][IO.Path]::GetTempPath()).FullName.TrimEnd([IO.Path]::DirectorySeparatorChar) -and
        $work.Name -match '^nhn-test-[a-f0-9-]{36}$') {
        Remove-Item -LiteralPath $work.FullName -Recurse -Force
    }
}
