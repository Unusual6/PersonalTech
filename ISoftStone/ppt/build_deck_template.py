#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把《新设备接入平台设计方案1.3》套用到「谷硅动力」PPT 模板，并插入架构图。"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
TPL = os.path.join(ASSETS, "谷硅动力PPT模版_20260226_v1.pptx")
IMG = os.path.join(ASSETS, "image.png")
OUT = os.path.join(HERE, "新设备接入平台设计方案1.3_谷硅动力模版.pptx")

W, H = 13.333, 7.5
FONT = "微软雅黑"

RED = RGBColor(0xD6, 0x01, 0x0F)      # 谷硅红
RED_D = RGBColor(0x99, 0x01, 0x0B)
RED_S = RGBColor(0xFB, 0xEF, 0xEF)    # 浅红底
INK = RGBColor(0x26, 0x26, 0x26)
GRAY = RGBColor(0x4A, 0x4A, 0x4A)
MUTED = RGBColor(0x6B, 0x6B, 0x6B)
LINE = RGBColor(0xE8, 0xE4, 0xDD)
CARD = RGBColor(0xFA, 0xF8, 0xF5)     # 米色卡片
CARD2 = RGBColor(0xF4, 0xF2, 0xEE)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

M = 0.55
CW = 12.0

prs = Presentation(TPL)
BODY = prs.slide_masters[1].slide_layouts[11]   # 米色背景


# ---------- 基础工具 ----------

def style(run, size=14, bold=False, color=INK, italic=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rPr = run.font._rPr
    el = rPr.find(qn("a:ea"))
    if el is None:
        el = rPr.makeelement(qn("a:ea"), {})
        rPr.append(el)
    el.set("typeface", FONT)


def box(s, x, y, w, h, fill=None, line=None, radius=0.06,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE, lw=0.9):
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
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.18,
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


def bullets(s, x, y, w, h, items, size=12, color=INK, gap=8,
            mark="▪", mark_color=RED, spacing=1.2):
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


def title(s, txt, size=24):
    t = s.shapes.title
    t.left, t.top, t.width, t.height = Inches(0.55), Inches(0.11), Inches(12.0), Inches(0.68)
    tf = t.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.clear()
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = txt
    style(r, size, True, INK)


def pagenum(s, n):
    text(s, 12.58, 7.05, 0.63, 0.40, "%02d" % n, 10, True, WHITE,
         PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)


def card(s, x, y, w, h, t, d, accent=None, fill=CARD, tsize=13, bsize=10.5):
    box(s, x, y, w, h, fill=fill, line=LINE, radius=0.05)
    if accent:
        b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y + 0.14),
                               Inches(0.05), Inches(h - 0.28))
        b.fill.solid()
        b.fill.fore_color.rgb = accent
        b.line.fill.background()
        b.shadow.inherit = False
        tx = x + 0.22
    else:
        tx = x + 0.22
    text(s, tx, y + 0.15, w - 0.42, 0.34, t, tsize, True, INK)
    text(s, tx, y + 0.55, w - 0.42, h - 0.68, d, bsize, False, MUTED, spacing=1.24)


def arrow(s, x, y, w=0.32, h=0.22, color=RGBColor(0x9A, 0x9A, 0x9A)):
    a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y),
                           Inches(w), Inches(h))
    a.fill.solid()
    a.fill.fore_color.rgb = color
    a.line.fill.background()
    a.shadow.inherit = False


def table(s, x, y, w, ratios, rows, row_h=0.52, head_h=0.42,
          fsize=10.5, hsize=10.5, aligns=None):
    widths = [w * r for r in ratios]
    cy = y
    for ri, row in enumerate(rows):
        cx = x
        hh = head_h if ri == 0 else row_h
        for ci, cell in enumerate(row):
            if ri == 0:
                fill, col = RED, WHITE
            else:
                fill = WHITE if ri % 2 == 1 else CARD
                col = INK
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


def callout(s, x, y, w, h, content, fill=RED_S, accent=RED, size=11.5):
    box(s, x, y, w, h, fill=fill, line=None, radius=0.04)
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y),
                           Inches(0.055), Inches(h))
    b.fill.solid()
    b.fill.fore_color.rgb = accent
    b.line.fill.background()
    b.shadow.inherit = False
    text(s, x + 0.24, y, w - 0.45, h, content, size, False, INK,
         anchor=MSO_ANCHOR.MIDDLE, spacing=1.2)


def numdot(s, x, y, n, d=0.40, color=RED):
    box(s, x, y, d, d, fill=color, radius=0.5)
    text(s, x, y, d, d, n, 10.5, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)


# ---------- 1 封面（沿用模板封面，替换文字） ----------

def set_para(p, txt):
    runs = p.runs
    runs[0].text = txt
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


