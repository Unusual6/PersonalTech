#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""绘制「新设备注册后的调用流程」图。

要点：设备参数不写死在 laga 子图里 —— 每次调用按 device_ref 从用户数据库
读设备参数，与用户实验请求解析出的参数合成「一次设备实验请求」再下发。

Pillow 手绘 + 2x 超采样，中文字形取自 Windows 盘的微软雅黑。
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- 画布与字体
S = 2                       # 超采样倍数
LW, LH = 1600, 950          # 逻辑画布
FONT_REG = "/mnt/c/Windows/Fonts/msyh.ttc"
FONT_BD = "/mnt/c/Windows/Fonts/msyhbd.ttc"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "device-call-flow.png")

# ------------------------------------------------------------------- 调色板
WHITE = (255, 255, 255)
PAGE = (255, 255, 255)
SOFT = (247, 247, 247)
STORE = (240, 240, 240)
STORE_L = (211, 211, 211)
LINE = (222, 221, 221)
HAIR = (232, 232, 232)
INK = (38, 38, 38)
GRAY = (74, 74, 74)
MUTED = (122, 122, 122)
RED = (214, 1, 15)
RED_D = (153, 1, 11)
RED_S = (251, 239, 239)
RED_L = (243, 205, 205)
RED_T = (140, 60, 60)
DARK = (38, 38, 38)
WARM = (205, 205, 205)

LHM = 1.55                  # 行高倍数
GAP = 3                     # 段间距

_font_cache = {}


def F(size, bold=False):
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(
            FONT_BD if bold else FONT_REG, int(round(size * S)), index=0
        )
    return _font_cache[key]


_meas = ImageDraw.Draw(Image.new("RGB", (8, 8)))
_meas_cache = {}


def tw(text, size, bold=False):
    """逻辑单位下的文本宽度。"""
    key = (text, size, bold)
    if key not in _meas_cache:
        _meas_cache[key] = _meas.textlength(text, font=F(size, bold)) / S
    return _meas_cache[key]


def wrap(text, size, bold, maxw):
    """按字符贪心折行（中文友好）。"""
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


# ------------------------------------------------------------------- 基础图元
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
    step = (dash + gap) * S
    pos = 0.0
    while pos < total:
        end = min(pos + dash * S, total)
        d.line([x0 + ux * pos, y0 + uy * pos, x0 + ux * end, y0 + uy * end],
               fill=color, width=int(round(width * S)))
        pos += step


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
    # 缩尾：避免线头穿出箭头尖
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
                wid = tw(ln, s, b)
                d.text(((x + (maxw - wid) / 2) * S, cy * S), ln, font=f, fill=c, anchor="la")
            else:
                d.text((x * S, cy * S), ln, font=f, fill=c, anchor="la")
            cy += s * lh
        cy += GAP
    return cy - GAP - y


def node(d, x, y, w, h, items, fill=WHITE, stroke=LINE, bar=None, r=9,
         align="left", padx=14, pady=0, lw=1.0, dashed=False, warn=None):
    if dashed:
        d.rectangle([x * S, y * S, (x + w) * S, (y + h) * S], fill=fill)
        dashed_rect(d, x, y, w, h, stroke, lw)
    else:
        rrect(d, x, y, w, h, r, fill, stroke, lw)
    if bar:
        accent_bar(d, x, y, h, bar)
        padx = max(padx, 15)
    inner_w = w - padx - padx
    total = measure(items, inner_w)
    if pady == 0:
        cy = y + (h - total) / 2.0
    else:
        cy = y + pady
    used = text_block(d, x + padx, cy, inner_w, items, align=align)
    if warn is not None and (warn == 0 and total > h - 8):
        print("  ! 高度不足 %-22s 内容 %.0f > 可用 %.0f" % (items[0][0][:20], total, h - 8))
    return used


