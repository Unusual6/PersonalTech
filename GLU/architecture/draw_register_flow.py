#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""绘制「三模块动态注册」流程图。

laga / iot / 边缘组件 三个模块的实例化参数，全部来自
「用户数据库 · device 表」的一行 + 该型号的模板；平台代码里没有型号分支。

Pillow 手绘 + 2x 超采样，中文字形取自 Windows 盘的微软雅黑。
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

S = 2
LW, LH = 1600, 1200
FONT_REG = "/mnt/c/Windows/Fonts/msyh.ttc"
FONT_BD = "/mnt/c/Windows/Fonts/msyhbd.ttc"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "device-register-flow.png")

WHITE = (255, 255, 255)
SOFT = (247, 247, 247)
STORE = (240, 240, 240)
STORE_L = (211, 211, 211)
LINE = (222, 221, 221)
HAIR = (233, 233, 233)
INK = (38, 38, 38)
GRAY = (74, 74, 74)
MUTED = (122, 122, 122)
FAINT = (150, 150, 150)
RED = (214, 1, 15)
RED_D = (153, 1, 11)
RED_S = (251, 239, 239)
RED_L = (243, 205, 205)
RED_T = (140, 60, 60)
DARK = (38, 38, 38)

C_LAGA = (38, 38, 38)
C_IOT = (214, 1, 15)
C_EDGE = (122, 122, 122)

LHM = 1.55
GAP = 3

_font_cache = {}


def F(size, bold=False):
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(
            FONT_BD if bold else FONT_REG, int(round(size * S)), index=0
        )
    return _font_cache[key]


_meas = ImageDraw.Draw(Image.new("RGB", (8, 8)))
_tw_cache = {}


def tw(text, size, bold=False):
    key = (text, size, bold)
    if key not in _tw_cache:
        _tw_cache[key] = _meas.textlength(text, font=F(size, bold)) / S
    return _tw_cache[key]


def wrap(text, size, bold, maxw):
    if tw(text, size, bold) <= maxw:
        return [text]
    lines, cur = [], ""
    for ch in text:
        if tw(cur + ch, size, bold) <= maxw or not cur:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def measure(items, maxw):
    h = 0
    for t, s, b, _c in items:
        h += len(wrap(t, s, b, maxw)) * s * LHM + GAP
    return max(0, h - GAP)


def rrect(d, x, y, w, h, r=9, fill=WHITE, stroke=LINE, lw=1.0):
    d.rounded_rectangle(
        [x * S, y * S, (x + w) * S, (y + h) * S],
        radius=r * S, fill=fill,
        outline=stroke if lw > 0 else None,
        width=int(max(1, round(lw * S))) if lw > 0 else 0,
    )


def accent_bar(d, x, y, h, color=RED, w=3.4, inset=8):
    d.rounded_rectangle(
        [(x + 0.8) * S, (y + inset) * S, (x + 0.8 + w) * S, (y + h - inset) * S],
        radius=w * S / 2, fill=color,
    )


def dashed_line(d, p0, p1, color=RED, width=1.4, dash=6, gap=4):
    x0, y0 = p0[0] * S, p0[1] * S
    x1, y1 = p1[0] * S, p1[1] * S
    total = math.hypot(x1 - x0, y1 - y0)
    if total <= 0:
        return
    ux, uy = (x1 - x0) / total, (y1 - y0) / total
    pos = 0.0
    while pos < total:
        end = min(pos + dash * S, total)
        d.line([x0 + ux * pos, y0 + uy * pos, x0 + ux * end, y0 + uy * end],
               fill=color, width=int(round(width * S)))
        pos += (dash + gap) * S


def dashed_rect(d, x, y, w, h, color=RED, width=1.3, dash=6, gap=4):
    dashed_line(d, (x, y), (x + w, y), color, width, dash, gap)
    dashed_line(d, (x + w, y), (x + w, y + h), color, width, dash, gap)
    dashed_line(d, (x + w, y + h), (x, y + h), color, width, dash, gap)
    dashed_line(d, (x, y + h), (x, y), color, width, dash, gap)


