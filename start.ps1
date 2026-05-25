# Resume Mate 一键启动脚本
# 用法: .\start.ps1
# 再次运行时自动终止上次启动的前后端进程

$PidFile = Join-Path $PSScriptRoot ".pids"
$Root    = $PSScriptRoot

function Stop-Previous {
    if (-not (Test-Path $PidFile)) { return }

    $records = Get-Content $PidFile | ConvertFrom-Json
    foreach ($r in $records) {
        $proc = Get-Process -Id $r.pid -ErrorAction SilentlyContinue
        if ($null -eq $proc) {
            Write-Host "[$($r.name)] 进程 $($r.pid) 已不存在，跳过"
            continue
        }
        # 校验进程路径，防止误杀同 PID 的无关进程
        $exePath = $proc.Path
        if ($null -ne $exePath -and $exePath -ne $r.path) {
            Write-Host "[$($r.name)] PID $($r.pid) 路径不匹配（期望: $($r.path)，实际: $exePath），跳过"
            continue
        }
        Write-Host "[$($r.name)] 终止进程 $($r.pid)..."
        Stop-Process -Id $r.pid -Force -ErrorAction SilentlyContinue

        # node/npm 会产生子进程，一并清理
        if ($r.name -eq "frontend") {
            Get-Process node -ErrorAction SilentlyContinue |
                Where-Object { $_.Id -ne $r.pid } |
                ForEach-Object {
                    $cmdline = (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)" -ErrorAction SilentlyContinue).CommandLine
                    if ($cmdline -like "*react-scripts*") {
                        Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
                    }
                }
        }
    }
    Remove-Item $PidFile -Force
}

function Start-Backend {
    $pythonExe = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $pythonExe) {
        Write-Error "未找到 python，请确保 Python 已加入 PATH"
        exit 1
    }
    $proc = Start-Process -FilePath $pythonExe `
        -ArgumentList "main.py" `
        -WorkingDirectory (Join-Path $Root "backend") `
        -PassThru -WindowStyle Normal
    Write-Host "[backend] 已启动，PID=$($proc.Id)，监听 http://localhost:7880"
    return @{ name = "backend"; pid = $proc.Id; path = $proc.Path }
}

function Start-Frontend {
    $npmExe = (Get-Command npm -ErrorAction SilentlyContinue).Source
    if (-not $npmExe) {
        Write-Error "未找到 npm，请确保 Node.js 已加入 PATH"
        exit 1
    }
    # npm 本身是个 cmd wrapper；用 cmd /c npm start 让子进程挂在 cmd 下
    $proc = Start-Process -FilePath "cmd.exe" `
        -ArgumentList "/c npm start" `
        -WorkingDirectory (Join-Path $Root "frontend") `
        -PassThru -WindowStyle Normal
    Write-Host "[frontend] 已启动，PID=$($proc.Id)，监听 http://localhost:3000"
    return @{ name = "frontend"; pid = $proc.Id; path = $proc.Path }
}

# ---- 主流程 ----
Write-Host "=== Resume Mate 启动脚本 ==="

# 1. 终止上次进程
Stop-Previous

# 2. 启动后端
$backendRecord = Start-Backend

# 3. 稍等后端初始化，再启动前端
Start-Sleep -Seconds 2

# 4. 启动前端
$frontendRecord = Start-Frontend

# 5. 将 PID 信息写入文件
@($backendRecord, $frontendRecord) | ConvertTo-Json | Set-Content $PidFile -Encoding UTF8

Write-Host ""
Write-Host "进程信息已写入 .pids"
Write-Host "后端: http://localhost:7880  (Swagger: http://localhost:7880/docs)"
Write-Host "前端: http://localhost:3000"
Write-Host ""
Write-Host "再次运行此脚本可重启服务。"
