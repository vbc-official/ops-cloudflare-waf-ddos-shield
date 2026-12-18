# Cấu hình Cloudflare WAF, Rate Limiting và chống tấn công DDoS tầng ứng dụng

> **Nhóm chuyên môn:** Hạ tầng Cloud, VPS, DevOps & SecOps | **Kho độc lập:** `vbc-official/ops-cloudflare-waf-ddos-shield` | **Giấy phép:** MIT

Thiết lập lớp phòng thủ biên bằng Cloudflare Proxy (Orange Cloud), cấu hình WAF Custom Rules, Rate Limiting bảo vệ API/đăng nhập, bật Bot Fight Mode và khóa chặt tường lửa VPS để kẻ tấn công không thể đánh thẳng vào IP gốc (Origin IP).

---

## 1. Chức năng cốt lõi của Skill

Skill này giúp AI Agent và người dùng thực hiện trọn vẹn nghiệp vụ **Cấu hình Cloudflare WAF, Rate Limiting và chống tấn công DDoS tầng ứng dụng** theo quy trình chuẩn hóa:
1. **Kiểm tra & thu thập đủ đầu vào bắt buộc:** Tự động rà soát 4 trường dữ liệu đầu vào trước khi xử lý.
2. **Thực thi theo quy trình 5 bước chuẩn:** Dẫn dắt từng bước từ phân tích điều kiện, áp dụng căn cứ pháp lý đến hoàn thiện hồ sơ/kết quả đầu ra.
3. **Kiểm soát rủi ro & nghiệm thu:** Áp dụng các quy tắc kiểm soát bắt buộc, cảnh báo lỗi thường gặp và xuất checklist nghiệm thu 4 điểm.

## 2. Khi nào kích hoạt & Câu lệnh gọi mẫu

- Website hoặc API thường xuyên bị bot cào dữ liệu, spam form, brute-force trang đăng nhập (/login) hoặc tấn công HTTP Flood.
- Cần ẩn hoàn toàn địa chỉ IP thật của VPS sau mạng lưới Anycast của Cloudflare.
- Muốn giảm tải băng thông và CPU cho máy chủ gốc bằng lớp đệm CDN và chặn lưu lượng độc hại từ biên.

**Ví dụ câu lệnh gọi AI Agent (Prompt mẫu):**
- *"Áp dụng skill `ops-cloudflare-waf-ddos-shield` để thực hiện: Cấu hình Cloudflare WAF, Rate Limiting và chống tấn công DDoS tầng ứng dụng."*
- *"Kiểm tra dữ liệu đầu vào và lập checklist nghiệm thu cho nghiệp vụ Cấu hình Cloudflare WAF, Rate Limiting và chống tấn công DDoS tầng ứng dụng."*
- *"Hướng dẫn chi tiết từng bước và cảnh báo lỗi thường gặp khi làm Cấu hình Cloudflare WAF, Rate Limiting và chống tấn công DDoS tầng ứng dụng."*

## 3. Căn cứ pháp lý & Chuẩn nghiệp vụ

- Cloudflare WAF, DDoS Protection và Authenticated Origin Pulls Best Practices.
- OWASP Automated Threat Handbook (OAT-008 Credential Stuffing, OAT-011 Scraping, OAT-015 Denial of Service).
- Nguyên tắc Defense in Depth: kết hợp bảo vệ ở biên (Cloudflare) và khóa IP nguồn tại Origin Firewall.

## 4. Dữ liệu đầu vào cần chuẩn bị

| Trường dữ liệu | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Danh sách DNS & Subdomain** | Các bản ghi A/AAAA/CNAME đang chạy qua Cloudflare Proxy và các subdomain cần bypass (nếu có, như mail). |
| **Các endpoint nhạy cảm cần Rate Limit** | Đường dẫn như /api/auth/login, /api/otp, /register, /wp-login.php và ngưỡng request/phút hợp lệ. |
| **Thông tin IP gốc (Origin IP)** | Địa chỉ IP VPS hiện tại và kiểm tra xem IP này có từng lộ trong lịch sử DNS hay không. |
| **Chế độ SSL/TLS mong muốn** | Chứng chỉ Origin Server trên VPS để chạy chế độ Full (Strict). |

**Mẫu JSON đầu vào (`input.json`):**
```json
{
  "Danh sách DNS & Subdomain": "<Các bản ghi A/AAAA/CNAME đang chạy qua Cloudflar>",
  "Các endpoint nhạy cảm cần Rate Limit": "<Đường dẫn như /api/auth/login, /api/otp, /regist>",
  "Thông tin IP gốc (Origin IP)": "<Địa chỉ IP VPS hiện tại và kiểm tra xem IP này c>",
  "Chế độ SSL/TLS mong muốn": "<Chứng chỉ Origin Server trên VPS để chạy chế độ >"
}
```

## 5. Quy trình thực hiện chi tiết từng bước

### Bước 1: Kích hoạt Cloudflare Proxy và chế độ SSL Full (Strict)
  - Bật biểu tượng Đám mây cam (Proxied) cho các bản ghi web và đặt SSL/TLS Encryption Mode sang Full (Strict) kết hợp Origin Certificate 15 năm hoặc Let's Encrypt.
  - Bật Always Use HTTPS, Automatic HTTPS Rewrites và TLS 1.3 trên bảng điều khiển Cloudflare.