def head(d, p0, p1, color, size=8.0):
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    tip = (p1[0] * S, p1[1] * S)
    back = size * S * 1.30
    half = size * S * 0.60
    ux, uy = math.cos(ang), math.sin(ang)
    nx, ny = -uy, ux
    d.polygon([
        tip,
        (tip[0] - back * ux + half * nx, tip[1] - back * uy + half * ny),
        (tip[0] - back * ux - half * nx, tip[1] - back * uy - half * ny),
    ], fill=color)


def arrow(d, pts, color=GRAY, width=1.5, dash=None, head_size=7.5):
    body = [list(p) for p in pts]
    if len(body) >= 2:
        dx = body[-1][0] - body[-2][0]
        dy = body[-1][1] - body[-2][1]
        ln = math.hypot(dx, dy) or 1.0
        shrink = min(head_size * 1.05, ln * 0.5)
        body[-1][0] -= dx / ln * shrink
        body[-1][1] -= dy / ln * shrink
    for i in range(len(body) - 1):
        if dash:
            dashed_line(d, body[i], body[i + 1], color, width, dash, 4)
        else:
            d.line([body[i][0] * S, body[i][1] * S, body[i + 1][0] * S, body[i + 1][1] * S],
                   fill=color, width=int(round(width * S)))
    head(d, body[-2], pts[-1], color, head_size)


def text_block(d, x, y, maxw, items, lh=LHM, align="left"):
    cy = y
    for t, s, b, c in items:
        f = F(s, b)
        for ln in wrap(t, s, b, maxw):
            if align == "center":
                d.text(((x + (maxw - tw(ln, s, b)) / 2) * S, cy * S), ln, font=f, fill=c, anchor="la")
            else:
                d.text((x * S, cy * S), ln, font=f, fill=c, anchor="la")
            cy += s * lh
        cy += GAP
    return cy - GAP - y


def node(d, x, y, w, h, items, fill=WHITE, stroke=LINE, bar=None, r=9,
         align="left", padx=14, lw=1.0):
    rrect(d, x, y, w, h, r, fill, stroke, lw)
    if bar:
        accent_bar(d, x, y, h, bar)
        padx = max(padx, 15)
    inner_w = w - padx * 2
    total = measure(items, inner_w)
    text_block(d, x + padx, y + (h - total) / 2.0, inner_w, items, align=align)


def label(d, x, y, text, size=9.5, color=MUTED, bold=False, anchor="la"):
    d.text((x * S, y * S), text, font=F(size, bold), fill=color, anchor=anchor)


def stage(d, y, n, title, note=""):
    cy = y + 9
    d.ellipse([(40) * S, (cy - 10) * S, (60) * S, (cy + 10) * S], fill=RED)
    d.text((50 * S, (cy - 0.5) * S), str(n), font=F(11, True), fill=WHITE, anchor="mm")
    label(d, 70, y, title, 12.8, INK, True)
    x1 = 70 + tw(title, 12.8, True) + 14
    if note:
        label(d, x1, y + 2, note, 9.8, FAINT)
        x1 += tw(note, 9.8) + 14
    d.line([x1 * S, cy * S, 1560 * S, cy * S], fill=HAIR, width=int(1.2 * S))


def cell_text(d, x, y, text, size=9.6, color=GRAY, bold=False):
    d.text((x * S, y * S), text, font=F(size, bold), fill=color, anchor="lm")


def dot(d, cx, cy, color, on=True):
    half = 4.2
    if on:
        d.rounded_rectangle([(cx - half) * S, (cy - half) * S, (cx + half) * S, (cy + half) * S],
                            radius=1.6 * S, fill=color)
    else:
        d.rounded_rectangle([(cx - half) * S, (cy - half) * S, (cx + half) * S, (cy + half) * S],
                            radius=1.6 * S, fill=None, outline=(214, 214, 214), width=int(1.1 * S))


