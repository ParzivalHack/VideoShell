Import-Module PSReadLine -ErrorAction Stop
$script:vsPrompt = $function:prompt
$script:vsRead = $function:PSConsoleHostReadLine
function global:prompt {
    $ok = $?
    $s = [int](!$ok)
    [Console]::Write("$([char]27)]133;VS;@KEY@;D;$s$([char]7)")
    [Console]::Write("$([char]27)]133;VS;@KEY@;A$([char]7)")
    $text = & $script:vsPrompt
    return "$text$([char]27)]133;VS;@KEY@;B$([char]7)"
}
function global:PSConsoleHostReadLine {
    $line = & $script:vsRead
    if ($null -ne $line) {
        $b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($line))
        [Console]::Write("$([char]27)]133;VS;@KEY@;C;$b64$([char]7)")
        # Submit the shell's own exit statement before alias/function lookup.
        # Only a complete stop command may end this child PowerShell session.
        if ($line -match '^\s*videoshell(?:\.exe)?\s+stop\s*;?\s*$') {
            return 'exit 0'
        }
    }
    return $line
}
function global:videoshell {
    if ($args.Count -eq 1 -and $args[0] -eq 'stop') {
        $host.SetShouldExit(0)
        return
    }
    & videoshell.exe @args
}