cover = prs.slides[0]
for sp in cover.shapes:
    if sp.has_text_frame and "释放科学发现的力量" in sp.text_frame.text:
        ps = sp.text_frame.paragraphs
        set_para(ps[2], "新设备接入平台设计方案")
        set_para(ps[5], "「接入我的设备」　｜　v1.3.1　｜　2026-12-09　｜　产品 / 平台方案组")

# ---------- 删除模板示例页（保留封面与尾页） ----------

sldIdLst = prs.slides._sldIdLst
ids = list(sldIdLst)
for sldId in ids[1:len(ids) - 1]:
    prs.part.drop_rel(sldId.rId)      # 同步断开关系，避免残留 slide 部件
    sldIdLst.remove(sldId)

# 尾页移到添加内容之后再定序
closing_id = list(sldIdLst)[1]

pres_slides = []   # 记录内容页顺序，便于统一编号


def new_slide(t):
    s = prs.slides.add_slide(BODY)
    title(s, t)
    pres_slides.append(s)
    return s


# ---------- 2 三句话说清 ----------

s = new_slide("三句话说清这个方案")
items = [
    ("1", "用户只交一份设备 JSON",
     "型号标识、实例名、连接字段、凭据引用、归属。存在自己的用户数据表下，只含参数、不含逻辑。"),
    ("2", "平台用型号模板补齐能力与限值",
     "型号模板由平台在模板库维护，用户看不到也改不了；运行时合成生效配置，程序里没有型号分支。"),
    ("3", "注册就绪 + 自检全绿，才置「在线」",
     "三项注册（laga / iot / 握手）加五项自检；上线后原子查询与完整实验两条路径并存。"),
]
y = 1.22
for n, t, d in items:
    numdot(s, M, y + 0.02, n, 0.38)
    text(s, M + 0.56, y, 6.9, 0.32, t, 14, True, INK)
    text(s, M + 0.56, y + 0.37, 6.7, 0.66, d, 10.5, False, MUTED, spacing=1.26)
    y += 1.55

stats = [("1", "份", "用户提交的设备 JSON"),
         ("3", "部分", "注册就绪（laga / iot / 握手）"),
         ("5", "项", "自检全绿才允许上线"),
         ("2", "条", "调用路径（原子 / 完整）")]
sy = 1.16
for n, unit, cap in stats:
    box(s, 8.30, sy, 4.25, 1.12, fill=CARD, line=LINE, radius=0.05)
    text(s, 8.52, sy + 0.16, 0.55, 0.7, n, 28, True, RED)
    text(s, 9.08, sy + 0.46, 0.5, 0.3, unit, 10.5, True, INK)
    text(s, 9.62, sy + 0.20, 2.75, 0.75, cap, 10, False, MUTED, spacing=1.2)
    sy += 1.24
pagenum(s, 2)

# ---------- 3 目录 ----------

s = new_slide("今天讲六件事")
toc = [
    ("01", "需求边界", "什么能自助，什么必须人工适配"),
    ("02", "用户旅程", "输入 → 注册与自检 → 调度 → 共享"),
    ("03", "归属与共享", "一把锁、四档可见性、数据可追溯"),
    ("04", "整体架构", "三层结构：Agent / ADE 接入执行 / 边缘设备"),
    ("05", "五大模块", "模板库 · 自检 · iot · laga · 边缘组件"),
    ("06", "安全与落地", "五道闸、新增模块与复用清单"),
]
for i, (n, t, d) in enumerate(toc):
    col, row = i % 3, i // 3
    x = M + col * (3.853 + 0.22)
    y = 1.18 + row * 2.42
    box(s, x, y, 3.853, 2.12, fill=CARD, line=LINE, radius=0.05)
    text(s, x + 0.26, y + 0.20, 1.0, 0.3, n, 12, True, RED)
    text(s, x + 0.26, y + 0.62, 3.3, 0.38, t, 15.5, True, INK)
    text(s, x + 0.26, y + 1.12, 3.3, 0.7, d, 10, False, MUTED, spacing=1.28)
pagenum(s, 3)

# ---------- 4 需求边界 ----------

s = new_slide("能自助接入的，和不能的")
box(s, M, 1.14, 5.88, 3.60, fill=CARD, line=LINE, radius=0.05)
box(s, M, 1.14, 5.88, 0.09, fill=RED, shape=MSO_SHAPE.RECTANGLE)
text(s, M + 0.30, 1.36, 5.0, 0.32, "可以自助接入", 14, True, RED_D)
bullets(s, M + 0.30, 1.86, 5.25, 2.6, [
    ("平台已对接型号　", "当前 7 个型号（BioTek Synergy LX/H1、日立 U-3900H 等）"),
    ("同型号自有设备　", "从模板清单选「已有型号 × 我的设备」，逐台登记"),
    ("批量清单导入　", "txt / csv / xlsx / md，一次生成多条待接入实例"),
], size=10.5, gap=10)