# ---------------------------------------------------------------- 表的数据
ROWS = [
    ("instance_id", "inst-0421", "用户", 1, 1, 1, "实例唯一标识；注册、锁、审计都以它为准"),
    ("model_ref", "plate_reader@2.1", "用户", 1, 1, 1, "指到型号模板，三模块都靠它取模板字段"),
    ("endpoint", "10.0.7.21:502", "用户", 0, 1, 1, "连接字段：IP:端口 / 串口 / SDK 初始化参数"),
    ("credential_ref", "vault://dev-0421", "用户", 0, 1, 1, "只存引用，凭据本体在密钥库，表里看不到"),
    ("protocol_version", "ade-1.3", "模板", 0, 1, 1, "与边缘驱动版本比对，不匹配直接拒绝"),
    ("procedure_set", "read_od@1.2", "模板", 1, 0, 0, "该型号可用的 procedure 清单，laga 用它建图"),
    ("limits_profile", "pr-96well", "模板", 0, 0, 1, "限值集，边缘强制校验，越界在设备动作前拒"),
    ("edge_artifact", "pr-2.1.whl", "模板", 0, 0, 1, "驱动 / exe 产物，签名后下发并绑定"),
    ("owner / share_scope", "user-1182 / team-bio", "用户", 1, 1, 0, "归属与共享：决定谁能调、通知谁"),
]

COL_F, COL_E, COL_SRC = 40, 372, 772
COL_L, COL_I, COL_R = 862, 942, 1022
COL_NOTE = 1102
TBL_Y = 372
TBL_W = 1520
HDR_H = 28
ROW_H = 26


