"""最小复现：小地图黄点 -> 世界坐标的 Y 偏移问题。

不依赖本机文件 / 权重 / 采集卡。直接 python minimal.py 运行。
数据取自 MapleStory Henesys (010001000) 实测值。
"""
from __future__ import annotations

K = 1920 / 1366                  # 屏幕像素 -> 世界像素
SX = 16.0                        # 世界像素 / 画布像素（X 方向，= 2**mag）
SY = 1189 / 74                   # Y 方向实测 16.0676
CENTER_X, CENTER_Y = 568, 545
WORLD_W, WORLD_H = 6896, 1189
VIEW_H = 768 * K                 # 可见世界高度 = 1080

MAP_TOP, MAP_BOTTOM = -185, 720  # 本图 foothold 的世界 y 范围
CAM_Y_MIN = MAP_BOTTOM - VIEW_H  # 镜头 y 合法下限 = -360
CAM_Y_MAX = MAP_TOP              # 镜头 y 合法上限 = -185

SAMPLE = {
    "canvas": (356.0, 56.0),     # 小地图黄点（已含横向卷轴偏移）
    "screen_feet": 576.0,        # YOLO 框底（屏幕 y，和发型无关）
    "footholds_at_x": [-116.0, -86.0, -26.0, 34.0, 94.0, 154.0, 454.0],
    "portal_at_x": 453.0,        # 传送门 in02 世界 y（真值参照）
}


def dot_world(canvas_x: float, canvas_y: float) -> tuple[float, float]:
    return ((canvas_x + 0.5) * SX - CENTER_X, canvas_y * SY - CENTER_Y)


def camera_from_feet(feet_world: float, screen_feet: float) -> float:
    return feet_world - screen_feet * K


def candidates(screen_feet: float, footholds, cam_min: float, cam_max: float):
    return [(g, camera_from_feet(g, screen_feet)) for g in footholds
            if cam_min <= camera_from_feet(g, screen_feet) <= cam_max]


def main() -> None:
    cx, cy = SAMPLE["canvas"]
    dot_x, dot_y = dot_world(cx, cy)
    print(f"[1] 黄点世界坐标 = ({dot_x:.1f}, {dot_y:.1f})   传送门真值 = (5136, 453)")
    print(f"    X 误差 = {abs(dot_x - 5136):.2f} px  （0 说明 +0.5 半格是对的）")

    cand = candidates(SAMPLE["screen_feet"], SAMPLE["footholds_at_x"], CAM_Y_MIN, CAM_Y_MAX)
    print(f"\n[2] 用「镜头合法区间 [{CAM_Y_MIN:.0f}, {CAM_Y_MAX:.0f}]」筛候选 -> {len(cand)} 个")
    for g, cam in cand:
        print(f"    feet={g:7.1f}  camera={cam:8.1f}  offset={g - dot_y:6.1f}")
    if len(cand) == 1:
        g, cam = cand[0]
        print(f"    => 唯一解 offset = {g - dot_y:.1f} 世界px = {(g - dot_y)/K:.1f} 屏幕px")
        print(f"       镜头贴住下边界（-355.6 vs -360）说明镜头被地图底部钳制，才可解")

    print("\n[3] P2：镜头自由跟随段 -> 屏幕坐标零信息量")
    for cam in (-1000.0, -900.0, -800.0):
        print(f"    camera_y={cam:7.1f} -> feet_world={cam + SAMPLE['screen_feet']*K:8.1f}"
              f"   （屏幕 y 恒为 {SAMPLE['screen_feet']:.0f}，世界 y 却任意）")

    print("\n[4] P3：换成一张高地图（镜头自由段很宽）-> 多解")
    tall_top, tall_bottom = -500, 8000
    cam_min, cam_max = tall_top, tall_bottom - VIEW_H     # [-500, 6920]
    fake_grounds = [400.0, 600.0, 800.0, 1000.0, 1200.0]  # 同一 x 处多层平台
    cand2 = candidates(SAMPLE["screen_feet"], fake_grounds, cam_min, cam_max)
    print(f"    镜头区间 [{cam_min:.0f}, {cam_max:.0f}] -> {len(cand2)} 个候选都合法")
    for g, cam in cand2:
        print(f"    feet={g:7.1f}  camera={cam:8.1f}  offset={g - dot_y:6.1f}  <- 无法排除")
    print("    => 仅靠合法性无法唯一化，需要额外信息（多帧一致性 / 小地图滚动 / 输入方向）")

    print("\n[5] P4：跳起 / 爬绳时框底不是地面")
    print("    例如角色跳起 80 屏幕 px：screen_feet = 496，框底对应的是空中位置，")
    print("    用它当'脚底'会把世界 y 算高 %.0f px。" % (80 * K))


if __name__ == "__main__":
    main()
