<#
.SYNOPSIS
PowerShell runner for standalone skill repository ops-cloudflare-waf-ddos-shield.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/ops-cloudflare-waf-ddos-shield'
)

$ErrorActionPreference = 'Stop'
$SkillId = '432'
$SkillSlug = 'ops-cloudflare-waf-ddos-shield'
$RepoUrl = 'https://github.com/vbc-official/ops-cloudflare-waf-ddos-shield.git'

$RequiredInputs = @(
    @{ Field = 'Danh sách DNS & Subdomain'; Detail = 'Các bản ghi A/AAAA/CNAME đang chạy qua Cloudflare Proxy và các subdomain cần bypass (nếu có, như mail).' },
    @{ Field = 'Các endpoint nhạy cảm cần Rate Limit'; Detail = 'Đường dẫn như /api/auth/login, /api/otp, /register, /wp-login.php và ngưỡng request/phút hợp lệ.' },
    @{ Field = 'Thông tin IP gốc (Origin IP)'; Detail = 'Địa chỉ IP VPS hiện tại và kiểm tra xem IP này có từng lộ trong lịch sử DNS hay không.' },
    @{ Field = 'Chế độ SSL/TLS mong muốn'; Detail = 'Chứng chỉ Origin Server trên VPS để chạy chế độ Full (Strict).' }
)
$Checklist = @(
    'SSL/TLS trên Cloudflare đạt trạng thái Full (Strict) với chứng chỉ hợp lệ trên Origin.',
    'Tường lửa VPS chỉ mở cổng 80/443 cho dải IP Cloudflare (đã test truy cập trực tiếp IP gốc bị chặn).',
    'Nginx đã cấu hình nhận IP thật qua CF-Connecting-IP.',
    'Các quy tắc WAF Custom Rules và Rate Limiting cho endpoint nhạy cảm đang hoạt động và có ngoại lệ (whitelist) cho webhook đối tác.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Cấu hình Cloudflare WAF, Rate Limiting và chống tấn công DDoS tầng ứng dụng'
            Category = 'Hạ tầng Cloud, VPS, DevOps & SecOps'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