box(s, 6.67, 1.14, 5.88, 3.60, fill=CARD, line=LINE, radius=0.05)
box(s, 6.67, 1.14, 5.88, 0.09, fill=GRAY, shape=MSO_SHAPE.RECTANGLE)
text(s, 6.97, 1.36, 5.0, 0.32, "必须人工适配", 14, True, GRAY)
bullets(s, 6.97, 1.86, 5.25, 2.6, [
    ("从未对接过的新型号　", "接口未必开放，需人工解析或搭建桌面控制流程"),
    ("平台侧适配　", "解析接口/通信 → 实现边缘组件 → 生成资产包"),
    ("注册为「全新类型 ADE」　", "完成评审后才对用户开放自助接入"),
], size=10.5, gap=10, mark_color=GRAY)

callout(s, M, 4.98, CW, 0.72,
        "未知型号单独列出并进入人工适配队列，不拦截清单里本身可用的条目 —— 不静默放过。")
text(s, M, 5.90, CW, 0.3, "边界：用户不新建 / 不修改模板本身；不改边缘组件协议。", 10, False, MUTED)
pagenum(s, 4)

# ---------- 5 六条决策 ----------

s = new_slide("六条核心业务决策")
ds = [
    ("01", "完整实体", "一台设备 = 一个 ADE Server。概念统一，部署仍然分离。"),
    ("02", "以实现为基准", "ADE 暂无公开规范文本，以平台实现沉淀为 ADE v1。"),
    ("03", "四步旅程", "用户输入 → 注册与自检 → 自有设备调度 → 共享设备。"),
    ("04", "归属不转移", "owner 唯一；共享四态、实时可撤销；全员共用一把锁。"),
    ("05", "北向原子接口", "MCP 暴露查询 / 写入原子动作，不依赖完整流程。"),
    ("06", "参数与程序分离", "一份设备 JSON + 平台型号模板，程序里没有型号分支。"),
]
for i, (n, t, d) in enumerate(ds):
    col, row = i % 3, i // 3
    x = M + col * (3.853 + 0.22)
    y = 1.14 + row * 2.48
    box(s, x, y, 3.853, 2.18, fill=CARD, line=LINE, radius=0.05)
    text(s, x + 0.26, y + 0.20, 0.8, 0.3, n, 10.5, True, RED)
    text(s, x + 0.26, y + 0.56, 3.3, 0.38, t, 14.5, True, INK)
    text(s, x + 0.26, y + 1.08, 3.3, 0.9, d, 10, False, MUTED, spacing=1.3)
pagenum(s, 5)

# ---------- 6 ADE Server ----------

s = new_slide("ADE Server 到底是什么")
layers = [
    ("平台侧 · laga", "LangGraph 工作流，每实例一条，负责接入编排", RED),
    ("平台侧 · iot", "设备网关 / 统一对外端点 / MCP Server 宿主", RED),
    ("边缘组件", "上位机驻留（驱动 / exe），唯一碰硬件的一层", GRAY),
]
y = 1.16
for t, d, c in layers:
    box(s, M, y, 6.30, 1.12, fill=CARD, line=LINE, radius=0.05)
    box(s, M, y, 0.07, 1.12, fill=c, shape=MSO_SHAPE.RECTANGLE)
    text(s, M + 0.28, y + 0.17, 5.8, 0.32, t, 13.5, True, INK)
    text(s, M + 0.28, y + 0.58, 5.8, 0.4, d, 10, False, MUTED)
    y += 1.30
text(s, M + 0.05, y - 0.06, 6.2, 0.3,
     "上两层＝受信环境；边缘组件＝用户不可信环境", 9.5, False, MUTED, italic=True)

bullets(s, 7.30, 1.20, 5.25, 3.4, [
    ("概念上只有一个　", "对一台设备，平台侧与边缘侧都是它的组成部分。"),
    ("部署上是三个件　", "独立部署、独立发布、独立版本、独立鉴权。"),
    ("边缘永远不可信　", "概念合并 ≠ 部署合并；边缘按不可信边界对待。"),
    ("以 ADE 契约相连　", "握手 / 指令 / 心跳 / 上报 / 鉴权，WS 主连 + HTTPS 兜底。"),
], size=10.5, gap=14)
callout(s, 7.30, 5.00, 5.25, 0.80, "三部分缺一，都不算接入完成。", size=12.5)
pagenum(s, 6)

# ---------- 7 五个关键对象 ----------

