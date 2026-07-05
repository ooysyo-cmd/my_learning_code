#!/bin/bash
#==========================================================================
# 脚本: generate_map.sh
# 用途: 将 PNG 图片转为 Nav2 导航可用的 PGM + YAML 地图文件
# 依赖: ImageMagick (convert 命令)
#==========================================================================
set -e

# -------------------- 默认值 --------------------
OUTPUT_DIR="./"
RESOLUTION=0.05
ORIGIN_X=""
ORIGIN_Y=""
ORIGIN_YAW=0
MODE="trinary"
NEGATE=0
OCCUPIED_THRESH=0.65
FREE_THRESH=0.25

# -------------------- 帮助信息 --------------------
usage() {
    cat << EOF
用法: $0 <输入PNG> [选项]

参数:
  -o, --output <路径>      输出目录 (默认: 当前目录)
  -n, --name <名称>       输出文件的基础名，不含扩展名 (默认: 与输入PNG同名)
  -r, --resolution <值>   地图分辨率，米/像素 (默认: 0.05)
  -x, --origin-x <值>     origin X 坐标 (默认: 自动居中 = -宽*分辨率/2)
  -y, --origin-y <值>     origin Y 坐标 (默认: 自动居中 = -高*分辨率/2)
  --origin-yaw <值>       origin 偏航角 (默认: 0)
  -m, --mode <值>         地图模式: trinary|scale|raw (默认: trinary)
  --negate <0|1>          反转黑白 (默认: 0)
  --occupied-thresh <值>  障碍物阈值 (默认: 0.65)
  --free-thresh <值>      空闲阈值 (默认: 0.25)
  -h, --help              显示此帮助

示例:
  $0 ~/Documents/picture/map1.png -o ./maps
  $0 map.png -n office_map -r 0.02 -x -10 -y -10
EOF
    exit 0
}

# -------------------- 参数解析 --------------------
# 先处理 -h/--help（不需要PNG参数）
for arg in "$@"; do
    case "$arg" in -h|--help) usage ;; esac
done

[ $# -eq 0 ] && usage
INPUT_PNG="$1"
shift

while [ $# -gt 0 ]; do
    case "$1" in
        -o|--output)          OUTPUT_DIR="$2"; shift 2 ;;
        -n|--name)            BASE_NAME="$2"; shift 2 ;;
        -r|--resolution)      RESOLUTION="$2"; shift 2 ;;
        -x|--origin-x)        ORIGIN_X="$2"; shift 2 ;;
        -y|--origin-y)        ORIGIN_Y="$2"; shift 2 ;;
        --origin-yaw)         ORIGIN_YAW="$2"; shift 2 ;;
        -m|--mode)            MODE="$2"; shift 2 ;;
        --negate)             NEGATE="$2"; shift 2 ;;
        --occupied-thresh)    OCCUPIED_THRESH="$2"; shift 2 ;;
        --free-thresh)        FREE_THRESH="$2"; shift 2 ;;
        -h|--help)            usage ;;
        *) echo "[错误] 未知参数: $1"; usage ;;
    esac
done

# -------------------- 输入校验 --------------------
if [ ! -f "$INPUT_PNG" ]; then
    echo "[错误] 输入文件不存在: $INPUT_PNG"
    exit 1
fi

# 确保输出目录存在
mkdir -p "$OUTPUT_DIR"

# 推导输出基础名 (不含扩展名)
if [ -z "$BASE_NAME" ]; then
    BASE_NAME="$(basename "$INPUT_PNG" .png)"
fi

PGM_FILE="${OUTPUT_DIR}/${BASE_NAME}.pgm"
YAML_FILE="${OUTPUT_DIR}/${BASE_NAME}.yaml"

# -------------------- 获取图片尺寸 --------------------
SIZE=$(identify "$INPUT_PNG" 2>/dev/null | awk '{print $3}')
if [ -z "$SIZE" ]; then
    echo "[错误] 无法读取图片尺寸，请确认 ImageMagick 已安装"
    exit 1
fi
WIDTH=$(echo "$SIZE" | cut -d'x' -f1)
HEIGHT=$(echo "$SIZE" | cut -d'x' -f2)

# 自动计算 origin (地图中心对齐到世界坐标原点)
if [ -z "$ORIGIN_X" ]; then
    ORIGIN_X=$(echo "scale=2; -$WIDTH * $RESOLUTION / 2" | bc -l)
fi
if [ -z "$ORIGIN_Y" ]; then
    ORIGIN_Y=$(echo "scale=2; -$HEIGHT * $RESOLUTION / 2" | bc -l)
fi

# -------------------- 转换 PNG -> PGM --------------------
echo "  PNG 输入  : $INPUT_PNG"
echo "  图片尺寸  : ${WIDTH}x${HEIGHT}"
echo "  分辨率    : ${RESOLUTION} m/pixel"
echo "  origin    : [${ORIGIN_X}, ${ORIGIN_Y}, ${ORIGIN_YAW}]"

convert "$INPUT_PNG" -colorspace Gray "$PGM_FILE"
echo "  -> 已生成  : $PGM_FILE"

# -------------------- 生成 YAML --------------------
cat > "$YAML_FILE" << EOF
image: ${BASE_NAME}.pgm
mode: ${MODE}
resolution: ${RESOLUTION}
origin: [${ORIGIN_X}, ${ORIGIN_Y}, ${ORIGIN_YAW}]
negate: ${NEGATE}
occupied_thresh: ${OCCUPIED_THRESH}
free_thresh: ${FREE_THRESH}
EOF
echo "  -> 已生成  : $YAML_FILE"

echo "  完成!"
