@echo off
setlocal EnableExtensions DisableDelayedExpansion

rem Creates <destination>\<project-name>\ as a clean copy of template\, records the
rem template version it came from in <project-name>\.template-version.json, initializes an
rem independent local Git repository (no remote) when git is installed, and offers to open
rem the new project in VS Code.
rem Built-in Windows tools (cmd, PowerShell, robocopy) plus optional git on PATH.

set "NP_SELF=%~f0"
set "NP_ROOT=%~dp0"
set "NP_ROOT=%NP_ROOT:~0,-1%"
set "NP_SOURCE=%NP_ROOT%\template"

echo.
echo New project from the team agent template
echo ========================================
echo.

if not exist "%NP_SOURCE%\.github\copilot-instructions.md" goto :err_no_template
where powershell.exe >nul 2>&1
if errorlevel 1 goto :err_no_powershell
where robocopy.exe >nul 2>&1
if errorlevel 1 goto :err_no_robocopy

powershell.exe -NoProfile -STA -Command "$lines = [IO.File]::ReadAllLines($env:NP_SELF, [Text.Encoding]::UTF8); $idx = [Array]::IndexOf($lines, '#__POWERSHELL_START__'); if ($idx -lt 0) { Write-Output 'ERROR: Internal script marker not found.'; exit 1 }; $code = ($lines[($idx + 1)..($lines.Length - 1)] -join [Environment]::NewLine); & ([ScriptBlock]::Create($code))"
set "NP_EXIT=%errorlevel%"
echo.
pause
exit /b %NP_EXIT%

:err_no_template
echo ERROR: "%NP_SOURCE%" is missing or incomplete. Run this script from the root of the
echo template repository, next to the template folder.
goto :fail

:err_no_powershell
echo ERROR: Windows PowerShell (powershell.exe) was not found on PATH.
goto :fail

:err_no_robocopy
echo ERROR: robocopy.exe was not found on PATH.
goto :fail

:fail
echo.
pause
exit /b 1

#__POWERSHELL_START__
$ErrorActionPreference = 'Stop'

function Show-ManualVsCode {
    param([string]$TargetPath)
    Write-Output ''
    Write-Output 'To open your project manually in VS Code:'
    Write-Output '  1. Open VS Code.'
    Write-Output '  2. Click File > Open Folder...'
    Write-Output '  3. Select this exact folder:'
    Write-Output ('       "' + $TargetPath + '"')
    Write-Output '     (Open the project folder itself, not the template folder.)'
    Write-Output '  4. Put your task documents in input\ and open Copilot Chat (Ctrl+Alt+I): use the'
    Write-Output '     default agent for simple tasks, or pick Orchestrator for complex tasks.'
    Write-Output '  5. When the work is done, run /summarize-knowledge to share what you learned.'
}