s = new_slide("五个关键对象，先把词对齐")
r1 = [
    ("设备 JSON", "用户提交的唯一文件：型号标识、实例名、连接字段、凭据引用、归属、共享范围。",
     "存在：owner 的用户数据表下"),
    ("型号模板", "平台维护的型号元数据：能力清单、限值、协议、驱动产物。",
     "存在：模板库（Git 为源，版本化）"),
    ("自检", "注册后的连通性验证，五项全绿才允许上线。",
     "判据：唯一上线标准"),
]
r2 = [
    ("operation（原子动作）", "单一、有界的动作：查状态、读温度、设波长、单次下发。带参数 schema，可被 MCP 直接调用。",
     "不依赖完整流程；只读不占锁，写入占实例锁"),
    ("procedure（完整流程）", "多步编排：确认参数 → 执行 → 等回调 → 出图。由设备子智能体承载，operation 是它的内部步骤。",
     "全程占用设备锁，失败可回滚"),
]
for i, (t, d, tag) in enumerate(r1):
    x = M + i * (3.853 + 0.22)
    box(s, x, 1.14, 3.853, 2.20, fill=CARD, line=LINE, radius=0.05)
    text(s, x + 0.24, 1.34, 3.3, 0.34, t, 12.5, True, INK)
    text(s, x + 0.24, 1.76, 3.35, 1.0, d, 9.5, False, MUTED, spacing=1.26)
    text(s, x + 0.24, 2.92, 3.35, 0.3, tag, 9, True, RED)
for i, (t, d, tag) in enumerate(r2):
    x = M + i * (5.88 + 0.24)
    box(s, x, 3.58, 5.88, 2.18, fill=CARD, line=LINE, radius=0.05)
    text(s, x + 0.26, 3.78, 5.2, 0.34, t, 12.5, True, INK)
    text(s, x + 0.26, 4.20, 5.35, 0.9, d, 9.5, False, MUTED, spacing=1.26)
    text(s, x + 0.26, 5.20, 5.35, 0.3, tag, 9, True, RED)
pagenum(s, 7)

# ---------- 8 用户旅程 ----------

s = new_slide("用户旅程：四步走到共享")
steps = [
    ("US-1", "用户输入", ["上传设备清单（批量）", "或选同型号自有设备"]),
    ("US-2", "注册与自检", ["设备 JSON 落库 → 模板校验", "laga / iot / 边缘三部分就绪", "五项自检全绿"]),
    ("US-3", "自有设备调度", ["原子调用：查状态 / 设参 / 单次下发", "完整流程：确认→执行→出图"]),
    ("US-4", "共享设备", ["开放给所有用户 / 好友", "可随时撤销，撤销即刻失效"]),
]
xs = [M, M + 3.08, M + 6.16, M + 9.24]
for i, (tag, t, its) in enumerate(steps):
    x = xs[i]
    box(s, x, 1.18, 2.62, 3.95, fill=CARD, line=LINE, radius=0.05)
    box(s, x, 1.18, 2.62, 0.08, fill=RED if i < 3 else GRAY, shape=MSO_SHAPE.RECTANGLE)
    text(s, x + 0.22, 1.38, 2.2, 0.3, tag, 10, True, RED if i < 3 else GRAY)
    text(s, x + 0.22, 1.70, 2.2, 0.4, t, 13, True, INK)
    bullets(s, x + 0.22, 2.26, 2.22, 2.6, its, size=9, gap=8, spacing=1.3)
    if i < 3:
        arrow(s, x + 2.68, 2.95, 0.32, 0.22)
callout(s, M, 5.42, CW, 0.72,
        "上线判据只有一条：三项注册就绪 + 五项自检全绿。任一不满足，都不算接入完成。")
pagenum(s, 8)

# ---------- 9 上线判据 ----------

s = new_slide("什么才算「接入完成」")
box(s, M, 1.16, 5.55, 3.95, fill=CARD, line=LINE, radius=0.05)
text(s, M + 0.30, 1.36, 4.9, 0.32, "三项注册就绪", 13.5, True, INK)
reg = [("laga", "实例级 LangGraph 工作流注册完成"),
       ("iot", "实例级网关服务注册完成"),
       ("边缘握手", "边缘组件与 iot 建连并首包握手")]
yy = 1.90
for name, d in reg:
    numdot(s, M + 0.30, yy, "✓", 0.30)
    text(s, M + 0.74, yy - 0.04, 1.1, 0.3, name, 11, True, INK)
    text(s, M + 1.86, yy - 0.04, 3.3, 0.4, d, 10, False, MUTED, spacing=1.2)
    yy += 1.02

box(s, 6.90, 1.16, 5.55, 3.95, fill=CARD, line=LINE, radius=0.05)
text(s, 7.20, 1.36, 4.9, 0.32, "五项自检全绿", 13.5, True, INK)
yy = 1.90
for c in ["设备可达", "平台连通", "凭据有效", "协议版本", "参数可接受"]:
    numdot(s, 7.20, yy, "✓", 0.28)
    text(s, 7.62, yy - 0.02, 3.2, 0.3, c, 10.5, False, INK)
    yy += 0.60

