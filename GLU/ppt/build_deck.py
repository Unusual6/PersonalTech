#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""由《新设备接入平台设计方案1.3.md》(v1.3.1) 生成评审用 PPT。"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

W, H = 13.333, 7.5
FONT = "Microsoft YaHei"

NAVY = RGBColor(0x0F, 0x1E, 0x33)
NAVY2 = RGBColor(0x18, 0x2B, 0x45)
INK = RGBColor(0x1C, 0x2B, 0x3A)
MUTED = RGBColor(0x6B, 0x7A, 0x8F)
LINE = RGBColor(0xD9, 0xE1, 0xEA)
BG = RGBColor(0xF5, 0xF7, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEAL = RGBColor(0x12, 0xB8, 0xA6)
TEAL_D = RGBColor(0x0C, 0x7F, 0x74)
SOFT = RGBColor(0xE6, 0xF6, 0xF3)
AMBER = RGBColor(0xE9, 0xA2, 0x3B)
SOFT_A = RGBColor(0xFD, 0xF3, 0xE2)
RED = RGBColor(0xC9, 0x4A, 0x46)
DIM = RGBColor(0xB8, 0xC6, 0xD6)
ZEBRA = RGBColor(0xF7, 0xFA, 0xFB)

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
BLANK = prs.slide_layouts[6]
M = 0.7                      # 左右安全边
CW = W - 2 * M               # 内容宽度 11.933


# ---------- 基础工具 ----------

def _ea(run):
    rPr = run.font._rPr
    el = rPr.find(qn("a:ea"))
    if el is None:
        el = rPr.makeelement(qn("a:ea"), {})
        rPr.append(el)
    el.set("typeface", FONT)


def style(run, size=14, bold=False, color=INK, italic=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    _ea(run)


def slide(bg=BG):
    s = prs.slides.add_slide(BLANK)
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(W), Inches(H))
    r.fill.solid()
    r.fill.fore_color.rgb = bg
    r.line.fill.background()
    r.shadow.inherit = False
    return s


def box(s, x, y, w, h, fill=None, line=None, radius=0.06,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE, lw=1.0):
    sp = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line
        sp.line.width = Pt(lw)
    sp.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            sp.adjustments[0] = radius
        except Exception:
            pass
    return sp


def text(s, x, y, w, h, content, size=14, bold=False, color=INK,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.15,
         after=0, italic=False):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, ln in enumerate(str(content).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(after)
        r = p.add_run()
        r.text = ln
        style(r, size, bold, color, italic)
    return tb


def bullets(s, x, y, w, h, items, size=13, color=INK, gap=7,
            mark="▪", mark_color=TEAL, spacing=1.2):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = spacing
        p.space_after = Pt(gap)
        r = p.add_run()
        r.text = mark + "  "
        style(r, size, False, mark_color)
        if isinstance(it, (tuple, list)):
            head, rest = it
            r = p.add_run()
            r.text = head
            style(r, size, True, color)
            if rest:
                r = p.add_run()
                r.text = rest
                style(r, size, False, color)
        else:
            r = p.add_run()
            r.text = it
            style(r, size, False, color)
    return tb


def head(s, kicker, title, note=None):
    text(s, M, 0.40, 7.0, 0.28, kicker, 10, True, TEAL)
    text(s, M, 0.66, 11.6, 0.6, title, 24, True, INK)
    box(s, M, 1.30, 0.9, 0.045, fill=TEAL, shape=MSO_SHAPE.RECTANGLE)
    if note:
        text(s, 8.2, 0.52, W - 8.2 - M, 0.5, note, 10.5, False, MUTED,
             align=PP_ALIGN.RIGHT)


def foot(s, n, label="接入我的设备 · 设计方案 v1.3.1 · 评审稿"):
    text(s, M, 7.04, 7.0, 0.25, label, 9, False, MUTED)
    text(s, W - M - 0.9, 7.04, 0.9, 0.25, "%02d" % n, 9, True, MUTED,
         align=PP_ALIGN.RIGHT)


def card(s, x, y, w, h, title, body, accent=TEAL, fill=WHITE,
         tsize=13, bsize=11, bar=True):
    box(s, x, y, w, h, fill=fill, line=LINE, radius=0.07)
    if bar:
        b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y + 0.16),
                               Inches(0.05), Inches(h - 0.32))
        b.fill.solid()
        b.fill.fore_color.rgb = accent
        b.line.fill.background()
        b.shadow.inherit = False
        text(s, x + 0.24, y + 0.16, w - 0.42, 0.35, title, tsize, True, INK)
        text(s, x + 0.24, y + 0.58, w - 0.42, h - 0.72, body, bsize, False, MUTED,
             spacing=1.22)
    else:
        text(s, x + 0.24, y + 0.18, w - 0.44, 0.35, title, tsize, True, INK)
        text(s, x + 0.24, y + 0.60, w - 0.44, h - 0.74, body, bsize, False, MUTED,
             spacing=1.22)


def arrow(s, x, y, w=0.4, h=0.26, color=TEAL):
    a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y),
                           Inches(w), Inches(h))
    a.fill.solid()
    a.fill.fore_color.rgb = color
    a.line.fill.background()
    a.shadow.inherit = False
    return a


