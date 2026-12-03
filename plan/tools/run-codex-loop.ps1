# 可选：用 Codex 命令行自动“开新窗口”（每轮 codex exec 都是全新上下文）。
# 状态：未验证。这台电脑目前没有安装 Codex 命令行（2026-12-03 检查：codex 不在 PATH 中）。
# 使用前：1) 安装并登录 Codex CLI；2) 运行 `codex exec --help`，核对下面的参数名在你的版本里是否存在；
#          3) 先用 -MaxRounds 1 试一轮，确认生图工具在 exec 模式下可用，并会写交接卡。
# 用法：powershell -File plan\tools\run-codex-loop.ps1 -MaxRounds 5
param(
  [int]$MaxRounds = 5,
  [string]$Workspace = (Resolve-Path "$PSScriptRoot\..\..").Path
)
$prompt = '读取 plan/CODEX-执行计划.md，按其第 1 节开工；严格遵守第 2 节的窗口工作量上限，到达上限立即按收尾流程收尾并结束。'
for ($i = 1; $i -le $MaxRounds; $i++) {
  Write-Host "=== 第 $i 轮 ===" -ForegroundColor Cyan
  if (Test-Path "$Workspace\plan\STOP") { Write-Host '发现 plan/STOP，停止。'; break }
  Push-Location $Workspace
  try {
    # 参数名需按你安装的 Codex 版本核对（见文件顶部说明）
    & codex exec $prompt
    if ($LASTEXITCODE -ne 0) { Write-Host "codex 退出码 $LASTEXITCODE，停止。" -ForegroundColor Red; break }
  } finally { Pop-Location }
  $status = Get-Content "$Workspace\plan\STATUS.md" -Raw -ErrorAction SilentlyContinue
  if ($status -match '队列已清空') { Write-Host '当前阶段队列已清空，停止。'; break }
}