callout(s, M, 5.42, CW, 0.72,
        "自检是唯一上线判据：失败项停在对应状态（待自检 / 凭据失效 / 版本不匹配），给出可操作原因，不可跳过。")
pagenum(s, 9)

# ---------- 10 自检五项 ----------

s = new_slide("注册后自检：五项，逐项有失败出口")
rows = [
    ["检查项", "判定方式", "失败处理"],
    ["设备可达", "边缘能连到设备（串口 / 网络 / SDK 初始化）", "停在「待自检」，可重试"],
    ["平台连通", "边缘与 iot 握手成功、心跳正常", "提示检查网络 / 凭据"],
    ["凭据有效", "实例密钥 / 证书校验通过", "引导轮换凭据"],
    ["协议版本", "边缘驱动版本与型号模板声明匹配", "提示升级边缘组件"],
    ["参数可接受", "用最小只读操作试跑一次（如读状态）", "返回可读原因，不置在线"],
]
table(s, M, 1.16, CW, [0.16, 0.52, 0.32], rows, row_h=0.60, head_h=0.44, fsize=11)
bullets(s, M, 4.75, 5.7, 1.4, [
    ("唯一判据　", "五项全绿才置「在线」"),
    ("停在对应状态　", "不置在线、不吞错"),
], size=9.5, gap=6)
bullets(s, 6.85, 4.75, 5.6, 1.4, [
    ("可操作原因　", "每一项都有明确下一步"),
    ("不可跳过　", "自检不是走过场"),
], size=9.5, gap=6)
pagenum(s, 10)

# ---------- 11 归属与共享 ----------

s = new_slide("归属与共享：一把锁，四档可见性")
box(s, M, 1.14, 6.40, 3.95, fill=CARD, line=LINE, radius=0.05)
text(s, M + 0.28, 1.34, 5.8, 0.32, "共享四态（owner 选择，实时可撤销）", 12.5, True, INK)
scopes = [("关闭（默认）", "仅 owner 可见可用", GRAY),
          ("共享给实验室", "实验室成员可见并调度", RED),
          ("好友", "复用现有好友体系，选中可见", RED),
          ("全部用户", "全平台可见并调度", RED)]
yy = 1.86
for name, d, c in scopes:
    box(s, M + 0.30, yy + 0.05, 0.14, 0.14, fill=c, radius=0.5)
    text(s, M + 0.58, yy - 0.05, 1.9, 0.3, name, 10.5, True, INK)
    text(s, M + 2.48, yy - 0.05, 3.6, 0.3, d, 10, False, MUTED)
    yy += 0.80

box(s, 7.20, 1.14, 5.25, 3.95, fill=CARD, line=LINE, radius=0.05)
text(s, 7.48, 1.34, 4.7, 0.32, "三条规则", 12.5, True, INK)
bullets(s, 7.48, 1.84, 4.7, 3.0, [
    ("owner 唯一且不转移　", "对实例持有全部权限"),
    ("非 owner 只有两件事　", "只读属性 + 可调度；看不到凭据与快照"),
    ("撤销即刻失效　", "成员侧立刻不可见、不可调度"),
], size=9.5, gap=12, spacing=1.26)

callout(s, M, 5.32, CW, 0.80,
        "数据信任标记：测量类设备共享时记录来源与可信度（已人工核验 / 仅桥接核验）；实例锁：同一时刻仅一个任务，owner 也不例外。",
        size=10.5)
pagenum(s, 11)

# ---------- 12 整体架构（插入架构图） ----------

s = new_slide("整体架构：Agent / ADE 接入执行 / 边缘设备")
pics = s.shapes.add_picture(IMG, Inches(M), Inches(1.02), width=Inches(8.55))
text(s, M, 1.02 + 8.55 * 1024 / 1536 + 0.04, 8.5, 0.24,
     "图：三层结构 —— 主 Agent 规划、ADE 平台侧接入执行、边缘设备层", 8.5, False, MUTED, italic=True)

bullets(s, 9.35, 1.10, 3.2, 5.4, [
    ("一台设备　", "一个 ADE Server（平台侧 + 边缘侧）"),
    ("两条调用　", "任务委派（完整流程）/ MCP 原子操作（read / write）"),
    ("受信边界　", "平台侧受信；边缘组件位于用户不可信环境"),
    ("数据链路　", "网关 → QData → 数据湖，历史可回查"),
    ("本版增补　", "北向 MCP 与五项自检"),
], size=9.5, gap=10, spacing=1.22)
pagenum(s, 12)

# ---------- 13 型号模板 ----------