def diamond(d, cx, cy, w, h, items, fill=(255, 250, 250), stroke=RED, lw=1.4):
    d.polygon([(cx * S, (cy - h / 2) * S), ((cx + w / 2) * S, cy * S),
               (cx * S, (cy + h / 2) * S), ((cx - w / 2) * S, cy * S)],
              fill=fill)
    pts = [(cx, cy - h / 2), (cx + w / 2, cy), (cx, cy + h / 2), (cx - w / 2, cy)]
    for i in range(4):
        p, q = pts[i], pts[(i + 1) % 4]
        d.line([p[0] * S, p[1] * S, q[0] * S, q[1] * S], fill=stroke, width=int(round(lw * S)))
    inner_w = w * 0.5
    total = measure(items, inner_w)
    cy0 = cy - total / 2
    for t, s, b, c in items:
        f = F(s, b)
        for ln in wrap(t, s, b, inner_w):
            wid = tw(ln, s, b)
            d.text(((cx - wid / 2) * S, cy0 * S), ln, font=f, fill=c, anchor="la")
            cy0 += s * LHM
        cy0 += GAP


def label(d, x, y, text, size=9.5, color=MUTED, bold=False, anchor="la"):
    d.text((x * S, y * S), text, font=F(size, bold), fill=color, anchor=anchor)


def column_head(d, x0, x1, title, tag=None, tag_color=RED):
    label(d, x0, 120, title, 12.6, INK, True)
    if tag:
        label(d, x1, 123, tag, 9.6, tag_color, False, anchor="ra")
    d.line([x0 * S, 146 * S, x1 * S, 146 * S], fill=HAIR, width=int(1.2 * S))
    d.line([x0 * S, 146 * S, (x0 + 46) * S, 146 * S], fill=RED, width=int(2.2 * S))


# ---------------------------------------------------------------------- 版面
AX, AW = 40, 430          # A 列
BX0, BX1 = 524, 1076      # B 列内容区
BX, BW = 510, 580         # B 列
CX, CW = 1130, 430        # C 列
AC, BC, CC = AX + AW / 2, (BX0 + BX1) / 2, CX + CW / 2


