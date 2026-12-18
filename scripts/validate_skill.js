#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");

const SKILL_SPEC = {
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
};

function buildTemplate() {
  const tpl = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    tpl[item.field] = "";
  }
  return tpl;
}

function validateInput(payload) {
  const present = [];
  const missing = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const val = payload[item.field];
    if (val === undefined || val === null || String(val).trim() === "") missing.push(item.field);
    else present.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const score = total > 0 ? Math.round((present.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missing.length === 0, readinessPercent: score, presentFields: present, missingFields: missing };
}

function main() {
  const args = process.argv.slice(2);
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const target = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(target, JSON.stringify(buildTemplate(), null, 2) + "\n", "utf8");
    console.log("Created template:", target);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const result = validateInput(JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")));
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  if (args.includes("--checklist")) {
    SKILL_SPEC.checklist.forEach((item, i) => console.log(`${i + 1}. [ ] ${item}`));
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    requiredFields: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (require.main === module) {
  main();
}

module.exports = { SKILL_SPEC, buildTemplate, validateInput };