def table(s, x, y, w, ratios, rows, row_h=0.5, head_h=0.42,
          fsize=10.5, hsize=10.5, aligns=None):
    widths = [w * r for r in ratios]
    cy = y
    for ri, row in enumerate(rows):
        cx = x
        hh = head_h if ri == 0 else row_h
        for ci, cell in enumerate(row):
            fill = NAVY if ri == 0 else (WHITE if ri % 2 == 1 else ZEBRA)
            col = WHITE if ri == 0 else INK
            sp = box(s, cx, cy, widths[ci], hh, fill=fill, line=LINE,
                     shape=MSO_SHAPE.RECTANGLE, lw=0.75)
            tf = sp.text_frame
            tf.word_wrap = True
            tf.margin_left = tf.margin_right = Inches(0.1)
            tf.margin_top = tf.margin_bottom = Inches(0.03)
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = tf.paragraphs[0]
            p.alignment = aligns[ci] if aligns else PP_ALIGN.LEFT
            p.line_spacing = 1.05
            r = p.add_run()
            r.text = cell
            style(r, hsize if ri == 0 else fsize, ri == 0, col)
            cx += widths[ci]
        cy += hh
    return cy


def callout(s, x, y, w, h, content, accent=TEAL, fill=SOFT, size=12.5):
    box(s, x, y, w, h, fill=fill, line=None, radius=0.06)
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y),
                           Inches(0.06), Inches(h))
    b.fill.solid()
    b.fill.fore_color.rgb = accent
    b.line.fill.background()
    b.shadow.inherit = False
    text(s, x + 0.25, y, w - 0.5, h, content, size, False, INK,
         anchor=MSO_ANCHOR.MIDDLE, spacing=1.2)


# ---------- 01 封面 ----------
s = slide(NAVY)
box(s, 0.9, 1.55, 0.09, 2.35, fill=TEAL, shape=MSO_SHAPE.RECTANGLE)
text(s, 1.25, 1.55, 9.0, 0.3, "GLU · 设备接入方案 ｜ 评审稿", 11, True, TEAL)
text(s, 1.25, 1.92, 10.5, 0.9, "接入我的设备", 44, True, WHITE)
text(s, 1.25, 2.92, 10.2, 0.45,
     "已对接型号的个人 / 实验室设备自助接入　—　PRD + 技术方案合一", 16, False, DIM)
text(s, 1.25, 3.50, 9.5, 0.3, "v1.3.1　｜　2026-12-09　｜　产品 / 平台方案组", 11, False, MUTED)

