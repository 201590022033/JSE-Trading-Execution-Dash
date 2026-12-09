$ErrorActionPreference = 'Stop'
if (-not $env:LOCALAPPDATA) {
    throw 'User-local application data directory is unavailable.'
}

$controlDirectory = Join-Path $env:LOCALAPPDATA 'JSE-Dashboard-Control'
$directoryCreated = $false
if (-not (Test-Path -LiteralPath $controlDirectory -PathType Container)) {
    New-Item -ItemType Directory -Path $controlDirectory -Force | Out-Null
    $directoryCreated = $true
}

$owner = [Security.Principal.WindowsIdentity]::GetCurrent().User
$system = New-Object Security.Principal.SecurityIdentifier('S-1-5-18')
$administrators = New-Object Security.Principal.SecurityIdentifier('S-1-5-32-544')
$allowedSids = @($owner.Value, $system.Value, $administrators.Value)
if ($directoryCreated) {
    $directoryAcl = New-Object Security.AccessControl.DirectorySecurity
    $directoryAcl.SetAccessRuleProtection($true, $false)
    $directoryAcl.SetOwner($owner)
    foreach ($identity in @($owner, $system, $administrators)) {
        $rule = New-Object Security.AccessControl.FileSystemAccessRule(
            $identity,
            [Security.AccessControl.FileSystemRights]::FullControl,
            [Security.AccessControl.InheritanceFlags]'ContainerInherit, ObjectInherit',
            [Security.AccessControl.PropagationFlags]::None,
            [Security.AccessControl.AccessControlType]::Allow)
        $directoryAcl.AddAccessRule($rule)
    }
    Set-Acl -LiteralPath $controlDirectory -AclObject $directoryAcl
} else {
    $directoryAcl = Get-Acl -LiteralPath $controlDirectory
    $unapprovedDirectoryAccess = @($directoryAcl.Access | Where-Object {
        $_.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value -notin $allowedSids
    })
    if (-not $directoryAcl.AreAccessRulesProtected -or $unapprovedDirectoryAccess.Count -gt 0) {
        throw 'Dashboard control directory is not restricted to approved principals.'
    }
}

$tokenPath = Join-Path $controlDirectory 'dashboard-control.token'
if (-not (Test-Path -LiteralPath $tokenPath -PathType Leaf)) {
    $bytes = New-Object byte[] 32
    $generator = [Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $generator.GetBytes($bytes)
    } finally {
        $generator.Dispose()
    }
    $token = [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
    $temporaryPath = Join-Path $controlDirectory ([Guid]::NewGuid().ToString('N') + '.tmp')
    try {
        [IO.File]::WriteAllText($temporaryPath, $token, [Text.Encoding]::ASCII)
        $fileAcl = New-Object Security.AccessControl.FileSecurity
        $fileAcl.SetAccessRuleProtection($true, $false)
        $fileAcl.SetOwner($owner)
        foreach ($identity in @($owner, $system, $administrators)) {
            $rule = New-Object Security.AccessControl.FileSystemAccessRule(
                $identity,
                [Security.AccessControl.FileSystemRights]::FullControl,
                [Security.AccessControl.AccessControlType]::Allow)
            $fileAcl.AddAccessRule($rule)
        }
        Set-Acl -LiteralPath $temporaryPath -AclObject $fileAcl
        Move-Item -LiteralPath $temporaryPath -Destination $tokenPath
    } finally {
        Remove-Item -LiteralPath $temporaryPath -Force -ErrorAction SilentlyContinue
    }
}

$token = (Get-Content -LiteralPath $tokenPath -Raw).Trim()
$tokenAcl = Get-Acl -LiteralPath $tokenPath
if (-not $tokenAcl.AreAccessRulesProtected -or
    @($tokenAcl.Access | Where-Object {
        $_.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value -notin $allowedSids
    }).Count -gt 0 -or $token.Length -lt 32) {
    throw 'Dashboard control token is invalid or not access protected.'
}
$token