function Initialize-LocalProjectGit {
    param(
        [string]$TargetPath,
        [string]$TemplateVersion
    )
    $gitCmd = Get-Command git -All -CommandType Application -ErrorAction SilentlyContinue |
        Where-Object { @('.exe', '.cmd', '.bat', '.com') -contains [IO.Path]::GetExtension($_.Source).ToLowerInvariant() } |
        Select-Object -First 1

    if ($null -eq $gitCmd) {
        Write-Output 'Git was not found on PATH; skipping local Git repository initialization.'
        Write-Output 'Your project is ready to use normally without Git.'
        return
    }

    $prevEap = $ErrorActionPreference
    $hadGitDir = Test-Path Env:GIT_DIR
    $prevGitDir = $env:GIT_DIR
    $hadGitWorkTree = Test-Path Env:GIT_WORK_TREE
    $prevGitWorkTree = $env:GIT_WORK_TREE
    $hadGitCeiling = Test-Path Env:GIT_CEILING_DIRECTORIES
    $prevGitCeiling = $env:GIT_CEILING_DIRECTORIES

    try {
        $ErrorActionPreference = 'Continue'
        Remove-Item Env:GIT_DIR, Env:GIT_WORK_TREE -ErrorAction SilentlyContinue
        $parentDir = [IO.Path]::GetDirectoryName($TargetPath.TrimEnd('\'))
        if ($parentDir) {
            $env:GIT_CEILING_DIRECTORIES = $parentDir
        } else {
            Remove-Item Env:GIT_CEILING_DIRECTORIES -ErrorAction SilentlyContinue
        }

        $gitExe = $gitCmd.Source
        & $gitExe -C $TargetPath init 2>$null | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Output 'Warning: could not initialize a local Git repository (git init failed). Skipping Git.'
            Write-Output 'Your project is still ready to use normally without Git.'
            return
        }

        # Configure repo-local fallback identity inside this project's .git\config only when
        # user.name or user.email is unset globally/locally, so beginners do not hit commit errors.
        $setFallback = @()
        $existingName = (& $gitExe -C $TargetPath config user.name 2>$null)
        if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace((($existingName -join '').Trim()))) {
            & $gitExe -C $TargetPath config --local user.name 'Project User' 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) {
                $setFallback += 'user.name'
            }
        }
        $existingEmail = (& $gitExe -C $TargetPath config user.email 2>$null)
        if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace((($existingEmail -join '').Trim()))) {
            & $gitExe -C $TargetPath config --local user.email 'project-user@local.invalid' 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) {
                $setFallback += 'user.email'
            }
        }

        & $gitExe -C $TargetPath add -A 2>$null | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Output 'Warning: local Git repository initialized, but staging initial files failed. Skipping initial commit.'
            return
        }

        $commitMsg = if ($TemplateVersion -and $TemplateVersion -ne 'unknown') {
            'chore: initialize project from template v' + $TemplateVersion
        } else {
            'chore: initialize project from template'
        }
        & $gitExe -C $TargetPath commit -m $commitMsg 2>$null | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Output 'Warning: local Git repository initialized, but the initial baseline commit could not be created.'
            Write-Output 'Your project is still ready to use normally.'
            return
        }

        $shortHash = (& $gitExe -C $TargetPath rev-parse --short HEAD 2>$null)
        $hashLabel = if ($LASTEXITCODE -eq 0 -and -not [string]::IsNullOrWhiteSpace((($shortHash -join '').Trim()))) {
            (($shortHash -join '').Trim())
        } else {
            'HEAD'
        }
        Write-Output ('Initialized independent local Git repository (no GitHub remote), baseline commit ' + $hashLabel + '.')
        if ($setFallback.Count -gt 0) {
            Write-Output ('Configured repo-local fallback Git identity (' + ($setFallback -join ', ') + ') in this project''s .git\config.')
        }
    } catch {
        Write-Output ('Warning: skipping local Git initialization (' + $_.Exception.Message + '). Your project is still ready to use.')
    } finally {
        $ErrorActionPreference = $prevEap
        if ($hadGitDir) { $env:GIT_DIR = $prevGitDir } else { Remove-Item Env:GIT_DIR -ErrorAction SilentlyContinue }
        if ($hadGitWorkTree) { $env:GIT_WORK_TREE = $prevGitWorkTree } else { Remove-Item Env:GIT_WORK_TREE -ErrorAction SilentlyContinue }
        if ($hadGitCeiling) { $env:GIT_CEILING_DIRECTORIES = $prevGitCeiling } else { Remove-Item Env:GIT_CEILING_DIRECTORIES -ErrorAction SilentlyContinue }
    }
}