s = new_slide("型号模板：一个型号的全部事实")
groups = [
    ("身份", ["template_id", "model / manufacturer / category", "status / version", "trust_level"]),
    ("契约", ["schema：连接字段与范围", "capabilities：operation 清单", "limits：参数范围与安全限值（仅平台可写）"]),
    ("接入与产物", ["provision_profile：编排参数 / 鉴权 / 心跳", "edge_artifact：驱动产物 / 版本 / 环境"]),
]
for i, (t, its) in enumerate(groups):
    x = M + i * (3.853 + 0.22)
    box(s, x, 1.14, 3.853, 3.30, fill=CARD, line=LINE, radius=0.05)
    text(s, x + 0.24, 1.34, 3.2, 0.32, t, 13, True, INK)
    bullets(s, x + 0.24, 1.82, 3.35, 2.5, its, size=9, gap=9, spacing=1.26)
callout(s, M, 4.70, 5.88, 1.05,
        "唯一事实来源：表单渲染、参数校验、laga/iot 注册、边缘产物、MCP 工具 schema 都由它派生。", size=10.5)
callout(s, 6.67, 4.70, 5.88, 1.05,
        "扩充机制：人工适配完成一个新型号 → 新增一条模板 → 立即对全平台用户开放自助接入。",
        size=10.5, fill=CARD2, accent=GRAY)
pagenum(s, 13)

# ---------- 14 人工适配 ----------

s = new_slide("新型号怎么变成「可自助」")
steps = [
    ("1", "可研评估", "是否开放接口；判定数据获取型 / 控制型 / 需逆向"),
    ("2", "接口解析", "厂商 SDK / 文档 / 串口 / USB / 网络；必要时逆向"),
    ("3", "实现边缘组件", "桥接契约 + 驱动层，按 ADE 标准落地执行层"),
    ("4", "生成资产包", "型号模板 + 驱动（签名/灰度）+ 用例 + 指引"),
    ("5", "内部验证评审", "含安全与高危判定；控制类设备加护栏"),
    ("6", "注册为全新类型", "开放给用户自助接入，资产全平台复用"),
]
for i, (n, t, d) in enumerate(steps):
    col, row = i % 3, i // 3
    x = M + col * (3.853 + 0.22)
    y = 1.14 + row * 2.05
    box(s, x, y, 3.853, 1.75, fill=CARD, line=LINE, radius=0.05)
    numdot(s, x + 0.24, y + 0.22, n, 0.40)
    text(s, x + 0.78, y + 0.26, 2.85, 0.32, t, 12.5, True, INK)
    text(s, x + 0.24, y + 0.84, 3.35, 0.8, d, 9, False, MUTED, spacing=1.24)
callout(s, M, 5.40, CW, 0.72,
        "适配团队的两个指标：型号从需求到可自助接入的人天数；型号 → 自助覆盖率。")
pagenum(s, 14)

# ---------- 15 iot ----------

s = new_slide("iot：每实例一个网关，也是唯一对外端点")
cards4 = [
    ("设备鉴权", "实例标识 + 密钥；与边缘组件双向校验"),
    ("连接管理", "WebSocket 长连为主，HTTPS 轮询兜底"),
    ("指令与回执", "commandId + 超时 + 回执，断网缓存补传"),
    ("心跳与生命周期", "阈值来自模板；移除 / 吊销即时生效并级联回收"),
]
for i, (t, d) in enumerate(cards4):
    col, row = i % 2, i // 2
    x = M + col * (5.88 + 0.24)
    y = 1.14 + row * 1.55
    card(s, x, y, 5.88, 1.35, t, d, accent=RED, tsize=12.5, bsize=10)
callout(s, M, 4.55, CW, 0.66,
        "边缘组件的握手 / 心跳事件，是「等待边缘组件 → 在线」的唯一触发源。", size=11)
callout(s, M, 5.36, CW, 0.80,
        "本版增补：iot 同时是 MCP Server 宿主，tools 由型号模板的 capabilities 派生；只读直达，写入按实例锁与限值校验后下发。",
        size=10.5, fill=CARD2, accent=GRAY)
pagenum(s, 15)

# ---------- 16 laga ----------

