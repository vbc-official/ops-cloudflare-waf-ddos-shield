#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="432"
SKILL_SLUG="ops-cloudflare-waf-ddos-shield"
REPO_URL="https://github.com/vbc-official/ops-cloudflare-waf-ddos-shield.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Danh sách DNS & Subdomain" "Các bản ghi A/AAAA/CNAME đang chạy qua Cloudflare Proxy và các subdomain cần bypass (nếu có, như mail)."
  printf '  - %s: %s\n' "Các endpoint nhạy cảm cần Rate Limit" "Đường dẫn như /api/auth/login, /api/otp, /register, /wp-login.php và ngưỡng request/phút hợp lệ."
  printf '  - %s: %s\n' "Thông tin IP gốc (Origin IP)" "Địa chỉ IP VPS hiện tại và kiểm tra xem IP này có từng lộ trong lịch sử DNS hay không."
  printf '  - %s: %s\n' "Chế độ SSL/TLS mong muốn" "Chứng chỉ Origin Server trên VPS để chạy chế độ Full (Strict)."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] SSL/TLS trên Cloudflare đạt trạng thái Full (Strict) với chứng chỉ hợp lệ trên Origin."
  printf '%s\n' "2. [ ] Tường lửa VPS chỉ mở cổng 80/443 cho dải IP Cloudflare (đã test truy cập trực tiếp IP gốc bị chặn)."
  printf '%s\n' "3. [ ] Nginx đã cấu hình nhận IP thật qua CF-Connecting-IP."
  printf '%s\n' "4. [ ] Các quy tắc WAF Custom Rules và Rate Limiting cho endpoint nhạy cảm đang hoạt động và có ngoại lệ (whitelist) cho webhook đối tác."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