function Invoke-VsCodeLaunch {
    param(
        [string]$CodePath,
        [string]$TargetPath
    )
    $ext = [IO.Path]::GetExtension($CodePath).ToLowerInvariant()
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.UseShellExecute = $false
    if ($ext -eq '.cmd' -or $ext -eq '.bat') {
        # Pass both paths via environment variables so cmd.exe expands them once
        # without re-expanding literal %VAR% substrings or mangling special/non-ASCII paths.
        $comSpec = if ($env:ComSpec) { $env:ComSpec } else { 'cmd.exe' }
        $psi.FileName = $comSpec
        $psi.Arguments = '/d /c ""%NP_CODE_BIN%" "%NP_VSCODE_TARGET%""'
        $psi.EnvironmentVariables['NP_CODE_BIN'] = $CodePath
        $psi.EnvironmentVariables['NP_VSCODE_TARGET'] = $TargetPath
    } else {
        $psi.FileName = $CodePath
        $psi.Arguments = '"' + $TargetPath + '"'
    }
    $proc = [System.Diagnostics.Process]::Start($psi)
    $proc.WaitForExit()
    return $proc.ExitCode
}

try {
    $root = [string]$env:NP_ROOT
    if ($root -match '^[A-Za-z]:$') {
        $root = $root + '\'
    }
    $rootFull = [IO.Path]::GetFullPath($root)
    $source = [IO.Path]::Combine($rootFull, 'template')
    $srcFull = [IO.Path]::GetFullPath($source).TrimEnd('\')
    $changelog = [IO.Path]::Combine($rootFull, 'CHANGELOG.md')
    $devNames = @(
        'CON', 'PRN', 'AUX', 'NUL',
        'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
        'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
    )

    $name = $null
    $target = $null
    $formsReady = $false

    :ask_name while ($true) {
        Write-Output 'Project name rules: letters, digits, hyphen and underscore only, starting with a'
        Write-Output 'letter or digit, at most 64 characters. It must not be "template".'
        [Console]::Write('Project name: ')
        $rawName = [Console]::ReadLine()
        if ([string]::IsNullOrEmpty($rawName)) {
            Write-Output 'ERROR: No project name was given. Nothing was created.'
            exit 1
        }
        if ($rawName -cnotmatch '^[A-Za-z0-9][A-Za-z0-9_-]{0,63}\z') {
            Write-Output 'That name is not allowed: use letters, digits, hyphen and underscore only, start with a'
            Write-Output 'letter or digit, and keep it to 64 characters at most. Nothing was created.'
            Write-Output ''
            continue
        }
        if ($devNames -contains $rawName) {
            Write-Output 'That name is reserved by Windows. Choose another one. Nothing was created.'
            Write-Output ''
            continue
        }
        if ($rawName.Equals('template', [StringComparison]::OrdinalIgnoreCase)) {
            Write-Output '"template" is the template itself. Choose another name. Nothing was created.'
            Write-Output ''
            continue
        }

        $name = $rawName

        :pick_dest while ($true) {
            Write-Output ''
            Write-Output ('Choose the parent folder where "' + $name + '" will be created.')
            Write-Output 'Opening the Windows folder picker...'
            Write-Output ('(Click Cancel to use the default location beside template\: "' + $rootFull + '")')

            $selectedParent = $null
            try {
                if (-not $formsReady) {
                    Add-Type -AssemblyName System.Windows.Forms
                    [System.Windows.Forms.Application]::EnableVisualStyles()
                    $formsReady = $true
                }
                $owner = New-Object System.Windows.Forms.Form
                $owner.TopMost = $true
                $owner.ShowInTaskbar = $false
                $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
                try {
                    $dlg.Description = 'Choose the parent folder for your new project (click Cancel to create it beside template\):'
                    $dlg.SelectedPath = $rootFull
                    $dlg.ShowNewFolderButton = $true
                    $res = $dlg.ShowDialog($owner)
                    if ($res -eq [System.Windows.Forms.DialogResult]::OK -and -not [string]::IsNullOrWhiteSpace($dlg.SelectedPath)) {
                        $selectedParent = $dlg.SelectedPath.Trim()
                    }
                } finally {
                    $dlg.Dispose()
                    $owner.Dispose()
                }
            } catch {
                $selectedParent = $null
            }

            if ([string]::IsNullOrWhiteSpace($selectedParent)) {
                $parent = $rootFull
                Write-Output ('No folder selected. Using default location: "' + $parent + '"')
            } else {
                $parent = $selectedParent
                Write-Output ('Selected parent folder: "' + $parent + '"')
            }

            if ($parent -match '^[A-Za-z]:$') {
                $parent = $parent + '\'
            }
            if (-not (Test-Path -LiteralPath $parent -PathType Container)) {
                Write-Output 'The selected parent folder does not exist. Choose another folder. Nothing was created.'
                continue pick_dest
            }

            $parentFull = [IO.Path]::GetFullPath($parent)
            $parentTrim = $parentFull.TrimEnd('\')
            if ($parentTrim.Equals($srcFull, [StringComparison]::OrdinalIgnoreCase) -or
                $parentTrim.StartsWith($srcFull + '\', [StringComparison]::OrdinalIgnoreCase)) {
                Write-Output 'You cannot create a project inside the template\ folder itself. Choose another folder.'
                Write-Output 'Nothing was created.'
                continue pick_dest
            }

            $candidateTarget = [IO.Path]::GetFullPath([IO.Path]::Combine($parentFull, $name))
            if (Test-Path -LiteralPath $candidateTarget) {
                Write-Output ('"' + $candidateTarget + '" already exists. Choose another name or destination folder. Nothing was changed.')
                Write-Output ''
                continue ask_name
            }

            $target = $candidateTarget
            break ask_name
        }
    }

    Write-Output ''
    Write-Output ('Creating "' + $target + '" ...')

    $tasksSrc = [IO.Path]::Combine($source, '.agent-workspace\tasks')
    $tasksDst = [IO.Path]::Combine($target, '.agent-workspace\tasks')

    & robocopy.exe $source $target /E /COPY:DT /DCOPY:T /XD $tasksSrc .git __pycache__ .ipynb_checkpoints /XF '~$*' Thumbs.db desktop.ini /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
    $rc = $LASTEXITCODE
    if ($rc -ge 8) {
        Write-Output ('ERROR: Copying the template failed (robocopy exit code ' + $rc + ').')
        Write-Output ('The partly created folder "' + $target + '" was left in place. Delete it before trying the')
        Write-Output 'same name again.'
        exit 1
    }

    # Only the placeholder of the task folder is carried over: no maintainer task history.
    & robocopy.exe $tasksSrc $tasksDst .gitkeep /COPY:DT /DCOPY:T /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
    $rc = $LASTEXITCODE
    if ($rc -ge 8) {
        Write-Output ('ERROR: Copying the template failed (robocopy exit code ' + $rc + ').')
        Write-Output ('The partly created folder "' + $target + '" was left in place. Delete it before trying the')
        Write-Output 'same name again.'
        exit 1
    }

    if (-not (Test-Path -LiteralPath ([IO.Path]::Combine($target, '.github\copilot-instructions.md')))) {
        Write-Output ('ERROR: Copying the template failed (robocopy exit code ' + $rc + ').')
        Write-Output ('The partly created folder "' + $target + '" was left in place. Delete it before trying the')
        Write-Output 'same name again.'
        exit 1
    }

    try {
        $q = [char]34
        $nl = [char]10
        $version = 'unknown'
        $m = Select-String -LiteralPath $changelog -Pattern '^## \[(\d+\.\d+\.\d+)\]' -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($m) {
            $version = $m.Matches[0].Groups[1].Value
        }

        # The commit is read only when the template root itself is a repository; the ceiling
        # stops git from climbing into an unrelated parent repository.
        $commit = 'unknown'
        if (Test-Path -LiteralPath ([IO.Path]::Combine($rootFull, '.git'))) {
            $prevEap = $ErrorActionPreference
            try {
                $ErrorActionPreference = 'Continue'
                Remove-Item Env:GIT_DIR, Env:GIT_WORK_TREE -ErrorAction SilentlyContinue
                $up = [IO.Path]::GetDirectoryName($rootFull)
                if ($up) {
                    $env:GIT_CEILING_DIRECTORIES = $up
                }
                $h = & git -C $rootFull log -1 --format=%H 2>$null
                if ($LASTEXITCODE -eq 0 -and $h) {
                    $commit = ([string]$h).Trim()
                }
            } catch {
                $commit = 'unknown'
            } finally {
                $ErrorActionPreference = $prevEap
            }
        }

        $fields = [ordered]@{
            template_version = $version
            template_commit  = $commit
            generated_on     = (Get-Date -Format 'yyyy-MM-dd')
            project_name     = $name
        }
        $body = ($fields.GetEnumerator() | ForEach-Object {
            '  ' + $q + $_.Key + $q + ': ' + $q + $_.Value + $q
        }) -join (',' + $nl)
        $json = '{' + $nl + $body + $nl + '}' + $nl
        [IO.File]::WriteAllText(
            ([IO.Path]::Combine($target, '.template-version.json')),
            $json,
            (New-Object System.Text.UTF8Encoding $false)
        )
        Write-Output ('Template version ' + $version + ', commit ' + $commit)
    } catch {
        Write-Output 'ERROR: The project was copied, but .template-version.json could not be written.'
        Write-Output ('Delete "' + $target + '" and run this script again.')
        exit 1
    }

    Initialize-LocalProjectGit -TargetPath $target -TemplateVersion $version

    Write-Output ''
    Write-Output 'Done. Project created:'
    Write-Output ('  "' + $target + '"')
    Write-Output ''

    $codeCmd = Get-Command code -All -CommandType Application -ErrorAction SilentlyContinue |
        Where-Object { @('.exe', '.cmd', '.bat', '.com') -contains [IO.Path]::GetExtension($_.Source).ToLowerInvariant() } |
        Select-Object -First 1

    if ($null -eq $codeCmd) {
        Write-Output 'VS Code command-line launcher ("code") was not found on PATH, so the project cannot'
        Write-Output 'be opened automatically.'
        Show-ManualVsCode -TargetPath $target
        exit 0
    }

    while ($true) {
        [Console]::Write('Open this project in VS Code now? [Y/N] (press Enter for Yes): ')
        $ans = [Console]::ReadLine()
        if ($null -eq $ans) {
            Write-Output ''
            Write-Output 'Skipping automatic VS Code launch.'
            Show-ManualVsCode -TargetPath $target
            exit 0
        }
        $norm = $ans.Trim().ToLowerInvariant()
        if ($norm -eq '' -or $norm -eq 'y' -or $norm -eq 'yes') {
            Write-Output ('Opening "' + $target + '" in VS Code...')
            $launchRc = 1
            try {
                $launchRc = Invoke-VsCodeLaunch -CodePath $codeCmd.Source -TargetPath $target
            } catch {
                $launchRc = 1
            }
            if ($launchRc -ne 0) {
                Write-Output ''
                Write-Output 'Could not launch VS Code automatically.'
                Show-ManualVsCode -TargetPath $target
                exit 0
            }
            Write-Output ''
            Write-Output 'VS Code is opening your new project.'
            Write-Output 'Next steps:'
            Write-Output '  1. Put your task documents in input\.'
            Write-Output '  2. Open Copilot Chat (Ctrl+Alt+I): use the default agent for simple tasks, or pick'
            Write-Output '     Orchestrator in the Agent picker for complex tasks.'
            Write-Output '  3. When the work is done, run /summarize-knowledge to share what you learned.'
            exit 0
        }
        if ($norm -eq 'n' -or $norm -eq 'no') {
            Write-Output ''
            Write-Output 'Skipping automatic VS Code launch.'
            Show-ManualVsCode -TargetPath $target
            exit 0
        }
        Write-Output 'Please enter Y (Yes) or N (No).'
    }
} catch {
    Write-Output ('ERROR: ' + $_.Exception.Message)
    exit 1
}
