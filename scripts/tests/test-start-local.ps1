# Run on Windows PowerShell 5.1 without WSL, Docker, Python or an API key.
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSVersion.Major -ne 5) { throw 'Expected Windows PowerShell 5.1' }

$originalLocation = Get-Location
$originalPath = $env:PATH
$originalDistro = $env:PPAASS_WSL_DISTRO
$temp = Join-Path ([System.IO.Path]::GetTempPath()) ('ppaass launcher ' + [guid]::NewGuid())
$repo = Join-Path $temp 'repo with spaces'
$bin = Join-Path $temp 'bin'
$fixtureScripts = Join-Path $repo 'scripts'
New-Item -ItemType Directory -Path $bin, $fixtureScripts -Force | Out-Null
$launcher = Join-Path $fixtureScripts 'start-local.ps1'
Copy-Item (Join-Path $PSScriptRoot '../start-local.ps1') $launcher

# Compile a real Windows executable that records the arguments received from
# native PowerShell command-line serialization. It never invokes the real WSL.
$stub = Join-Path $bin 'wsl.exe'
$source = @'
using System;
using System.IO;
using System.Linq;
using System.Text;
public static class WslStub {
    public static int Main(string[] args) {
        bool docker = Path.GetFileName(
            System.Reflection.Assembly.GetExecutingAssembly().Location)
            .Equals("docker.exe", StringComparison.OrdinalIgnoreCase);
        string log = Environment.GetEnvironmentVariable(
            docker ? "PPAASS_TEST_DOCKER_LOG" : "PPAASS_TEST_WSL_LOG");
        File.AppendAllText(log, String.Join("|", args.Select(a =>
            Convert.ToBase64String(Encoding.UTF8.GetBytes(a)))) + Environment.NewLine);
        if (docker) {
            return Environment.GetEnvironmentVariable("PPAASS_TEST_DOCKER_READY") == "true"
                ? 0 : 1;
        }
        string fail = Environment.GetEnvironmentVariable("PPAASS_TEST_WSL_FAIL");
        return args.Contains(fail) && !String.IsNullOrEmpty(fail) ? 7 : 0;
    }
}
'@
function Assert-Equal($Actual, $Expected, [string] $Label) {
    if ($Actual -cne $Expected) {
        throw "$Label expected [$Expected], got [$Actual]"
    }
}
function Assert-Args([string] $Line, [string[]] $Expected) {
    $actual = @($Line.Split('|') | ForEach-Object {
        [System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($_))
    })
    Assert-Equal $actual.Count $Expected.Count 'argument count'
    for ($i = 0; $i -lt $Expected.Count; $i++) {
        Assert-Equal $actual[$i] $Expected[$i] "argument $i"
    }
}

# Stub the first post-Compose operation to stop before starting any services.
function Test-NetConnection {
    throw 'TEST_REACHED_POSTGRES_CHECK'
}
function Invoke-Case([string] $Name, [string] $Distro, [string] $Fail,
                     [bool] $WindowsDocker, [string] $ExpectedError, [int] $WslCount, [string] $Trial = 'Default') {
    $env:PPAASS_TEST_DOCKER_READY = if ($WindowsDocker) { 'true' } else { 'false' }
    $env:PPAASS_TEST_DOCKER_LOG = Join-Path $temp ($Name + '.docker.log')
    $env:PPAASS_WSL_DISTRO = $Distro
    $env:PPAASS_TEST_WSL_FAIL = $Fail
    $env:PPAASS_TEST_WSL_LOG = Join-Path $temp ($Name + '.log')
    $message = ''
    try { & $launcher -OwnerTrial $Trial } catch { $message = $_.Exception.Message }
    if ($message -notlike $ExpectedError) {
        throw "$Name failed: expected [$ExpectedError], got [$message]"
    }
    $lines = @()
    if (Test-Path $env:PPAASS_TEST_WSL_LOG) {
        $lines = @(Get-Content $env:PPAASS_TEST_WSL_LOG)
    }
    Assert-Equal $lines.Count $WslCount "$Name WSL invocation count"
    $prefix = @()
    if ($Distro) { $prefix += @('-d', $Distro) }
    $prefix += @('--cd', $repo, '--exec', 'docker')
    if ($WslCount -ge 1) {
        Assert-Args $lines[0] ($prefix + @('info', '--format', '{{.ServerVersion}}'))
    }
    if ($WslCount -ge 2) {
        Assert-Args $lines[1] ($prefix + @('compose', 'up', '-d', '--wait', 'postgres'))
    }
    $dockerCalls = @(Get-Content $env:PPAASS_TEST_DOCKER_LOG)
    Assert-Args $dockerCalls[0] @('info', '--format', '{{.ServerVersion}}')
    if ($WindowsDocker) {
        Assert-Equal $dockerCalls.Count 2 "$Name Windows Docker count"
        Assert-Args $dockerCalls[1] @('compose', 'up', '-d', '--wait', 'postgres')
    } else {
        Assert-Equal $dockerCalls.Count 1 "$Name no Windows Compose"
    }
    Assert-Equal $env:PPAASS_AI_AUTOMATED_TEST 'false' "$Name manual mode"
    Write-Host "PASS: $Name"
}