chips = ["一台设备 = 一个 ADE Server", "operation / procedure 双路径", "五项自检 = 唯一上线判据"]
cx = 1.25
for c in chips:
    cw = 0.30 + len(c) * 0.155
    box(s, cx, 5.55, cw, 0.46, fill=NAVY2, line=RGBColor(0x2C, 0x44, 0x63), radius=0.5)
    text(s, cx, 5.55, cw, 0.46, c, 11, False, DIM, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    cx += cw + 0.22

# ---------- 02 一页读懂 ----------
s = slide()
head(s, "OVERVIEW", "三句话说清这个方案")
items = [
    ("01", "用户只交一份设备 JSON",
     "型号标识、实例名、连接字段、凭据引用、归属。存在自己的用户数据表下，只含参数、不含逻辑。"),
    ("02", "平台用型号模板补齐能力与限值",
     "型号模板由平台在模板库维护，用户看不到也改不了。运行时合成生效配置，程序里没有型号分支。"),
    ("03", "注册就绪 + 自检全绿，才置「在线」",
     "三项注册（laga / iot / 握手）加五项自检；上线后原子查询与完整实验两条路径并存。"),
]
y = 1.62
for num, t, b in items:
    text(s, M, y, 0.9, 0.5, num, 22, True, TEAL)
    text(s, M + 0.85, y, 6.9, 0.36, t, 14.5, True, INK)
    text(s, M + 0.85, y + 0.40, 6.9, 0.7, b, 11.5, False, MUTED, spacing=1.25)
    y += 1.62

stats = [("1", "份", "用户提交的设备 JSON"),
         ("3", "部分", "注册就绪（laga / iot / 握手）"),
         ("5", "项", "自检全绿才允许上线"),
         ("2", "条", "调用路径（原子 / 完整）")]
sy = 1.55
for n, unit, cap in stats:
    box(s, 8.55, sy, 4.08, 1.12, fill=WHITE, line=LINE, radius=0.08)
    text(s, 8.80, sy + 0.18, 0.52, 0.7, n, 30, True, TEAL)
    text(s, 9.38, sy + 0.48, 0.5, 0.3, unit, 11, True, INK)
    text(s, 9.95, sy + 0.22, 2.5, 0.7, cap, 10.5, False, MUTED, spacing=1.2)
    sy += 1.24

foot(s, 2)

# ---------- 03 目录 ----------
s = slide()
head(s, "CONTENTS", "今天讲六件事")
toc = [
    ("01", "需求边界", "什么能自助，什么必须人工适配"),
    ("02", "用户旅程", "输入 → 注册与自检 → 调度 → 共享"),
    ("03", "归属与共享", "一把锁、四档可见性、数据可追溯"),
    ("04", "整体架构", "云边一体，一台设备一个 ADE Server"),
    ("05", "五个模块", "模板库 · 自检 · iot · laga · 边缘组件"),
    ("06", "安全与落地", "五道闸、新增模块与复用清单"),
]
for i, (num, t, d) in enumerate(toc):
    col, row = i % 3, i // 3
    x = M + col * (3.811 + 0.25)
    y = 1.72 + row * 2.35
    box(s, x, y, 3.811, 2.05, fill=WHITE, line=LINE, radius=0.08)
    text(s, x + 0.28, y + 0.22, 1.0, 0.4, num, 15, True, TEAL)
    text(s, x + 0.28, y + 0.68, 3.3, 0.4, t, 16, True, INK)
    text(s, x + 0.28, y + 1.18, 3.3, 0.7, d, 11, False, MUTED, spacing=1.3)

foot(s, 3)

# ---------- 04 需求边界 ----------
s = slide()
head(s, "SCOPE", "能自助接入的，和不能的")
box(s, M, 1.62, 5.84, 3.55, fill=WHITE, line=LINE, radius=0.08)
box(s, M, 1.62, 5.84, 0.10, fill=TEAL, shape=MSO_SHAPE.RECTANGLE)
text(s, M + 0.35, 1.85, 4.9, 0.4, "可以自助接入", 15, True, TEAL_D)
bullets(s, M + 0.35, 2.36, 5.15, 2.6, [
    ("平台已对接型号　", "当前 7 个型号（BioTek Synergy LX/H1、日立 U-3900H 等）"),
    ("同型号自有设备　", "从模板清单选「已有型号 × 我的设备」，逐台登记"),
    ("批量清单导入　", "txt / csv / xlsx / md，一次生成多条待接入实例"),
], size=11.5, gap=10)

box(s, 6.79, 1.62, 5.84, 3.55, fill=WHITE, line=LINE, radius=0.08)
box(s, 6.79, 1.62, 5.84, 0.10, fill=AMBER, shape=MSO_SHAPE.RECTANGLE)
text(s, 7.14, 1.85, 4.9, 0.4, "必须人工适配", 15, True, RGBColor(0xB5, 0x74, 0x1C))
bullets(s, 7.14, 2.36, 5.15, 2.6, [
    ("从未对接过的新型号　", "接口未必开放，需人工解析或搭建桌面控制流程"),
    ("平台侧适配　", "解析接口/通信 → 实现边缘组件 → 生成资产包"),
    ("注册为「全新类型 ADE」　", "完成评审后才对用户开放自助接入"),
], size=11.5, gap=10, mark_color=AMBER)

callout(s, M, 5.42, CW, 0.78,
        "未知型号单独列出并进入人工适配队列，不拦截清单里本身可用的条目 —— 不静默放过。", size=12)
text(s, M, 6.42, CW, 0.3, "边界：用户不新建/不修改模板本身；不改边缘组件协议。", 10.5, False, MUTED)
foot(s, 4)

# ---------- 05 六条决策 ----------
s = slide()
head(s, "DECISIONS", "六条核心业务决策")
ds = [
    ("01", "完整实体", "一台设备 = 一个 ADE Server。概念统一，部署仍然分离。"),
    ("02", "以实现为基准", "ADE 暂无公开规范文本，以平台实现沉淀为 ADE v1。"),
    ("03", "四步旅程", "用户输入 → 注册与自检 → 自有设备调度 → 共享设备。"),
    ("04", "归属不转移", "owner 唯一；共享四态、实时可撤销；全员共用一把锁。"),
    ("05", "北向原子接口", "MCP 暴露查询/写入原子动作，不依赖完整流程。"),
    ("06", "参数与程序分离", "一份设备 JSON + 平台型号模板，程序里没有型号分支。"),
]
for i, (num, t, d) in enumerate(ds):
    col, row = i % 3, i // 3
    x = M + col * (3.811 + 0.25)
    y = 1.62 + row * 2.42
    box(s, x, y, 3.811, 2.12, fill=WHITE, line=LINE, radius=0.08)
    text(s, x + 0.28, y + 0.22, 0.8, 0.3, num, 11, True, TEAL)
    text(s, x + 0.28, y + 0.58, 3.3, 0.4, t, 15, True, INK)
    text(s, x + 0.28, y + 1.10, 3.28, 0.85, d, 11, False, MUTED, spacing=1.3)
foot(s, 5)

# ---------- 06 ADE Server ----------
s = slide()
head(s, "CONCEPT", "ADE Server 到底是什么")
layers = [
    ("平台侧 · laga", "LangGraph 工作流，每实例一条，负责接入编排", TEAL),
    ("平台侧 · iot", "设备网关 / 统一对外端点 / MCP Server 宿主", TEAL),
    ("边缘组件", "上位机驻留（驱动 / exe），唯一碰硬件的一层", AMBER),
]
y = 1.66
for t, d, c in layers:
    box(s, M, y, 6.35, 1.12, fill=WHITE, line=LINE, radius=0.07)
    box(s, M, y, 0.08, 1.12, fill=c, shape=MSO_SHAPE.RECTANGLE)
    text(s, M + 0.30, y + 0.18, 5.8, 0.35, t, 14, True, INK)
    text(s, M + 0.30, y + 0.60, 5.8, 0.4, d, 11, False, MUTED)
    y += 1.30
text(s, M + 0.1, y - 0.08, 6.2, 0.3,
     "上两层＝受信环境；边缘组件＝用户不可信环境", 10, False, MUTED, italic=True)

bullets(s, 7.55, 1.72, 5.05, 3.40, [
    ("概念上只有一个　", "对一台设备，平台侧与边缘侧都是它的组成部分。"),
    ("部署上是三个件　", "独立部署、独立发布、独立版本、独立鉴权。"),
    ("边缘永远不可信　", "概念合并 ≠ 部署合并；边缘按不可信边界对待。"),
    ("以 ADE 契约相连　", "握手 / 指令 / 心跳 / 上报 / 鉴权，走 WS 主连 + HTTPS 兜底。"),
], size=11.5, gap=14)
callout(s, 7.55, 5.35, 5.05, 0.9,
        "三部分缺一，都不算接入完成。", size=13, fill=SOFT)
foot(s, 6)

# ---------- 07 五个关键对象 ----------
s = slide()
head(s, "OBJECTS", "五个关键对象，先把词对齐")
row1 = [
    ("设备 JSON", "用户提交的唯一文件：型号标识、实例名、连接字段、凭据引用、归属、共享范围。",
     "存在：owner 的用户数据表下"),
    ("型号模板", "平台维护的型号元数据：能力清单、限值、协议、驱动产物。",
     "存在：模板库（Git 为源，版本化）"),
    ("自检", "注册后的连通性验证，五项全绿才允许上线。",
     "判据：唯一上线标准"),
]
row2 = [
    ("operation（原子动作）", "单一、有界的动作：查状态、读温度、设波长、单次下发。带参数 schema，可被 MCP 直接调用。",
     "特征：不依赖完整流程；只读不占锁，写入占实例锁"),
    ("procedure（完整流程）", "多步编排：确认参数 → 执行 → 等回调 → 出图。由设备子智能体承载，operation 是它的内部步骤。",
     "特征：全程占用设备锁，失败可回滚"),
]
for i, (t, d, tag) in enumerate(row1):
    x = M + i * (3.811 + 0.25)
    box(s, x, 1.62, 3.811, 2.22, fill=WHITE, line=LINE, radius=0.08)
    text(s, x + 0.26, 1.82, 3.3, 0.36, t, 13.5, True, INK)
    text(s, x + 0.26, 2.26, 3.3, 1.0, d, 10.5, False, MUTED, spacing=1.28)
    text(s, x + 0.26, 3.42, 3.3, 0.3, tag, 9.5, True, TEAL)

for i, (t, d, tag) in enumerate(row2):
    x = M + i * (5.84 + 0.25)
    box(s, x, 4.05, 5.84, 2.18, fill=WHITE, line=LINE, radius=0.08)
    text(s, x + 0.28, 4.25, 5.2, 0.36, t, 13.5, True, INK)
    text(s, x + 0.28, 4.70, 5.3, 0.9, d, 10.5, False, MUTED, spacing=1.28)
    text(s, x + 0.28, 5.72, 5.3, 0.3, tag, 9.5, True, TEAL)
foot(s, 7)

# ---------- 08 用户旅程 ----------
s = slide()
head(s, "JOURNEY", "用户旅程：四步走到共享")
steps = [
    ("US-1", "用户输入", ["上传设备清单（批量）", "或选同型号自有设备"], TEAL),
    ("US-2", "注册与自检", ["设备 JSON 落库 → 模板校验", "laga / iot / 边缘三部分就绪", "五项自检全绿"], TEAL),
    ("US-3", "自有设备调度", ["原子调用：查状态/设参/单次下发", "完整流程：确认→执行→出图"], TEAL),
    ("US-4", "共享设备", ["开放给所有用户 / 好友", "可随时撤销，撤销即刻失效"], AMBER),
]
xs = [M, M + 3.05, M + 6.10, M + 9.15]
for i, (tag, t, items, c) in enumerate(steps):
    x = xs[i]
    box(s, x, 1.72, 2.62, 3.9, fill=WHITE, line=LINE, radius=0.08)
    box(s, x, 1.72, 2.62, 0.09, fill=c, shape=MSO_SHAPE.RECTANGLE)
    text(s, x + 0.24, 1.92, 2.2, 0.3, tag, 10.5, True, c)
    text(s, x + 0.24, 2.26, 2.2, 0.4, t, 14, True, INK)
    bullets(s, x + 0.24, 2.85, 2.2, 2.5, items, size=10, gap=8, spacing=1.3)
    if i < 3:
        arrow(s, x + 2.70, 3.45, 0.30, 0.24, MUTED)
callout(s, M, 5.86, CW, 0.74,
        "上线判据只有一条：三项注册就绪 + 五项自检全绿。任一不满足，都不算接入完成。", size=12.5)
foot(s, 8)

# ---------- 09 上线判据 ----------
s = slide()
head(s, "GO-LIVE", "什么才算「接入完成」")
box(s, M, 1.68, 5.35, 3.95, fill=WHITE, line=LINE, radius=0.08)
text(s, M + 0.32, 1.90, 4.7, 0.35, "三项注册就绪", 14, True, INK)
reg = [("laga", "实例级 LangGraph 工作流注册完成"),
       ("iot", "实例级网关服务注册完成"),
       ("边缘握手", "边缘组件与 iot 建连并首包握手")]
yy = 2.42
for name, d in reg:
    box(s, M + 0.32, yy, 0.30, 0.30, fill=TEAL, radius=0.5)
    text(s, M + 0.32, yy, 0.30, 0.30, "✓", 11, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, M + 0.78, yy - 0.05, 1.15, 0.3, name, 11.5, True, INK)
    text(s, M + 1.95, yy - 0.05, 3.2, 0.4, d, 10.5, False, MUTED)
    yy += 1.02

box(s, 6.88, 1.68, 5.35, 3.95, fill=WHITE, line=LINE, radius=0.08)
text(s, 7.20, 1.90, 4.7, 0.35, "五项自检全绿", 14, True, INK)
chk = ["设备可达", "平台连通", "凭据有效", "协议版本", "参数可接受"]
yy = 2.42
for c in chk:
    box(s, 7.20, yy, 0.30, 0.30, fill=TEAL, radius=0.5)
    text(s, 7.20, yy, 0.30, 0.30, "✓", 11, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, 7.66, yy - 0.02, 3.0, 0.32, c, 11.5, False, INK)
    yy += 0.62

callout(s, M, 5.86, CW, 0.74,
        "自检是唯一上线判据：失败项停在对应状态（待自检 / 凭据失效 / 版本不匹配），给出可操作原因，不可跳过。",
        size=12.5)
foot(s, 9)

# ---------- 10 自检五项 ----------
s = slide()
head(s, "SELF-CHECK", "注册后自检：五项，逐项有失败出口")
rows = [
    ["检查项", "判定方式", "失败处理"],
    ["设备可达", "边缘能连到设备（串口 / 网络 / SDK 初始化）", "停在「待自检」，可重试"],
    ["平台连通", "边缘与 iot 握手成功、心跳正常", "提示检查网络 / 凭据"],
    ["凭据有效", "实例密钥 / 证书校验通过", "引导轮换凭据"],
    ["协议版本", "边缘驱动版本与型号模板声明匹配", "提示升级边缘组件"],
    ["参数可接受", "用最小只读操作试跑一次（如读状态）", "返回可读原因，不置在线"],
]
table(s, M, 1.65, CW, [0.16, 0.52, 0.32], rows, row_h=0.55, head_h=0.42, fsize=11)
bullets(s, M, 5.05, 5.7, 1.6, [
    ("唯一判据　", "五项全绿才置「在线」"),
    ("停在对应状态　", "不置在线、不吞错"),
], size=10.5, gap=6)
bullets(s, 6.95, 5.05, 5.6, 1.6, [
    ("可操作原因　", "每一项都有明确下一步"),
    ("不可跳过　", "自检不是走过场"),
], size=10.5, gap=6)
foot(s, 10)

# ---------- 11 归属与共享 ----------
s = slide()
head(s, "OWNERSHIP", "归属与共享：一把锁，四档可见性")
box(s, M, 1.62, 6.55, 4.05, fill=WHITE, line=LINE, radius=0.08)
text(s, M + 0.30, 1.82, 5.9, 0.35, "共享四态（owner 选择，实时可撤销）", 13.5, True, INK)
scopes = [("关闭（默认）", "仅 owner 可见可用", MUTED),
          ("共享给实验室", "实验室成员可见并调度", TEAL),
          ("好友", "复用现有好友体系，选中可见", TEAL),
          ("全部用户", "全平台可见并调度", AMBER)]
yy = 2.35
for name, d, c in scopes:
    box(s, M + 0.32, yy, 0.16, 0.16, fill=c, radius=0.5)
    text(s, M + 0.62, yy - 0.10, 1.9, 0.32, name, 11.5, True, INK)
    text(s, M + 2.55, yy - 0.10, 3.6, 0.32, d, 10.5, False, MUTED)
    yy += 0.78

box(s, 7.50, 1.62, 4.73, 4.05, fill=WHITE, line=LINE, radius=0.08)
text(s, 7.78, 1.82, 4.2, 0.35, "三条规则", 13.5, True, INK)
bullets(s, 7.78, 2.34, 4.2, 3.1, [
    ("owner 唯一且不转移　", "对实例持有全部权限"),
    ("非 owner 只有两件事　", "只读属性 + 可调度；看不到凭据与快照"),
    ("撤销即刻失效　", "成员侧立刻不可见、不可调度"),
], size=10.5, gap=12, spacing=1.28)
callout(s, M, 5.82, CW, 0.72,
        "数据信任标记：测量类设备共享时记录来源与可信度（已人工核验 / 仅桥接核验）；实例锁：同一时刻仅一个任务，owner 也不例外。",
        size=11)
foot(s, 11)

# ---------- 12 整体架构 ----------
s = slide()
head(s, "ARCHITECTURE", "整体架构：云边一体，一台设备一个")
bands = [
    (1.62, 0.72, "用户 / 成员网页端", "接入我的设备 · 实验设备库 · 消息中心", WHITE, INK),
    (2.50, 0.78, "平台侧 · Onboarding / 配置解析 / 型号模板库", "校验、解析、模板派生（唯一事实来源）", WHITE, INK),
    (3.44, 0.82, "平台侧 · laga（接入编排）　＋　iot（网关 / 统一端点 / MCP 宿主）", "每实例动态注册；对外只有 iot 一个入口", SOFT, INK),
    (4.42, 0.52, "边界：ADE 契约（握手 / 指令 / 心跳 / 上报 / 鉴权）　WS 主连 + HTTPS 兜底", "", NAVY, WHITE),
    (5.10, 0.86, "边缘组件（上位机驻留，驱动 / exe）", "协议装载 · 双向转发 · 本地队列 · 联调自检", WHITE, INK),
    (6.12, 0.60, "实物设备（被控端即服务端，厂商私有协议）", "", WHITE, INK),
]
for y, h, t, d, f, c in bands:
    box(s, M, y, 10.6, h, fill=f, line=LINE if f is not WHITE else LINE, radius=0.06)
    if d:
        text(s, M + 0.3, y + 0.10, 10.0, 0.32, t, 12, True, c)
        text(s, M + 0.3, y + 0.42, 10.0, 0.28, d, 9.5, False,
             MUTED if c == INK else DIM)
    else:
        text(s, M + 0.3, y, 10.0, h, t, 10.5, False, c, anchor=MSO_ANCHOR.MIDDLE)

text(s, 11.55, 1.95, 1.1, 2.4, "受信\n环境", 9, True, TEAL, PP_ALIGN.CENTER, spacing=1.3)
text(s, 11.55, 5.35, 1.1, 0.9, "不可信", 9, True, AMBER, PP_ALIGN.CENTER, spacing=1.3)
text(s, M, 6.86, CW, 0.2, "概念上是一个 ADE Server；部署上是三个独立件（独立版本 / 发布 / 鉴权）。", 9.5, False, MUTED)
foot(s, 12)

# ---------- 13 模板库 ----------
s = slide()
head(s, "TEMPLATES", "型号模板：一个型号的全部事实")
groups = [
    ("身份", ["template_id", "model / manufacturer / category", "status / version", "trust_level"]),
    ("契约", ["schema：连接字段与范围", "capabilities：operation 清单", "limits：参数范围与安全限值（仅平台可写）"]),
    ("接入与产物", ["provision_profile：编排参数 / 鉴权 / 心跳", "edge_artifact：驱动产物 / 版本 / 环境"]),
]
for i, (t, items) in enumerate(groups):
    x = M + i * (3.811 + 0.25)
    box(s, x, 1.62, 3.811, 3.35, fill=WHITE, line=LINE, radius=0.08)
    text(s, x + 0.26, 1.82, 3.2, 0.35, t, 14, True, INK)
    bullets(s, x + 0.26, 2.32, 3.28, 2.5, items, size=10, gap=9, spacing=1.28)
callout(s, M, 5.18, 5.84, 1.15,
        "唯一事实来源：表单渲染、参数校验、laga/iot 注册、边缘产物、MCP 工具 schema 都由它派生。",
        size=11.5)
callout(s, 6.79, 5.18, 5.84, 1.15,
        "扩充机制：人工适配完成一个新型号 → 新增一条模板 → 立即对全平台用户开放自助接入。",
        size=11.5, accent=AMBER, fill=SOFT_A)
foot(s, 13)

# ---------- 14 人工适配 ----------
s = slide()
head(s, "ONBOARDING", "新型号怎么变成「可自助」")
steps = [
    ("1", "可研评估", "是否开放接口；判定数据获取型 / 控制型 / 需逆向"),
    ("2", "接口解析", "厂商 SDK / 文档 / 串口 / USB / 网络；必要时逆向"),
    ("3", "实现边缘组件", "桥接契约 + 驱动层，按 ADE 标准落地执行层"),
    ("4", "生成资产包", "型号模板 + 驱动（签名/灰度）+ 验证用例 + 接入指引"),
    ("5", "内部验证评审", "含安全与高危判定；控制类设备加护栏"),
    ("6", "注册为全新类型", "开放给用户自助接入，资产全平台复用"),
]
for i, (n, t, d) in enumerate(steps):
    col, row = i % 3, i // 3
    x = M + col * (3.811 + 0.25)
    y = 1.64 + row * 2.02
    box(s, x, y, 3.811, 1.72, fill=WHITE, line=LINE, radius=0.08)
    box(s, x + 0.24, y + 0.22, 0.42, 0.42, fill=TEAL, radius=0.5)
    text(s, x + 0.24, y + 0.22, 0.42, 0.42, n, 11, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, x + 0.80, y + 0.26, 2.8, 0.35, t, 13, True, INK)
    text(s, x + 0.24, y + 0.82, 3.35, 0.8, d, 10, False, MUTED, spacing=1.25)
callout(s, M, 5.86, CW, 0.74,
        "适配团队的两个指标：型号从需求到可自助接入的人天数；型号 → 自助覆盖率。", size=12.5)
foot(s, 14)

# ---------- 15 iot ----------
s = slide()
head(s, "MODULE · IOT", "iot：每实例一个网关，也是唯一对外端点")
cards4 = [
    ("设备鉴权", "实例标识 + 密钥；与边缘组件双向校验"),
    ("连接管理", "WebSocket 长连为主，HTTPS 轮询兜底"),
    ("指令与回执", "commandId + 超时 + 回执，断网缓存补传"),
    ("心跳与生命周期", "阈值来自模板；移除/吊销即时生效并级联回收"),
]
for i, (t, d) in enumerate(cards4):
    col, row = i % 2, i // 2
    x = M + col * (5.84 + 0.25)
    y = 1.66 + row * 1.55
    card(s, x, y, 5.84, 1.35, t, d, tsize=13, bsize=10.5)
callout(s, M, 4.95, CW, 0.72,
        "边缘组件的握手 / 心跳事件，是「等待边缘组件 → 在线」的唯一触发源。", size=12)
callout(s, M, 5.82, CW, 0.80,
        "本版增补：iot 同时是 MCP Server 宿主，tools 由型号模板的 capabilities 派生；只读直达，写入按实例锁与限值校验后下发。",
        size=11.5, accent=AMBER, fill=SOFT_A)
foot(s, 15)

# ---------- 16 laga ----------
s = slide()
head(s, "MODULE · LAGA", "laga：接入编排，不是实验编排")
nodes = ["校验 / 解析", "注册 laga", "注册 iot", "下发边缘产物", "等待握手", "标记在线"]
nw, gap = 1.72, 0.22
x = M
for i, n in enumerate(nodes):
    box(s, x, 1.85, nw, 0.78, fill=SOFT if i < 5 else TEAL, line=LINE, radius=0.08)
    text(s, x, 1.85, nw, 0.78, n, 10.5, True, INK if i < 5 else WHITE,
         PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    if i < 5:
        arrow(s, x + nw + 0.02, 2.13, gap - 0.04, 0.22, MUTED)
    x += nw + gap
text(s, M, 2.70, 11.9, 0.25, "register_iot 幂等可重试；await_handshake 带超时", 9.5, False, MUTED, italic=True)

box(s, M, 3.22, 5.84, 1.45, fill=WHITE, line=LINE, radius=0.08)
text(s, M + 0.26, 3.42, 5.3, 0.3, "失败路径", 12, True, RED)
text(s, M + 0.26, 3.80, 5.3, 0.7,
     "register_iot 失败 → rollback 撤销已注册项，幂等，不留半成品", 10, False, MUTED, spacing=1.25)
box(s, 6.79, 3.22, 5.84, 1.45, fill=WHITE, line=LINE, radius=0.08)
text(s, 7.05, 3.42, 5.3, 0.3, "等待路径", 12, True, AMBER)
text(s, 7.05, 3.80, 5.3, 0.7,
     "握手超时 → 停留 awaiting_edge，用户装好边缘组件后自动续跑", 10, False, MUTED, spacing=1.25)

callout(s, M, 4.95, CW, 0.80,
        "职责边界（本版明确）：laga 只做接入编排（校验 → 注册 → 握手 → 自检 → 上线），不承担实验编排。",
        size=12)
foot(s, 16)

# ---------- 17 边缘组件 ----------
s = slide()
head(s, "MODULE · EDGE", "边缘组件：唯一碰硬件的一层")
box(s, M, 1.62, 6.35, 4.9, fill=WHITE, line=LINE, radius=0.08)
text(s, M + 0.30, 1.82, 5.7, 0.35, "角色与功能", 13.5, True, INK)
text(s, M + 0.30, 2.22, 5.75, 0.7,
     "一端连实物设备（厂商/标准/串口/USB/网络/SDK），一端连平台 iot；上行报数据、下行收指令。",
     10, False, MUTED, spacing=1.25)
bullets(s, M + 0.30, 3.00, 5.75, 3.2, [
    ("协议装载　", "按型号加载驱动清单"),
    ("连接维持　", "WS 主连 + 心跳"),
    ("双向转发　", "指令与数据"),
    ("本地队列　", "断网缓存、回执补传"),
    ("联调自检　", "设备可达 / 平台连通 / 凭据有效"),
], size=10.5, gap=9, spacing=1.25)

right = [("分发", "按 edge_artifact 版本化下发；代码签名 + 完整性校验，更新链可信。", TEAL),
         ("组成", "桥接内核（跨型号稳定）+ 驱动层（每型号可插拔、签名、灰度）。", TEAL),
         ("双路径执行", "原子指令直调驱动；流程按编排执行。共用一把锁、一套限值。", AMBER)]
yy = 1.62
for t, d, c in right:
    card(s, 7.35, yy, 4.88, 1.42, t, d, accent=c, tsize=12.5, bsize=10)
    yy += 1.58
text(s, 7.35, 6.30, 4.88, 0.3, "非目标：不开放源码级自定义协议。", 9.5, False, MUTED, italic=True)
foot(s, 17)

# ---------- 18 北向调用面 ----------
s = slide()
head(s, "NORTHBOUND", "北向调用面：operation 与 procedure 并存")
rows = [
    ["层", "暴露方式", "典型动作", "占锁", "承载"],
    ["operation\n（原子）", "MCP tools\n（tools/list +\ninputSchema）",
     "list_instances / get_state / get_last_result / get_capabilities / set_param / run_once",
     "只读不占\n写入占锁", "iot 直接承载\nMCP Server"],
    ["procedure\n（流程）", "设备子智能体\n（LangGraph）",
     "完整实验：确认参数 → 执行 → 等回调 → 出图",
     "全程占用", "复用现有"],
]
table(s, M, 1.62, CW, [0.13, 0.19, 0.43, 0.12, 0.13], rows, row_h=0.92, head_h=0.40, fsize=9.5)
pts = [
    ("只读不占锁　", "查询类走 P 级，不触发人审、不建租约"),
    ("写入仍受控　", "必占实例锁，限值在边缘校验，越界拒绝"),
    ("schema 由数据派生　", "来自模板 capabilities，不在代码里手写"),
    ("边界　", "operation 不编排、不重试、不推断"),
]
for i, (h, d) in enumerate(pts):
    col, row = i % 2, i // 2
    x = M + col * 5.98
    y = 4.55 + row * 0.95
    text(s, x, y, 5.8, 0.3, h, 11, True, INK)
    text(s, x, y + 0.32, 5.7, 0.3, d, 10, False, MUTED)
foot(s, 18)

# ---------- 19 安全五道闸 ----------
s = slide()
head(s, "SAFETY", "安全五道闸：限值不在用户手里")
gates = [("1", "模板限值", "limits 仅平台可写"),
         ("2", "参数校验", "越界即拒，不进入指令"),
         ("3", "合成快照", "config_snapshot 不可变"),
         ("4", "实例锁", "同一时刻只有一个任务"),
         ("5", "自检 + 审计", "上线判据 + 全量操作日志")]
gw = (CW - 4 * 0.30) / 5
x = M
for i, (n, t, d) in enumerate(gates):
    box(s, x, 1.72, gw, 2.05, fill=WHITE, line=LINE, radius=0.08)
    box(s, x + 0.22, 1.92, 0.40, 0.40, fill=TEAL, radius=0.5)
    text(s, x + 0.22, 1.92, 0.40, 0.40, n, 10.5, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, x + 0.22, 2.46, gw - 0.44, 0.35, t, 12.5, True, INK)
    text(s, x + 0.22, 2.86, gw - 0.44, 0.7, d, 9.5, False, MUTED, spacing=1.25)
    if i < 4:
        arrow(s, x + gw + 0.02, 2.62, 0.26, 0.22, MUTED)
    x += gw + 0.30

bullets(s, M, 4.10, 5.7, 1.9, [
    ("设备 JSON 只放参数　", "禁止脚本、外部引用、可执行逻辑"),
    ("能力与限值不进用户文件　", "用户改不到，也无从改"),
], size=10.5, gap=10)
bullets(s, 6.95, 4.10, 5.6, 1.9, [
    ("校验发生在设备动作之前　", "不是事后补救"),
    ("共享设备带信任标记　", "已人工核验 / 仅桥接核验"),
], size=10.5, gap=10)
callout(s, M, 5.90, CW, 0.72,
        "一句话：用户可以改连接参数，但改不到能力与限值 —— 因为限值根本不在他的文件里。", size=12.5)
foot(s, 19)

# ---------- 20 落地 ----------
s = slide()
head(s, "DELIVERY", "落地：新增什么，复用什么")
box(s, M, 1.62, 6.35, 3.95, fill=WHITE, line=LINE, radius=0.08)
text(s, M + 0.30, 1.82, 5.7, 0.35, "新增模块", 13.5, True, INK)
bullets(s, M + 0.30, 2.30, 5.75, 3.1, [
    "Onboarding 服务（注册 / 进度 / 就绪协调）",
    "配置解析 · 清单解析 · 自检引擎",
    "型号模板库（版本化、Git 为源）",
    "laga 工作流（每实例动态）、iot 网关（每实例动态）",
    "边缘组件（桥接内核 + 驱动层）",
    "北向 MCP 适配层（operation 工具）",
    "共享与权限组件",
    "人工适配作业台",
], size=10, gap=6, spacing=1.2)

box(s, 7.35, 1.62, 4.88, 3.95, fill=WHITE, line=LINE, radius=0.08)
text(s, 7.63, 1.82, 4.3, 0.35, "复用现有", 13.5, True, INK)
bullets(s, 7.63, 2.30, 4.35, 3.1, [
    "实验编排 / 设备子智能体调度",
    "消息中心（通知与告警）",
    "用户 / 好友 / 实验室体系",
    "实验页设备库与调试能力",
], size=10.5, gap=10)

callout(s, M, 5.80, CW, 0.82,
        "建议评审确认：① 自检作为唯一上线判据是否够用　② 边缘组件的签名与灰度节奏　③ 共享设备的数据可信度口径",
        size=11.5, accent=AMBER, fill=SOFT_A)
foot(s, 20)

# ---------- 21 结束 ----------
s = slide(NAVY)
text(s, 1.0, 1.35, 10.5, 0.35, "FOR REVIEW", 10.5, True, TEAL)
text(s, 1.0, 1.75, 10.5, 0.8, "请评审确认的三件事", 34, True, WHITE)
asks = [("①", "上线判据", "三项注册 + 五项自检是否足够作为唯一标准"),
        ("②", "双路径", "operation / procedure 并存的边界是否清晰"),
        ("③", "参数与程序分离", "一份设备 JSON + 平台型号模板是否可落地")]
yy = 3.05
for n, t, d in asks:
    text(s, 1.0, yy, 0.5, 0.4, n, 14, True, TEAL)
    text(s, 1.55, yy - 0.04, 2.6, 0.4, t, 14, True, WHITE)
    text(s, 4.25, yy - 0.04, 7.0, 0.4, d, 12, False, DIM)
    yy += 0.72
box(s, 1.0, 5.55, 3.2, 0.05, fill=TEAL, shape=MSO_SHAPE.RECTANGLE)
text(s, 1.0, 5.78, 10.0, 0.3, "新设备接入平台设计方案 v1.3.1　｜　2026-12-09", 10, False, MUTED)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "新设备接入平台设计方案1.3.pptx")
prs.save(out)
print("saved:", out, "| slides:", len(prs.slides.__iter__.__self__._sldIdLst))