def build(d):
    # ---- 标题
    label(d, 40, 24, "三模块动态注册：分别从同一张表读数", 24, INK, True)
    label(d, 40, 62,
          "laga 建编排工作流、iot 建实例网关、边缘组件建驱动绑定——实例化参数全部来自「用户数据库 · device 表」的一行 + 该型号的模板",
          11.6, MUTED)
    label(d, 1560, 30, "新设备接入平台设计方案 · v1.3.1", 10.2, MUTED, anchor="ra")
    label(d, 1560, 47, "对应 §2.4 注册流程 / §2.5 iot / §2.6 laga / §2.7 边缘组件", 9.4, (170, 170, 170), anchor="ra")
    label(d, 40, 86, "平台代码里没有型号分支：新增一个型号 = 加一份模板；新增一台设备 = 加一行数据", 10.6, RED_D, True)
    d.line([40 * S, 110 * S, 1560 * S, 110 * S], fill=HAIR, width=int(1.2 * S))

    # ================= ① 落库与合成
    stage(d, 126, 1, "落库与合成", "设备 JSON 落表 → 与型号模板合成生效配置")

    node(d, 40, 148, 420, 92, [
        ("用户提交一份设备 JSON", 12.4, True, INK),
        ("型号标识 / 实例名 / 连接字段 / 凭据引用 / 归属", 10.2, False, GRAY),
        ("或上传清单，逐行生成、逐行注册", 10, False, MUTED),
    ], bar=RED)

    node(d, 500, 148, 560, 92, [
        ("写入 用户数据库 · device 表", 12.4, True, INK),
        ("一行 = 一台设备，owner 即归属；只存参数，不存逻辑", 10.2, False, GRAY),
        ("凭据只落引用（vault://…），本体在密钥库", 10, False, MUTED),
    ], fill=STORE, stroke=STORE_L, bar=(150, 150, 150))

    node(d, 1100, 148, 460, 92, [
        ("型号模板库（平台侧，用户不可写）", 12, True, RED_D),
        ("capabilities · limits · protocol · edge_artifact", 10, False, RED_T),
        ("Git 为源、版本化，按 model_ref 取用", 10, False, RED_T),
    ], fill=RED_S, stroke=RED_L, bar=RED)

    arrow(d, [(460, 194), (496, 194)], GRAY, 1.6)

    node(d, 40, 262, 1520, 76, [
        ("校验 + 合成生效配置 config_snapshot", 12.4, True, INK),
        ("schema 类型 / 必填 + limits 范围，越界即拒；合成结果只读、带快照 ID，三个模块注册时读的就是它——根仍然是上表的那一行", 10.4, False, GRAY),
    ], fill=WHITE, stroke=LINE, bar=RED)
    arrow(d, [(780, 240), (780, 260)], GRAY, 1.6)
    arrow(d, [(1330, 240), (1330, 260)], GRAY, 1.6)

    # ================= ② 三模块读数与实例化
    stage(d, 356, 2, "三模块分别读数、各自实例化", "同一行数据，三种实例：各自 SELECT 自己那几列")

    # ---- 表
    d.rectangle([40 * S, TBL_Y * S, (40 + TBL_W) * S, (TBL_Y + HDR_H) * S], fill=SOFT)
    hy = TBL_Y + HDR_H / 2
    for x, t, al in [(COL_F, "字段", "l"), (COL_E, "示例值", "l"), (COL_SRC, "来源", "l")]:
        cell_text(d, x, hy, t, 9.6, MUTED, True)
    for x, t, c in [(COL_L + 40, "laga", C_LAGA), (COL_I + 40, "iot", C_IOT), (COL_R + 40, "边缘", GRAY)]:
        d.text((x * S, hy * S), t, font=F(9.8, True), fill=c, anchor="mm")
    cell_text(d, COL_NOTE, hy, "被读来做什么", 9.6, MUTED, True)

    for i, (f, ex, src, l, io, e, note) in enumerate(ROWS):
        ry = TBL_Y + HDR_H + i * ROW_H
        if i % 2 == 1:
            d.rectangle([40 * S, ry * S, (40 + TBL_W) * S, (ry + ROW_H) * S], fill=(252, 252, 252))
        cy = ry + ROW_H / 2
        cell_text(d, COL_F, cy, f, 9.8, INK, True)
        cell_text(d, COL_E, cy, ex, 9.6, GRAY)
        cell_text(d, COL_SRC, cy, src, 9.4, RED_D if src == "模板" else MUTED, src == "模板")
        dot(d, COL_L + 40, cy, C_LAGA, bool(l))
        dot(d, COL_I + 40, cy, C_IOT, bool(io))
        dot(d, COL_R + 40, cy, C_EDGE, bool(e))
        cell_text(d, COL_NOTE, cy, note, 9.4, MUTED)
        d.line([40 * S, ry * S, (40 + TBL_W) * S, ry * S], fill=HAIR, width=int(1 * S))
    bot = TBL_Y + HDR_H + len(ROWS) * ROW_H
    d.line([40 * S, bot * S, (40 + TBL_W) * S, bot * S], fill=STORE_L, width=int(1.3 * S))
    d.line([40 * S, TBL_Y * S, (40 + TBL_W) * S, TBL_Y * S], fill=STORE_L, width=int(1.3 * S))

    # ---- 读数总线
    bus_y = bot + 24
    d.line([790 * S, bot * S, 790 * S, bus_y * S], fill=GRAY, width=int(1.5 * S))
    d.line([285 * S, bus_y * S, 1313 * S, bus_y * S], fill=GRAY, width=int(1.5 * S))
    for cx in (285, 799, 1313):
        arrow(d, [(cx, bus_y), (cx, bus_y + 30)], GRAY, 1.5, head_size=7)

    # ---- 三个模块
    cy0 = bus_y + 32
    ch = 132
    node(d, 40, cy0, 490, ch, [
        ("laga · 编排工作流实例", 12.6, True, C_LAGA),
        ("读：instance_id · model_ref · procedure_set · owner", 10.1, False, GRAY),
        ("做：按 procedure_set 实例化一条 StateGraph（每实例一条），由它驱动另外两个模块注册", 10.1, False, GRAY),
        ("产物：workflow_id + 分步状态（映射「ADE Server 就绪进度」）", 10.1, False, MUTED),
    ], bar=C_LAGA, padx=16)
    node(d, 554, cy0, 490, ch, [
        ("iot · 实例网关", 12.6, True, C_IOT),
        ("读：instance_id · endpoint · credential_ref · protocol_version", 10.1, False, GRAY),
        ("做：实例鉴权、WebSocket 长连、指令通道（id+超时）、心跳（阈值来自 provision_profile）", 10.1, False, GRAY),
        ("产物：channel_id + 统一对外端点里的一条实例路由", 10.1, False, MUTED),
    ], bar=C_IOT, padx=16)
    node(d, 1068, cy0, 492, ch, [
        ("边缘组件 · 驱动绑定", 12.6, True, C_EDGE),
        ("读：model_ref · edge_artifact · credential_ref", 10.1, False, GRAY),
        ("做：生成签名下载项、装载驱动层、绑定实例、建本地队列（断网缓存补传）", 10.1, False, GRAY),
        ("产物：edge_binding + 版本一致性校验，装好后由它主动握手", 10.1, False, MUTED),
    ], bar=C_EDGE, padx=16)

    # ================= ③ 握手与上线
    stage(d, 878, 3, "握手、自检、上线", "三项注册全部就绪后进入本阶段；五项自检全绿 = 在线")

    y3 = 916
    node(d, 40, y3, 440, 88, [
        ("等待边缘首包 await_handshake", 11.6, True, INK),
        ("iot 收到边缘握手即触发；超时停在 awaiting_edge", 9.8, False, GRAY),
    ], fill=SOFT, stroke=LINE, bar=C_EDGE)
    node(d, 520, y3, 440, 88, [
        ("五项自检", 11.6, True, INK),
        ("设备可达 · 平台连通 · 凭据有效 · 协议版本 · 参数可接受", 9.8, False, GRAY),
    ], fill=SOFT, stroke=LINE, bar=(150, 150, 150))
    node(d, 1000, y3, 440, 88, [
        ("置在线 mark_online", 11.6, True, WHITE),
        ("通知 owner；北向工具随即可用", 9.8, False, (215, 215, 215)),
    ], fill=DARK, stroke=DARK, lw=0)
    for x0 in (480, 960):
        arrow(d, [(x0, y3 + 44), (x0 + 36, y3 + 44)], GRAY, 1.5)

    # ---- 失败分支
    fy = 1026
    dashed_rect(d, 40, fy, 740, 50, RED_L, 1.3, 6, 4)
    label(d, 58, fy + 9, "register_iot 失败", 10, RED_D, True)
    label(d, 172, fy + 9, "→ rollback 撤销已注册项，幂等重试，不留半成品", 9.8, GRAY)
    label(d, 58, fy + 28, "握手超时", 10, RED_D, True)
    label(d, 128, fy + 28, "→ 停在 awaiting_edge，装好边缘组件后续跑，已注册模块不重复注册", 9.8, GRAY)

    # ---- 页脚：安全边界
    ny = 1104
    node(d, 40, ny, 1520, 56, [
        ("「动态」的边界：按行实例化 + 参数绑定，不是运行时生成代码", 10.8, True, RED_D),
        ("laga / iot 的生成逻辑是平台受审代码，表里只有参数；设备 JSON 不携带可执行逻辑，模板的 capabilities / limits 仅平台可写", 9.8, False, GRAY),
    ], fill=RED_S, stroke=RED_L, bar=RED, padx=16)


def main():
    img = Image.new("RGB", (int(LW * S), int(LH * S)), WHITE)
    d = ImageDraw.Draw(img)
    build(d)
    img = img.resize((LW * 2, LH * 2), Image.LANCZOS)
    img.save(OUT, "PNG", optimize=True)
    print("输出:", OUT)
    print("尺寸:", img.size, "| 文件:", round(os.path.getsize(OUT) / 1024, 1), "KB")


if __name__ == "__main__":
    main()