s = new_slide("laga：接入编排，不是实验编排")
nodes = ["校验 / 解析", "注册 laga", "注册 iot", "下发边缘产物", "等待握手", "标记在线"]
nw, gap = 1.70, 0.24
x = M
for i, n in enumerate(nodes):
    box(s, x, 1.30, nw, 0.76, fill=CARD if i < 5 else RED, line=LINE, radius=0.05)
    text(s, x, 1.30, nw, 0.76, n, 10, True, INK if i < 5 else WHITE,
         PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    if i < 5:
        arrow(s, x + nw + 0.03, 1.57, gap - 0.06, 0.20)
    x += nw + gap
text(s, M, 2.14, 11.9, 0.26, "register_iot 幂等可重试；await_handshake 带超时", 9, False, MUTED, italic=True)

box(s, M, 2.70, 5.88, 1.40, fill=CARD, line=LINE, radius=0.05)
text(s, M + 0.24, 2.88, 5.4, 0.3, "失败路径", 11.5, True, RED)
text(s, M + 0.24, 3.24, 5.4, 0.7,
     "register_iot 失败 → rollback 撤销已注册项，幂等，不留半成品", 9.5, False, MUTED, spacing=1.24)
box(s, 6.67, 2.70, 5.88, 1.40, fill=CARD, line=LINE, radius=0.05)
text(s, 6.91, 2.88, 5.4, 0.3, "等待路径", 11.5, True, GRAY)
text(s, 6.91, 3.24, 5.4, 0.7,
     "握手超时 → 停留 awaiting_edge，用户装好边缘组件后自动续跑", 9.5, False, MUTED, spacing=1.24)
callout(s, M, 4.38, CW, 0.80,
        "职责边界（本版明确）：laga 只做接入编排（校验 → 注册 → 握手 → 自检 → 上线），不承担实验编排。", size=11)
pagenum(s, 16)

# ---------- 17 边缘组件 ----------

s = new_slide("边缘组件：唯一碰硬件的一层")
box(s, M, 1.14, 6.30, 4.90, fill=CARD, line=LINE, radius=0.05)
text(s, M + 0.28, 1.34, 5.7, 0.32, "角色与功能", 13, True, INK)
text(s, M + 0.28, 1.74, 5.75, 0.7,
     "一端连实物设备（厂商/标准/串口/USB/网络/SDK），一端连平台 iot；上行报数据、下行收指令。",
     9.5, False, MUTED, spacing=1.24)
bullets(s, M + 0.28, 2.50, 5.75, 3.2, [
    ("协议装载　", "按型号加载驱动清单"),
    ("连接维持　", "WS 主连 + 心跳"),
    ("双向转发　", "指令与数据"),
    ("本地队列　", "断网缓存、回执补传"),
    ("联调自检　", "设备可达 / 平台连通 / 凭据有效"),
], size=9.5, gap=9, spacing=1.24)

right = [("分发", "按 edge_artifact 版本化下发；代码签名 + 完整性校验，更新链可信。", RED),
         ("组成", "桥接内核（跨型号稳定）+ 驱动层（每型号可插拔、签名、灰度）。", RED),
         ("双路径执行", "原子指令直调驱动；流程按编排执行。共用一把锁、一套限值。", GRAY)]
yy = 1.14
for t, d, c in right:
    card(s, 7.10, yy, 5.35, 1.45, t, d, accent=c, tsize=12, bsize=9.5)
    yy += 1.62
text(s, 7.10, 6.12, 5.35, 0.3, "非目标：不开放源码级自定义协议。", 9, False, MUTED, italic=True)
pagenum(s, 17)

# ---------- 18 北向调用面 ----------

s = new_slide("北向调用面：operation 与 procedure 并存")
rows = [
    ["层", "暴露方式", "典型动作", "占锁", "承载"],
    ["operation\n（原子）", "MCP tools\n（tools/list +\ninputSchema）",
     "list_instances / get_state / get_last_result / get_capabilities / set_param / run_once",
     "只读不占\n写入占锁", "iot 直接承载\nMCP Server"],
    ["procedure\n（流程）", "设备子智能体\n（LangGraph）",
     "完整实验：确认参数 → 执行 → 等回调 → 出图",
     "全程占用", "复用现有"],
]
table(s, M, 1.14, CW, [0.13, 0.19, 0.43, 0.12, 0.13], rows, row_h=0.95, head_h=0.42, fsize=9)
pts = [
    ("只读不占锁　", "查询类走 P 级，不触发人审、不建租约"),
    ("写入仍受控　", "必占实例锁，限值在边缘校验，越界拒绝"),
    ("schema 由数据派生　", "来自模板 capabilities，不在代码里手写"),
    ("边界　", "operation 不编排、不重试、不推断"),
]
for i, (h, d) in enumerate(pts):
    col, row = i % 2, i // 2
    x = M + col * 6.05
    y = 4.42 + row * 0.95
    text(s, x, y, 5.8, 0.3, h, 10.5, True, INK)
    text(s, x, y + 0.31, 5.7, 0.3, d, 9.5, False, MUTED)
pagenum(s, 18)

# ---------- 19 安全五道闸 ----------

s = new_slide("安全五道闸：限值不在用户手里")
gates = [("1", "模板限值", "limits 仅平台可写"),
         ("2", "参数校验", "越界即拒，不进入指令"),
         ("3", "合成快照", "config_snapshot 不可变"),
         ("4", "实例锁", "同一时刻只有一个任务"),
         ("5", "自检 + 审计", "上线判据 + 全量操作日志")]
gw = (CW - 4 * 0.30) / 5
x = M
for i, (n, t, d) in enumerate(gates):
    box(s, x, 1.22, gw, 2.02, fill=CARD, line=LINE, radius=0.05)
    numdot(s, x + 0.20, 1.40, n, 0.38)
    text(s, x + 0.20, 1.94, gw - 0.38, 0.3, t, 11, True, INK)
    text(s, x + 0.20, 2.34, gw - 0.38, 0.7, d, 9, False, MUTED, spacing=1.24)
    if i < 4:
        arrow(s, x + gw + 0.02, 2.10, 0.26, 0.20)
    x += gw + 0.30

bullets(s, M, 3.62, 5.8, 1.7, [
    ("设备 JSON 只放参数　", "禁止脚本、外部引用、可执行逻辑"),
    ("能力与限值不进用户文件　", "用户改不到，也无从改"),
], size=9.5, gap=10)
bullets(s, 6.85, 3.62, 5.7, 1.7, [
    ("校验发生在设备动作之前　", "不是事后补救"),
    ("共享设备带信任标记　", "已人工核验 / 仅桥接核验"),
], size=9.5, gap=10)
callout(s, M, 5.36, CW, 0.78,
        "一句话：用户可以改连接参数，但改不到能力与限值 —— 因为限值根本不在他的文件里。", size=11.5)
pagenum(s, 19)

# ---------- 20 落地 ----------

s = new_slide("落地：新增什么，复用什么")
box(s, M, 1.14, 6.30, 3.90, fill=CARD, line=LINE, radius=0.05)
text(s, M + 0.28, 1.34, 5.7, 0.32, "新增模块", 13, True, INK)
bullets(s, M + 0.28, 1.82, 5.75, 3.0, [
    "Onboarding 服务（注册 / 进度 / 就绪协调）",
    "配置解析 · 清单解析 · 自检引擎",
    "型号模板库（版本化、Git 为源）",
    "laga 工作流、iot 网关（每实例动态）",
    "边缘组件（桥接内核 + 驱动层）",
    "北向 MCP 适配层（operation 工具）",
    "共享与权限组件",
    "人工适配作业台",
], size=9.5, gap=6, spacing=1.2)

box(s, 7.10, 1.14, 5.35, 3.90, fill=CARD, line=LINE, radius=0.05)
text(s, 7.38, 1.34, 4.7, 0.32, "复用现有", 13, True, INK)
bullets(s, 7.38, 1.82, 4.7, 3.0, [
    "实验编排 / 设备子智能体调度",
    "消息中心（通知与告警）",
    "用户 / 好友 / 实验室体系",
    "实验页设备库与调试能力",
], size=10, gap=10)

callout(s, M, 5.28, CW, 0.82,
        "建议评审确认：① 自检作为唯一上线判据是否够用　② 边缘组件的签名与灰度节奏　③ 共享设备的数据可信度口径",
        size=10.5, fill=CARD2, accent=GRAY)
pagenum(s, 20)

# ---------- 21 请评审确认 ----------

s = new_slide("请评审确认的三件事")
asks = [("①", "上线判据", "三项注册 + 五项自检是否足够作为唯一标准"),
        ("②", "双路径", "operation / procedure 并存的边界是否清晰"),
        ("③", "参数与程序分离", "一份设备 JSON + 平台型号模板是否可落地")]
yy = 1.45
for n, t, d in asks:
    text(s, M, yy, 0.5, 0.45, n, 20, True, RED)
    text(s, M + 0.62, yy + 0.02, 3.0, 0.4, t, 15, True, INK)
    text(s, M + 3.80, yy + 0.04, 8.0, 0.4, d, 12, False, MUTED)
    box(s, M, yy + 0.62, CW, 0.02, fill=LINE, shape=MSO_SHAPE.RECTANGLE)
    yy += 1.28
callout(s, M, 5.55, CW, 0.80,
        "接入我的设备 · 设计方案 v1.3.1 · 2026-12-09　｜　本稿为评审稿，结论以评审意见为准。",
        size=10.5, fill=CARD2, accent=GRAY)
pagenum(s, 21)

# ---------- 尾页移到最后 ----------

sldIdLst.remove(closing_id)
sldIdLst.append(closing_id)

# 重排后按顺序重命名 slide 部件，避免与残留部件重名
from pptx.opc.packuri import PackURI
for i, sldId in enumerate(list(sldIdLst), 1):
    prs.part.related_part(sldId.rId).partname = PackURI("/ppt/slides/slide%d.xml" % i)

prs.save(OUT)
print("saved:", OUT, "| slides:", len(prs.slides))