try {
    Add-Type -TypeDefinition $source -OutputAssembly $stub -OutputType ConsoleApplication
    $dockerStub = Join-Path $bin 'docker.exe'
    Copy-Item $stub $dockerStub
    $env:PATH = "$bin;$originalPath"
    Assert-Equal (Get-Command wsl.exe -CommandType Application | Select-Object -First 1).Source $stub 'native WSL stub location'
    Assert-Equal (Get-Command docker | Select-Object -First 1).Source $dockerStub 'native Docker stub location'
    Invoke-Case 'default-distro' '' '' $false 'TEST_REACHED_POSTGRES_CHECK' 2
    Invoke-Case 'selected-distro' 'Example Distro' '' $false 'TEST_REACHED_POSTGRES_CHECK' 2
    Invoke-Case 'probe-failure' '' 'info' $false 'WSL Docker probe failed (exit 7).*' 1
    Invoke-Case 'compose-failure' '' 'compose' $false 'WSL Docker Compose failed (exit 7).*' 2
    Invoke-Case 'windows-docker' '' '' $true 'TEST_REACHED_POSTGRES_CHECK' 0
    $env:PPAASS_AI_MODE = 'live'
    $env:PPAASS_AI_LIVE_AUTHORIZED = 'true'
    $env:PPAASS_OPENAI_API_KEY = 'test-key'
    Invoke-Case 'owner-live' '' '' $true 'TEST_REACHED_POSTGRES_CHECK' 0 Live
    Assert-Equal $env:PPAASS_LOCAL_PROJECT_ID 'owner-v1-live' 'live project'
    Assert-Equal $env:PPAASS_AI_MODE 'live' 'live mode'
    Assert-Equal $env:PPAASS_OPENAI_API_KEY 'test-key' 'live configuration preserved'
    Invoke-Case 'owner-mock' '' '' $true 'TEST_REACHED_POSTGRES_CHECK' 0 Mock
    Assert-Equal $env:PPAASS_LOCAL_PROJECT_ID 'owner-v4-mock' 'mock project'
    Assert-Equal $env:PPAASS_AI_MODE 'mock' 'mock mode'
    Assert-Equal $env:PPAASS_AI_LIVE_AUTHORIZED 'false' 'mock authorization'
    Assert-Equal $env:PPAASS_OPENAI_API_KEY 'disabled-for-owner-mock' 'mock key masked'
    Write-Host 'PASS: 7 launcher regression cases'
} finally {
    Set-Location $originalLocation
    $env:PATH = $originalPath
    $env:PPAASS_WSL_DISTRO = $originalDistro
    Remove-Item Env:PPAASS_TEST_WSL_LOG, Env:PPAASS_TEST_WSL_FAIL, Env:PPAASS_TEST_DOCKER_LOG, Env:PPAASS_TEST_DOCKER_READY -ErrorAction SilentlyContinue
    Remove-Item -Recurse -Force $temp
}