### Bước 2: Khóa chặt IP gốc (Origin Protection)
  - Cấu hình UFW/Cloud Firewall trên VPS chỉ cho phép kết nối vào cổng 80/443 từ dải IP chính thức của Cloudflare (cloudflare.com/ips), chặn mọi IP truy cập trực tiếp khác.
  - Bật Authenticated Origin Pulls (mTLS giữa Cloudflare và Nginx) để đảm bảo chỉ Cloudflare thật sự mới gọi được vào máy chủ gốc.

### Bước 3: Thiết lập WAF Custom Rules và Bot Protection
  - Bật Cloudflare Managed Ruleset (nếu dùng gói Pro trở lên) và Bot Fight Mode để chặn các trình thu thập dữ liệu độc hại đã biết.
  - Tạo Custom WAF Rules chặn các đường dẫn nhạy cảm (.env, .git, wp-config.php) và đặt Managed Challenge cho lưu lượng bất thường (ví dụ thiếu User-Agent hoặc từ ASN nghi ngờ).

### Bước 4: Cấu hình Rate Limiting cho API và trang xác thực
  - Tạo quy tắc Rate Limiting cho /login, /api/auth/*, /api/otp (ví dụ tối đa 10 request/phút theo IP, vượt ngưỡng trả 429 hoặc Managed Challenge).
  - Thiết lập khôi phục IP thật của người dùng trên Nginx (set_real_ip_from + real_ip_header CF-Connecting-IP;) để log và Fail2ban hoạt động chính xác.

### Bước 5: Kiểm thử khả năng phòng thủ và chuẩn bị kịch bản Under Attack
  - Kiểm tra gọi trực tiếp vào IP gốc của VPS từ bên ngoài: kết nối phải bị timeout/từ chối.
  - Kiểm thử vượt ngưỡng Rate Limit trên endpoint /login để xác nhận Cloudflare trả về mã 429/Challenge đúng kỳ vọng.

## 6. Công thức, Định mức & Quy tắc kiểm soát

- Quy tắc Chống lộ IP gốc: KHÔNG đặt bản ghi mail (MX/A mail.domain.com) cùng IP với VPS chạy web nếu muốn ẩn IP web; tách riêng dịch vụ gửi mail.
- Luôn dùng chế độ SSL Full (Strict); tuyệt đối không dùng Flexible SSL vì kết nối giữa Cloudflare và VPS sẽ không được mã hóa.
- Khi đang bị DDoS lớn, bật chế độ I'm Under Attack và kiểm tra Security Events để tạo rule chặn theo quốc gia/ASN/URI cụ thể.

## 7. Lỗi thường gặp & Checklist nghiệm thu

### Lỗi thực tế cần tránh
- [!] Bật Cloudflare Proxy nhưng quên chặn truy cập trực tiếp vào IP VPS trên UFW, kẻ tấn công chỉ cần tra lịch sử DNS (SecurityTrails) là đánh thẳng vào IP gốc.
- [!] Quên cấu hình real_ip_header CF-Connecting-IP trên Nginx khiến toàn bộ log và Rate Limit trên VPS nhận nhầm IP của Cloudflare.
- [!] Đặt rule chặn quốc gia hoặc challenge quá gắt làm chặn nhầm webhook từ cổng thanh toán (VNPay, MoMo, Stripe) hoặc Zalo OA.

### Checklist đầu ra bắt buộc
- [ ] SSL/TLS trên Cloudflare đạt trạng thái Full (Strict) với chứng chỉ hợp lệ trên Origin.
- [ ] Tường lửa VPS chỉ mở cổng 80/443 cho dải IP Cloudflare (đã test truy cập trực tiếp IP gốc bị chặn).
- [ ] Nginx đã cấu hình nhận IP thật qua CF-Connecting-IP.
- [ ] Các quy tắc WAF Custom Rules và Rate Limiting cho endpoint nhạy cảm đang hoạt động và có ngoại lệ (whitelist) cho webhook đối tác.

## 8. Hướng dẫn Cài đặt & Cấu trúc Kho

### Cài đặt trực tiếp vào dự án / công cụ AI
```bash
git clone https://github.com/vbc-official/ops-cloudflare-waf-ddos-shield.git
```

- **Antigravity Plugin:** chép thư mục này vào `%USERPROFILE%\.gemini\config\plugins\ops-cloudflare-waf-ddos-shield` (Windows) hoặc `~/.gemini/config/plugins/ops-cloudflare-waf-ddos-shield` (macOS/Linux).
- **Standalone Skill (Antigravity / Claude Code / Codex / Cursor / Gemini CLI):** chép `skills/ops-cloudflare-waf-ddos-shield/` vào `.agents/skills/ops-cloudflare-waf-ddos-shield` hoặc `.claude/skills/ops-cloudflare-waf-ddos-shield`.

### Cấu trúc tệp trong Repository
```text
ops-cloudflare-waf-ddos-shield/
├── SKILL.md                              # Hướng dẫn chuẩn cho AI Agent (YAML + 6 mục)
├── skills/ops-cloudflare-waf-ddos-shield/SKILL.md         # Bản tương thích Plugin/Agents
├── plugin.json                           # Metadata Antigravity Plugin
├── README.md                             # Tài liệu hướng dẫn đầy đủ
└── assets/icon.svg
```

## Giấy phép

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).
