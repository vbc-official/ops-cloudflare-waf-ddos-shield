#!/usr/bin/env python3
"""Python runner and input validator for ops-cloudflare-waf-ddos-shield."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "432",
  "slug": "ops-cloudflare-waf-ddos-shield",
  "title": "Cấu hình Cloudflare WAF, Rate Limiting và chống tấn công DDoS tầng ứng dụng",
  "description": "Thiết lập lớp phòng thủ biên bằng Cloudflare Proxy (Orange Cloud), cấu hình WAF Custom Rules, Rate Limiting bảo vệ API/đăng nhập, bật Bot Fight Mode và khóa chặt tường lửa VPS để kẻ tấn công không thể đánh thẳng vào IP gốc (Origin IP).",
  "category": "Hạ tầng Cloud, VPS, DevOps & SecOps",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Danh sách DNS & Subdomain",
      "detail": "Các bản ghi A/AAAA/CNAME đang chạy qua Cloudflare Proxy và các subdomain cần bypass (nếu có, như mail)."
    },
    {
      "field": "Các endpoint nhạy cảm cần Rate Limit",
      "detail": "Đường dẫn như /api/auth/login, /api/otp, /register, /wp-login.php và ngưỡng request/phút hợp lệ."
    },
    {
      "field": "Thông tin IP gốc (Origin IP)",
      "detail": "Địa chỉ IP VPS hiện tại và kiểm tra xem IP này có từng lộ trong lịch sử DNS hay không."
    },
    {
      "field": "Chế độ SSL/TLS mong muốn",
      "detail": "Chứng chỉ Origin Server trên VPS để chạy chế độ Full (Strict)."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Kích hoạt Cloudflare Proxy và chế độ SSL Full (Strict)",
      "actions": [
        "Bật biểu tượng Đám mây cam (Proxied) cho các bản ghi web và đặt SSL/TLS Encryption Mode sang Full (Strict) kết hợp Origin Certificate 15 năm hoặc Let's Encrypt.",
        "Bật Always Use HTTPS, Automatic HTTPS Rewrites và TLS 1.3 trên bảng điều khiển Cloudflare."
      ]
    },
    {
      "stepTitle": "Khóa chặt IP gốc (Origin Protection)",
      "actions": [
        "Cấu hình UFW/Cloud Firewall trên VPS chỉ cho phép kết nối vào cổng 80/443 từ dải IP chính thức của Cloudflare (cloudflare.com/ips), chặn mọi IP truy cập trực tiếp khác.",
        "Bật Authenticated Origin Pulls (mTLS giữa Cloudflare và Nginx) để đảm bảo chỉ Cloudflare thật sự mới gọi được vào máy chủ gốc."
      ]
    },
    {
      "stepTitle": "Thiết lập WAF Custom Rules và Bot Protection",
      "actions": [
        "Bật Cloudflare Managed Ruleset (nếu dùng gói Pro trở lên) và Bot Fight Mode để chặn các trình thu thập dữ liệu độc hại đã biết.",
        "Tạo Custom WAF Rules chặn các đường dẫn nhạy cảm (.env, .git, wp-config.php) và đặt Managed Challenge cho lưu lượng bất thường (ví dụ thiếu User-Agent hoặc từ ASN nghi ngờ)."
      ]
    },
    {
      "stepTitle": "Cấu hình Rate Limiting cho API và trang xác thực",
      "actions": [
        "Tạo quy tắc Rate Limiting cho /login, /api/auth/*, /api/otp (ví dụ tối đa 10 request/phút theo IP, vượt ngưỡng trả 429 hoặc Managed Challenge).",
        "Thiết lập khôi phục IP thật của người dùng trên Nginx (set_real_ip_from + real_ip_header CF-Connecting-IP;) để log và Fail2ban hoạt động chính xác."
      ]
    },
    {
      "stepTitle": "Kiểm thử khả năng phòng thủ và chuẩn bị kịch bản Under Attack",
      "actions": [
        "Kiểm tra gọi trực tiếp vào IP gốc của VPS từ bên ngoài: kết nối phải bị timeout/từ chối.",
        "Kiểm thử vượt ngưỡng Rate Limit trên endpoint /login để xác nhận Cloudflare trả về mã 429/Challenge đúng kỳ vọng."
      ]
    }
  ],
  "rules": [
    "Quy tắc Chống lộ IP gốc: KHÔNG đặt bản ghi mail (MX/A mail.domain.com) cùng IP với VPS chạy web nếu muốn ẩn IP web; tách riêng dịch vụ gửi mail.",
    "Luôn dùng chế độ SSL Full (Strict); tuyệt đối không dùng Flexible SSL vì kết nối giữa Cloudflare và VPS sẽ không được mã hóa.",
    "Khi đang bị DDoS lớn, bật chế độ I'm Under Attack và kiểm tra Security Events để tạo rule chặn theo quốc gia/ASN/URI cụ thể."
  ],
  "pitfalls": [
    "Bật Cloudflare Proxy nhưng quên chặn truy cập trực tiếp vào IP VPS trên UFW, kẻ tấn công chỉ cần tra lịch sử DNS (SecurityTrails) là đánh thẳng vào IP gốc.",
    "Quên cấu hình real_ip_header CF-Connecting-IP trên Nginx khiến toàn bộ log và Rate Limit trên VPS nhận nhầm IP của Cloudflare.",
    "Đặt rule chặn quốc gia hoặc challenge quá gắt làm chặn nhầm webhook từ cổng thanh toán (VNPay, MoMo, Stripe) hoặc Zalo OA."
  ],
  "checklist": [
    "SSL/TLS trên Cloudflare đạt trạng thái Full (Strict) với chứng chỉ hợp lệ trên Origin.",
    "Tường lửa VPS chỉ mở cổng 80/443 cho dải IP Cloudflare (đã test truy cập trực tiếp IP gốc bị chặn).",
    "Nginx đã cấu hình nhận IP thật qua CF-Connecting-IP.",
    "Các quy tắc WAF Custom Rules và Rate Limiting cho endpoint nhạy cảm đang hoạt động và có ngoại lệ (whitelist) cho webhook đối tác."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