def build(d):
    # ---- 标题区
    label(d, 40, 26, "新设备注册后的调用流程", 25, INK, True)
    label(d, 40, 66,
          "设备参数不在 laga 子图里写死：每次调用按 device_ref 从用户数据库读已接入设备的参数，"
          "与实验请求解析出的实验参数合成「一次设备实验请求」",
          12.2, MUTED)
    label(d, 1560, 34, "新设备接入平台设计方案 · v1.3.1", 10.4, MUTED, anchor="ra")
    label(d, 1560, 52, "前提：设备已注册、三项注册完成、五项自检全绿", 9.6, (170, 170, 170), anchor="ra")
    d.line([40 * S, 100 * S, 1560 * S, 100 * S], fill=HAIR, width=int(1.2 * S))

    # ---- 三列标头
    column_head(d, AX, AX + AW, "① 请求入口与解析", "A 区 · 概率性")
    column_head(d, BX0, BX1, "② 运行时装配（每次重新读库）", "平台 · 确定性")
    column_head(d, CX, CX + CW, "③ 执行与回执", "D 区 · 确定性")

    # ================= A 列：入口与解析
    node(d, AX, 168, AW, 88, [
        ("用户下发实验请求", 14, True, INK),
        ("自然语言 + 目标设备（实例名 / 别名）", 11, False, GRAY),
        ("「用 3 号板读仪，37 ℃ 测 OD600，每 5 分钟一次」", 10.4, False, MUTED),
    ], bar=RED)
    node(d, AX, 280, AW, 96, [
        ("主 Agent 意图识别与抽参", 13.6, True, INK),
        ("识别 device_ref（指的是哪台设备）", 10.8, False, GRAY),
        ("抽出实验参数：目标值 · 单位 · 采样 · 时长（未校验）", 10.8, False, GRAY),
    ], bar=(178, 178, 178))
    node(d, AX, 396, AW, 60, [
        ("交给平台：device_ref + 原始参数", 11.8, True, RED_D),
        ("不直接下发设备，先与库里的设备参数合并", 10.2, False, RED_T),
    ], fill=RED_S, stroke=RED_L)

    label(d, AX, 470, "A 区允许概率性：抽错会被校验拦住，到不了设备", 10, MUTED)

    node(d, AX, 556, AW, 92, [
        ("拒绝 · 终止", 12.6, True, RED_D),
        ("返回可读原因：哪个字段越界、缺什么", 10.4, False, RED_T),
        ("设备未收到任何指令", 10.4, True, RED_D),
    ], fill=(255, 250, 250), stroke=RED_L, dashed=True)

    # ================= B 列：运行时装配
    stores = [
        (524, 176, ["用户数据库", "设备 JSON：连接 · 凭据", "归属 · 共享"]),
        (711, 177, ["会话上下文", "身份 · 权限", "共享范围"]),
        (898, 178, ["型号模板库", "capabilities · limits", "协议版本 · 驱动"]),
    ]
    for sx, sw, lines in stores:
        node(d, sx, 168, sw, 74,
             [(lines[0], 11.4, True, INK), (lines[1], 9.2, False, MUTED), (lines[2], 9.2, False, MUTED)],
             fill=STORE, stroke=STORE_L, r=8, padx=10, align="center", lw=0.9)
        arrow(d, [(sx + sw / 2, 242), (sx + sw / 2, 270)], MUTED, 1.3, head_size=6)

    node(d, BX0, 272, BX1 - BX0, 96, [
        ("按 device_ref 查库，取已接入设备的参数", 13.2, True, INK),
        ("设备 JSON（连接 / 凭据引用 / 归属）+ 型号模板（capabilities / limits / 协议）", 10.6, False, GRAY),
        ("查无此设备 → 直接拒绝", 10.2, False, RED_D),
    ], bar=RED)

    node(d, BX0, 388, BX1 - BX0, 84, [
        ("合并与归一化：请求参数 + 设备参数 + 模板默认值", 13, True, INK),
        ("自然语言参数 → 结构化 params；单位 / 通道 / 板位对齐；缺省值补齐", 10.6, False, GRAY),
    ], bar=RED)

    diamond(d, BC, 532, 300, 92, [
        ("校验", 13, True, INK),
        ("类型 · 必填 · limits 越界", 10.2, False, GRAY),
    ])

    node(d, 604, 606, 392, 50, [
        ("生成不可变快照 config_snapshot", 11.4, True, INK),
        ("审计与回滚的基准", 10, False, MUTED),
    ], fill=SOFT, stroke=LINE)

    node(d, BX0, 676, BX1 - BX0, 114, [
        ("合成「一次设备实验请求」", 14.4, True, WHITE),
        ("request_id · instance_id · procedure", 10.4, False, WARM),
        ("params（结构化）· snapshot_id · 幂等键 · deadline", 10.4, False, WARM),
        ("只带引用与参数，不带任何可执行逻辑", 10, False, (255, 158, 158)),
    ], fill=DARK, stroke=DARK, r=10, lw=0)

    # ================= C 列：执行与回执
    node(d, CX, 170, CW, 68, [
        ("实例锁 + 幂等检查", 12.8, True, INK),
        ("占用则排队，或直接返回已有结果", 10.4, False, GRAY),
    ], bar=RED)
    node(d, CX, 258, CW, 88, [
        ("laga 通用 procedure（子图只编排）", 12.4, True, INK),
        ("加载步骤 → 逐 operation 调用", 10.4, False, GRAY),
        ("子图里没有任何型号数值 / 连接信息", 10.4, False, RED_D),
    ], fill=SOFT, stroke=LINE)
    node(d, CX, 364, CW, 54, [
        ("iot 网关", 11.8, True, INK),
        ("路由 · 鉴权 · 指令下发", 10.2, False, GRAY),
    ], fill=SOFT, stroke=LINE)
    node(d, CX, 434, CW, 54, [
        ("边缘驱动", 11.8, True, INK),
        ("limits 二次校验 + 状态校验", 10.2, False, GRAY),
    ], fill=SOFT, stroke=LINE)
    node(d, CX, 504, CW, 54, [
        ("实物设备", 11.8, True, INK),
        ("执行一次实验动作", 10.2, False, GRAY),
    ], fill=SOFT, stroke=LINE, padx=52)
    # 设备小图标
    d.rounded_rectangle([(CX + 14) * S, 516 * S, (CX + 40) * S, 540 * S],
                        radius=3 * S, outline=GRAY, width=int(1.4 * S))
    d.line([(CX + 20) * S, 545 * S, (CX + 34) * S, 545 * S], fill=GRAY, width=int(1.4 * S))
    d.line([(CX + 27) * S, 540 * S, (CX + 27) * S, 545 * S], fill=GRAY, width=int(1.4 * S))
    node(d, CX, 584, CW, 60, [
        ("回执 / 状态 / 测量数据 → 归一化", 11.4, True, INK),
        ("字段对齐到型号的结果 schema", 10, False, GRAY),
    ], fill=SOFT, stroke=LINE)
    node(d, CX, 660, CW, 52, [
        ("写库 + 审计日志", 11.4, True, INK),
        ("关联 request_id / snapshot_id", 10, False, GRAY),
    ], fill=SOFT, stroke=LINE)
    node(d, CX, 728, CW, 46, [
        ("返回用户", 12.2, True, RED_D),
    ], fill=RED_S, stroke=RED_L, align="center", padx=0)

    # ================= 连线
    arrow(d, [(AC, 256), (AC, 278)])
    arrow(d, [(AC, 376), (AC, 394)])
    arrow(d, [(AX + AW, 426), (BX0, 428)])          # 原始参数 → 合并
    arrow(d, [(BC, 368), (BC, 386)])
    arrow(d, [(BC, 472), (BC, 484)])
    arrow(d, [(BC, 578), (BC, 604)])
    label(d, BC + 12, 584, "通过", 9.4, (46, 110, 76), True)
    # 不通过 → 拒绝（走 A/B 之间的空隙）
    arrow(d, [(650, 532), (497, 532), (497, 602), (472, 602)], RED, 1.5, dash=5, head_size=7)
    label(d, 556, 516, "不通过", 9.4, RED_D, True)
    # 请求体 → 实例锁
    arrow(d, [(BX1, 730), (1104, 730), (1104, 204), (CX, 204)], INK, 1.8)
    # 执行链
    for y0, y1 in [(238, 256), (346, 362), (418, 432), (488, 502), (558, 582),
                   (644, 658), (712, 726)]:
        arrow(d, [(CC, y0), (CC, y1)], GRAY, 1.4, head_size=6.5)
    label(d, CC + 8, 562, "指令", 9.2, MUTED)

    # ================= 页脚
    dashed_rect(d, 40, 812, 760, 84, RED_L, 1.3, 6, 4)
    node(d, 40, 812, 760, 84, [
        ("反例（现状）", 11.8, True, RED_D),
        ("型号参数写死在 laga 子图：新增型号要改代码 + 发版 + 回归；同型号多台机器无法各用不同参数", 10.4, False, GRAY),
    ], fill=(255, 250, 250), stroke=RED_L, dashed=True, padx=16)

    # 图例
    lx, ly = 830, 826
    d.line([lx * S, (ly + 7) * S, (lx + 26) * S, (ly + 7) * S], fill=GRAY, width=int(1.5 * S))
    head(d, (lx, ly + 7), (lx + 26, ly + 7), GRAY, 6.5)
    label(d, lx + 33, ly, "同步调用", 10, MUTED)
    lx2 = lx + 128
    dashed_line(d, (lx2, ly + 7), (lx2 + 26, ly + 7), RED, 1.5, 5, 4)
    head(d, (lx2, ly + 7), (lx2 + 26, ly + 7), RED, 6.5)
    label(d, lx2 + 33, ly, "拒绝 / 终止", 10, MUTED)
    lx3 = lx2 + 148
    d.rounded_rectangle([lx3 * S, (ly + 1) * S, (lx3 + 24) * S, (ly + 14) * S],
                        radius=2 * S, fill=DARK)
    label(d, lx3 + 31, ly, "调用契约", 10, MUTED)
    lx4 = lx3 + 122
    d.rounded_rectangle([lx4 * S, (ly + 1) * S, (lx4 + 24) * S, (ly + 14) * S],
                        radius=2 * S, fill=STORE, outline=STORE_L, width=int(1 * S))
    label(d, lx4 + 31, ly, "存储 / 数据来源", 10, MUTED)
    label(d, 830, 852, "顺序：请求 → 装配 → 执行 → 回执；灰底为数据来源，深色卡为交给执行链的产物。",
          9.8, (150, 150, 150))


def main():
    img = Image.new("RGB", (int(LW * S), int(LH * S)), PAGE)
    d = ImageDraw.Draw(img)
    build(d)
    img = img.resize((LW * 2, LH * 2), Image.LANCZOS)
    img.save(OUT, "PNG", optimize=True)
    print("输出:", OUT)
    print("尺寸:", img.size, "| 文件:", round(os.path.getsize(OUT) / 1024, 1), "KB")


if __name__ == "__main__":
    main()
