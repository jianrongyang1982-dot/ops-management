#!/usr/bin/env bash
# =====================================================================
# MinIO 初始化：建桶 + 连通性验证（SC Control Tower 附件存储）
# ---------------------------------------------------------------------
# 用途：为附件业务准备 xc-attach（私有，预签名下载）/ xc-public（公开读图片）两个桶。
# 安全：本脚本不内嵌任何密钥，全部从 backend/.env 的 XUANCHEN_MINIO_* 读取。
#
# 用法（在部署服务器执行）：
#   bash deploy/minio_setup.sh [ENV_FILE]
#   默认 ENV_FILE=/opt/sc-control-tower/sc-control-tower/backend/.env
#
# 前置：
#   1) 能访问 MinIO（公网 101.46.51.191:6900，S3 API）
#   2) 已安装 mc（MinIO Client）；未装见脚本末尾“安装 mc”提示
# =====================================================================
set -euo pipefail

ENV_FILE="${1:-/opt/sc-control-tower/sc-control-tower/backend/.env}"

if [ ! -f "$ENV_FILE" ]; then
  echo "[ERR] 找不到 env 文件：$ENV_FILE" >&2
  echo "      用法：bash deploy/minio_setup.sh /path/to/backend/.env" >&2
  exit 1
fi

# 从 .env 读取 MinIO 配置（仅取需要的键，忽略注释/空行；去 CR/首尾空白与包裹引号）
get_env() {
  grep -E "^[[:space:]]*$1=" "$ENV_FILE" | tail -n1 | cut -d= -f2- \
    | tr -d '\r' | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' \
    | sed -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'$/\1/"
}
XUANCHEN_MINIO_ENDPOINT="$(get_env XUANCHEN_MINIO_ENDPOINT)"
XUANCHEN_MINIO_AK="$(get_env XUANCHEN_MINIO_AK)"
XUANCHEN_MINIO_SK="$(get_env XUANCHEN_MINIO_SK)"

if [ -z "${XUANCHEN_MINIO_ENDPOINT:-}" ] || [ -z "${XUANCHEN_MINIO_AK:-}" ] || [ -z "${XUANCHEN_MINIO_SK:-}" ]; then
  echo "[ERR] backend/.env 缺少 XUANCHEN_MINIO_ENDPOINT / AK / SK，请先补齐。" >&2
  exit 1
fi

echo "== MinIO 初始化 =="
echo "  endpoint : $XUANCHEN_MINIO_ENDPOINT"
echo "  accesskey: ${XUANCHEN_MINIO_AK:0:4}****"
echo "  env file : $ENV_FILE"
echo

# 1) 连通性：健康检查（MinIO 不需要鉴权的存活探针）
echo "[1/4] 连通性检查 $XUANCHEN_MINIO_ENDPOINT/minio/health/live ..."
if curl -fsS -m 8 "$XUANCHEN_MINIO_ENDPOINT/minio/health/live" >/dev/null; then
  echo "      OK 健康检查通过"
else
  echo "      !! 健康检查失败：请确认服务器能访问该内网地址/端口，或 MinIO 是否在运行" >&2
  exit 1
fi

# 2) 配置别名
command -v mc >/dev/null 2>&1 || {
  echo "[ERR] 未安装 mc。安装方式之一：" >&2
  echo "      curl -fsSL https://dl.min.io/client/mc/release/linux-amd64/mc -o /usr/local/bin/mc && chmod +x /usr/local/bin/mc" >&2
  exit 1
}
echo "[2/4] 配置 mc 别名 scct ..."
mc alias set scct "$XUANCHEN_MINIO_ENDPOINT" "$XUANCHEN_MINIO_AK" "$XUANCHEN_MINIO_SK" >/dev/null
echo "      OK"

# 3) 建桶（已存在则跳过）
echo "[3/4] 创建桶 xc-attach / xc-public ..."
mc mb --ignore-existing scct/xc-attach  >/dev/null && echo "      xc-attach  OK（私有，预签名下载）"
mc mb --ignore-existing scct/xc-public  >/dev/null && echo "      xc-public  OK（公开读，用于图片直链）"

# xc-public 允许匿名下载（图片/静态资源直链）；xc-attach 保持私有
echo "      设置 xc-public 匿名只读策略 ..."
if mc anonymous set download scct/xc-public >/dev/null 2>&1; then
  echo "      OK"
elif mc policy set download scct/xc-public >/dev/null 2>&1; then
  echo "      OK（旧版 mc，用 policy set）"
else
  echo "      !! 设置匿名只读失败（可稍后在控制台手动将 xc-public 设为 public read）" >&2
fi

# 4) 验证
echo "[4/4] 验证："
mc ls scct
echo "--- 桶信息 ---"
mc stat scct/xc-attach | sed 's/^/   /' || true
mc stat scct/xc-public | sed 's/^/   /' || true
echo
echo "== 完成。应用侧确认 backend/.env 的 XUANCHEN_MINIO_ENDPOINT/AK/SK 与上面一致，重启后端生效。=="
