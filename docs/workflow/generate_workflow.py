# -*- coding: utf-8 -*-
"""
Sinh sơ đồ workflow 6 bước (phạm vi mức 2, theo agent.md) ra 2 định dạng
từ CÙNG một bố cục:
  - workflow.drawio : mở và sửa bằng draw.io / diagrams.net
  - workflow.svg    : ảnh vector, dùng để xuất PNG nhúng báo cáo

Chạy:   python generate_workflow.py
Xuất PNG (2x) bằng Edge/Chrome headless: xem render_png.ps1
"""
import os
from xml.sax.saxutils import escape, quoteattr

OUT = os.path.dirname(os.path.abspath(__file__))

W = 1400
FONT = "Segoe UI, Arial, sans-serif"
FS, LH, PAD = 14, 19, 12

INK, MUTED = "#1F2328", "#57606A"
SUP, SUP_BG = "#2F64C8", "#EAF1FD"
KHO, KHO_BG = "#25864C", "#E9F7EE"
CHN, CHN_BG = "#6B48B8", "#F4EFFC"
GRAY = "#6B7280"

STATE = {
    "Created":               ("#DCE8FB", "#2F64C8"),
    "Received":              ("#FDEFD3", "#B7791F"),
    "ReplacementProposed":   ("#FDE4D3", "#C05621"),
    "ReplacementAccepted":   ("#ECE3FB", "#6B48B8"),
    "ReplacementDispatched": ("#D7F2F0", "#1F7F78"),
    "Closed":                ("#D8F3DF", "#1E7B3C"),
    "PartialShortage":       ("#FBDADA", "#B42318"),
}
BADGE = {"I1": "#0E7490", "I2": "#6B48B8", "I3": "#B45309"}

# kind -> (font size, line height, bold, color or None=node color)
KINDS = {
    "title": (24, 32, True, INK),
    "h":     (15, LH, True, None),
    "b":     (14, LH, True, None),
    "n":     (14, LH, False, INK),
    "m":     (14, LH, False, MUTED),
    "s":     (12, 16, False, MUTED),
    "sb":    (12, 16, True, INK),
    "hs":    (12, 16, False, None),   # dòng phụ dùng màu của ô (tiêu đề làn, trạng thái)
}

nodes, edges = [], []


def node(id, x, y, w, h, lines=(), fill="none", stroke="none", sw=1.6, dash=False,
         rx=8, align="left", valign="top", pad=PAD, color=INK, parent=None, z=None):
    n = dict(id=id, x=x, y=y, w=w, h=h, lines=list(lines), fill=fill, stroke=stroke, sw=sw,
             dash=dash, rx=rx, align=align, valign=valign, pad=pad, color=color, parent=parent)
    if z is None:
        nodes.append(n)
    else:
        nodes.insert(z, n)
    return n


def box_h(lines, pad=PAD):
    return 2 * pad + sum(KINDS[k][1] for _, k in lines)


def edge(id, src=None, tgt=None, ex=None, ey=None, nx=None, ny=None, pts=(), style="signed",
         p0=None, p1=None):
    edges.append(dict(id=id, src=src, tgt=tgt, ex=ex, ey=ey, nx=nx, ny=ny, pts=list(pts),
                      style=style, p0=p0, p1=p1))


def badges(box, names):
    for i, nm in enumerate(reversed(names)):
        bx = box["x"] + box["w"] - 10 - 34 * (i + 1) + 4
        node(f'{box["id"]}_{nm}', bx, box["y"] + 9, 30, 20, [(nm, "sb")], fill=BADGE[nm],
             stroke=BADGE[nm], sw=1, rx=4, align="center", valign="middle", pad=0,
             color="#FFFFFF", parent=box["id"])


# ------------------------------------------------------------------ bố cục
SX, SW = 40, 320     # nhà cung cấp (off-chain)
CX, CW = 470, 460    # smart contract (on-chain)
KX, KW = 1040, 320   # kho nhận (off-chain)
MAIN_C = 610         # trục chính của chuỗi trạng thái
SIDE_C = 830         # nhánh kết thúc bên phải
PILL_W, SIDE_W, PILL_H = 200, 190, 44

node("title", 30, 18, 1340, 64, [
    ("Workflow đối soát số lượng giao hàng · 6 bước (phạm vi mức 2)", "title"),
    ("Nhóm BIGBANG · IS355 · Path A: bước 1–2 (2 giao dịch) · Path B: bước 1–6 (6 giao dịch)", "m"),
], pad=0)

HEAD_Y, HEAD_H = 96, 54
for id, x, w, col, t1, t2 in [
    ("hdr_sup", SX, SW, SUP, "NHÀ CUNG CẤP", "off-chain · lập, ký, lưu chứng từ xuất"),
    ("hdr_chn", CX, CW, CHN, "SMART CONTRACT (Vyper)", "on-chain · kiểm tra, ghi số liệu và trạng thái"),
    ("hdr_kho", KX, KW, KHO, "KHO NHẬN", "off-chain · kiểm đếm, ký, lưu biên bản nhận"),
]:
    node(id, x, HEAD_Y, w, HEAD_H, [(t1, "h"), (t2, "hs")], fill=col, stroke=col, rx=6,
         align="center", valign="middle", pad=0, color="#FFFFFF")

SIGNED_SUP = [
    "Kiểm tra", "• caller = signer = nhà cung cấp", "• chữ ký EIP-712, nonce, deadline"]
SIGNED_KHO = [
    "Kiểm tra", "• caller = signer = kho nhận của phiếu", "• chữ ký EIP-712, nonce, deadline"]
UNSIGNED = "Kiểm tra (không chữ ký, chỉ kiểm tra vai trò)"

steps = [
    dict(side="sup", tx="signed", badges=["I2", "I3"],
         actor=[("① Khai xuất ban đầu", "h"), ("Lập phiếu xuất kho (JSON)", "n"),
                ("docHash = keccak256(JSON chuẩn hóa)", "n"),
                ("Ký EIP-712 DeliveryDispatch", "b"),
                ("deliveryId, receiver, itemCode,", "m"),
                ("shippedQty, docHash, nonce, deadline", "m"),
                ("Lưu: JSON gốc tại ERP nhà cung cấp", "n")],
         chain=["createDeliveryWithSig()"] + SIGNED_SUP + ["• deliveryId chưa tồn tại, shippedQty > 0", "Ghi on-chain",
                "shippedQty, receiver, itemCode, dispatchDocHash"],
         main=("Created", None)),
    dict(side="kho", tx="signed", badges=["I1", "I2", "I3"],
         actor=[("② Xác nhận nhận ban đầu", "h"), ("Kiểm đếm, lập biên bản nhận (JSON)", "n"),
                ("docHash = keccak256(JSON chuẩn hóa)", "n"),
                ("Ký EIP-712 ReceivingReport", "b"),
                ("deliveryId, receivedQty, round = 1,", "m"), ("docHash, nonce, deadline", "m"),
                ("Lưu: JSON gốc tại kho nhà máy", "n")],
         chain=["confirmReceiptWithSig()"] + SIGNED_KHO + ["• trạng thái = Created", "• 0 ≤ receivedQty ≤ shippedQty",
                "Ghi on-chain", "receivedQty, receiptDocHashes[0]", "thiếu ban đầu = shippedQty − receivedQty"],
         main=("Received", "thiếu ban đầu > 0"),
         sidepill=("Closed", "Path A · 2 giao dịch", "thiếu = 0")),
    dict(side="sup", tx="unsigned", badges=["I1"],
         actor=[("③ Đề xuất giao bù", "h"), ("Lập đề xuất bù (JSON) → docHash", "n"),
                ("Không ký EIP-712", "b"),
                ("Gửi: deliveryId, proposedQty, docHash", "n"),
                ("proposedQty = toàn bộ thiếu ban đầu", "m")],
         chain=["proposeReplacement()", UNSIGNED, "• caller = nhà cung cấp của phiếu",
                "• trạng thái = Received, chưa dùng đợt bù", "• proposedQty = thiếu ban đầu",
                "Ghi on-chain", "proposedReplacementQty, proposalDocHash"],
         main=("ReplacementProposed", None)),
    dict(side="kho", tx="unsigned", badges=[],
         actor=[("④ Chấp nhận giao bù", "h"), ("Không ký EIP-712", "b"),
                ("Gửi giao dịch: deliveryId", "n"), ("chấp nhận đúng đề xuất của phiếu", "m")],
         chain=["acceptReplacement()", UNSIGNED, "• caller = kho nhận của phiếu",
                "• trạng thái = ReplacementProposed", "Ghi on-chain", "chấp nhận proposedReplacementQty"],
         main=("ReplacementAccepted", None)),
    dict(side="sup", tx="signed", badges=["I2", "I3"],
         actor=[("⑤ Xác nhận xuất bù", "h"), ("Lập phiếu xuất bù (JSON)", "n"),
                ("docHash = keccak256(JSON chuẩn hóa)", "n"),
                ("Ký EIP-712 ReplacementDispatch", "b"),
                ("deliveryId, dispatchedQty, round = 2,", "m"),
                ("docHash, nonce, deadline", "m"),
                ("Lưu: JSON gốc tại ERP nhà cung cấp", "n")],
         chain=["dispatchReplacementWithSig()"] + SIGNED_SUP + ["• trạng thái = ReplacementAccepted",
                "• dispatchedQty = proposedReplacementQty", "Ghi on-chain",
                "dispatchedReplacementQty, dispatchReplacementDocHash"],
         main=("ReplacementDispatched", None)),
    dict(side="kho", tx="signed", badges=["I1", "I2", "I3"],
         actor=[("⑥ Xác nhận thực nhận bù", "h"), ("Kiểm đếm, lập biên bản nhận bù (JSON)", "n"),
                ("docHash = keccak256(JSON chuẩn hóa)", "n"),
                ("Ký EIP-712 ReplacementReceipt", "b"),
                ("deliveryId, actualReceivedQty,", "m"), ("round = 2, docHash, nonce, deadline", "m"),
                ("Lưu: JSON gốc tại kho nhà máy", "n")],
         chain=["confirmReplacementReceiptWithSig()"] + SIGNED_KHO + ["• trạng thái = ReplacementDispatched",
                "• 0 ≤ actualReceivedQty ≤ dispatchedReplacementQty", "Ghi on-chain",
                "confirmedReplacementQty, receiptDocHashes[1]", "thiếu còn lại = xuất − nhận − nhận bù"],
         main=("Closed", "thiếu còn lại = 0", "Path B · 6 giao dịch"),
         sidepill=("PartialShortage", "còn thiếu, phiếu vẫn mở", "thiếu còn lại > 0")),
]


def chain_lines(raw):
    out = []
    for t in raw:
        k = "h" if t.endswith("()") else "b" if (t.startswith("Kiểm tra") or t == "Ghi on-chain") else "n"
        out.append((t, k))
    return out


def pill(id, x, y, w, state, sub=None):
    fill, stroke = STATE[state]
    lines = [(state, "b")] + ([(sub, "hs")] if sub else [])
    return node(id, x, y, w, PILL_H, lines, fill=fill, stroke=stroke, sw=1.8, rx=22,
                align="center", valign="middle", pad=0, color=stroke)


ARROW_Y = 36
y = HEAD_Y + HEAD_H + 22
prev_pill = None
for i, s in enumerate(steps, start=1):
    clines = chain_lines(s["chain"])
    ch = box_h(clines)
    ah = box_h(s["actor"])
    c = node(f"c{i}", CX, y, CW, ch, clines, fill="#FFFFFF", stroke=CHN, color=CHN)
    badges(c, s["badges"])
    if s["side"] == "sup":
        a = node(f"a{i}", SX, y, SW, ah, s["actor"], fill="#FFFFFF", stroke=SUP, color=SUP)
        edge(f"tx{i}", a["id"], c["id"], 1, ARROW_Y / ah, 0, ARROW_Y / ch, style=s["tx"])
        lx = SX + SW
    else:
        a = node(f"a{i}", KX, y, KW, ah, s["actor"], fill="#FFFFFF", stroke=KHO, color=KHO)
        edge(f"tx{i}", a["id"], c["id"], 0, ARROW_Y / ah, 1, ARROW_Y / ch, style=s["tx"])
        lx = CX + CW
    txt = ("gửi tx", "+ chữ ký") if s["tx"] == "signed" else ("gửi tx", "không ký")
    node(f"txl{i}", lx, y + ARROW_Y - 36, 110, 32, [(txt[0], "sb"), (txt[1], "s")],
         align="center", pad=0)

    if prev_pill:
        edge(f"ch{i}", prev_pill["id"], c["id"], 0.5, 1, (MAIN_C - CX) / CW, 0, style="chain")

    py = y + ch + 36
    main = s["main"]
    mp = pill(f"p{i}", MAIN_C - PILL_W / 2, py, PILL_W, main[0], main[2] if len(main) > 2 else None)
    edge(f"r{i}", c["id"], mp["id"], (MAIN_C - CX) / CW, 1, 0.5, 0, style="chain")
    if main[1]:
        node(f"rl{i}", MAIN_C - 150, py - 27, 144, 18, [(main[1], "s")], align="right", pad=0)
    bottom = py + PILL_H
    if "sidepill" in s:
        st, sub, lab = s["sidepill"]
        sp = pill(f"sp{i}", SIDE_C - SIDE_W / 2, py, SIDE_W, st, sub)
        edge(f"rs{i}", c["id"], sp["id"], (SIDE_C - CX) / CW, 1, 0.5, 0, style="chain")
        node(f"rsl{i}", SIDE_C - 150, py - 27, 144, 18, [(lab, "s")], align="right", pad=0)
        if st == "PartialShortage":
            nl = [("Ca S21: chuyển theo dõi thủ công", "s"), ("Đề xuất bù lần 2 → revert (NEG-11)", "s")]
            node("note_ps", SIDE_C - SIDE_W / 2, py + PILL_H + 10, SIDE_W, box_h(nl, 8), nl,
                 fill="#FFFFFF", stroke=STATE["PartialShortage"][1], sw=1.2, dash=True, rx=6,
                 align="center", pad=8)
            bottom = py + PILL_H + 10 + box_h(nl, 8)
    prev_pill = mp
    y = max(bottom + 30, y + ah + 24)

LANE_TOP, LANE_END = HEAD_Y - 6, y - 4
# nền làn (chèn xuống dưới cùng)
node("lane_kho", KX - 10, LANE_TOP, KW + 20, LANE_END - LANE_TOP, fill=KHO_BG, stroke=KHO_BG, rx=10, z=0)
node("lane_chn", CX - 10, LANE_TOP, CW + 20, LANE_END - LANE_TOP, fill=CHN_BG, stroke=CHN, sw=2,
     dash=True, rx=10, z=0)
node("lane_sup", SX - 10, LANE_TOP, SW + 20, LANE_END - LANE_TOP, fill=SUP_BG, stroke=SUP_BG, rx=10, z=0)

# ------------------------------------------------------------------ chân trang
yf = LANE_END + 26
imp = [
    ("I1", "Đối chiếu và đóng phiếu theo số thực nhận",
     "baseline: ghi số xuất, số nhận và đóng phiếu thủ công"),
    ("I2", "Xác minh khai báo bằng EIP-712",
     "baseline: chỉ xác thực theo địa chỉ gửi giao dịch"),
    ("I3", "Gắn hash chứng từ với khai báo đã ký",
     "baseline: lưu mã tham chiếu chứng từ, không gắn với chữ ký"),
]
ih = 44 + 28 * len(imp)
node("imp_bg", 30, yf, 1340, ih, fill="#FFFFFF", stroke="#D0D7DE", sw=1.2, rx=8)
node("imp_t", 46, yf + 12, 900, 22,
     [("Cải tiến được đánh giá (ký hiệu ở góc các ô contract)", "b")], pad=0, color=INK)
for k, (nm, t, base) in enumerate(imp):
    ry = yf + 42 + 28 * k
    node(f"imp_b{k}", 46, ry, 30, 20, [(nm, "sb")], fill=BADGE[nm], stroke=BADGE[nm], sw=1, rx=4,
         align="center", valign="middle", pad=0, color="#FFFFFF")
    node(f"imp_x{k}", 88, ry + 1, 1260, 20, [(f"{t} — {base}", "n")], pad=0)

yr = yf + ih + 16
rules = [("Quy tắc chung", "b"),
         ("• Kiểm tra sai → revert; trạng thái và số liệu giữ nguyên", "n"),
         ("• nonce chỉ được đánh dấu đã dùng khi giao dịch thành công", "n"),
         ("• Số xuất và số nhận ban đầu không đổi sau khi đã ghi", "n"),
         ("• Tối đa 1 đợt bù; bên ký đồng thời là bên gửi giao dịch", "n"),
         ("• Chỉ hash lên chain; JSON gốc lưu tại bên lập chứng từ", "n"),
         ("• Phiếu đã Closed không thể sửa", "n")]
rh = max(box_h(rules, 14), 46 + 26 * 5 + 12)   # cao bằng ô Ký hiệu (5 dòng)
node("rules", 30, yr, 660, rh, rules, fill="#FFFFFF", stroke="#D0D7DE", sw=1.2, pad=14, color=INK)

node("leg_bg", 710, yr, 660, rh, fill="#FFFFFF", stroke="#D0D7DE", sw=1.2, rx=8)
node("leg_t", 724, yr + 14, 300, 20, [("Ký hiệu", "b")], pad=0, color=INK)
legend = [
    ("signed", "Giao dịch kèm chữ ký EIP-712 (bước ①, ②, ⑤, ⑥)"),
    ("unsigned", "Giao dịch chỉ kiểm tra vai trò, không ký (bước ③, ④)"),
    ("chain", "Ghi trạng thái / chuyển sang bước kế tiếp"),
    ("onchain", "Vùng on-chain; hai bên là off-chain"),
    ("pill", "Trạng thái phiếu sau bước"),
]
for k, (kind, t) in enumerate(legend):
    ly = yr + 46 + 26 * k
    if kind in ("signed", "unsigned", "chain"):
        edge(f"leg_e{k}", style=kind, p0=(726, ly + 9), p1=(800, ly + 9))
    elif kind == "onchain":
        node(f"leg_s{k}", 726, ly, 74, 18, fill=CHN_BG, stroke=CHN, sw=2, dash=True, rx=4)
    else:
        node(f"leg_s{k}", 726, ly - 1, 74, 20, [("Created", "sb")], fill=STATE["Created"][0],
             stroke=STATE["Created"][1], sw=1.4, rx=10, align="center", valign="middle", pad=0,
             color=STATE["Created"][1])
    node(f"leg_x{k}", 814, ly, 540, 20, [(t, "n")], pad=0)

yn = yr + rh + 12
node("foot", 30, yn, 1340, 20, [(
    "Tên hàm, trạng thái và kiểu EIP-712 theo fixture v3.0.1-level2 (fixture_interface.json, eip712_schemas.json). "
    "Tên trường lưu trữ theo data dictionary v3.0.1; chờ đối chiếu ABI biên dịch.", "s")], pad=0)
H = yn + 34


# ------------------------------------------------------------------ xuất SVG
EDGE_STYLE = {
    "signed":   dict(color=INK, sw=2.2, dash=None, marker="mInk"),
    "unsigned": dict(color=INK, sw=2.2, dash="8 5", marker="mInk"),
    "chain":    dict(color=GRAY, sw=1.6, dash=None, marker="mGray"),
}
by_id = {n["id"]: n for n in nodes}


def anchor(n, fx, fy):
    return (n["x"] + fx * n["w"], n["y"] + fy * n["h"])


def edge_points(e):
    if e["src"]:
        p0 = anchor(by_id[e["src"]], e["ex"], e["ey"])
        p1 = anchor(by_id[e["tgt"]], e["nx"], e["ny"])
    else:
        p0, p1 = e["p0"], e["p1"]
    return [p0] + e["pts"] + [p1]


def svg_text(n):
    out = []
    lines = n["lines"]
    total = sum(KINDS[k][1] for _, k in lines)
    if n["valign"] == "middle":
        top = n["y"] + (n["h"] - total) / 2
    else:
        top = n["y"] + n["pad"]
    if n["align"] == "center":
        tx, anchor_ = n["x"] + n["w"] / 2, "middle"
    elif n["align"] == "right":
        tx, anchor_ = n["x"] + n["w"] - n["pad"], "end"
    else:
        tx, anchor_ = n["x"] + n["pad"], "start"
    cy = top
    for t, k in lines:
        fs, lh, bold, col = KINDS[k]
        col = col or n["color"]
        base = cy + (lh + fs * 0.72) / 2
        out.append(f'<text x="{tx:.1f}" y="{base:.1f}" font-size="{fs}" '
                   f'font-weight="{"700" if bold else "400"}" fill="{col}" '
                   f'text-anchor="{anchor_}">{escape(t)}</text>')
        cy += lh
    return out


def to_svg():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H:.0f}" '
         f'viewBox="0 0 {W} {H:.0f}" font-family="{FONT}">',
         '<defs>',
         f'<marker id="mInk" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
         f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>',
         f'<marker id="mGray" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
         f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{GRAY}"/></marker>',
         '</defs>',
         f'<rect x="0" y="0" width="{W}" height="{H:.0f}" fill="#FFFFFF"/>']
    # vẽ nền làn, rồi cạnh, rồi các ô (để mũi tên không đè lên chữ)
    lanes = [n for n in nodes if n["id"].startswith("lane_")]
    others = [n for n in nodes if not n["id"].startswith("lane_")]

    def rect(n):
        if n["fill"] == "none" and n["stroke"] == "none":
            return []
        d = ' stroke-dasharray="7 5"' if n["dash"] else ""
        return [f'<rect x="{n["x"]:.1f}" y="{n["y"]:.1f}" width="{n["w"]:.1f}" height="{n["h"]:.1f}" '
                f'rx="{n["rx"]}" fill="{n["fill"]}" stroke="{n["stroke"]}" stroke-width="{n["sw"]}"{d}/>']

    for n in lanes:
        o += rect(n)
    def draw_edge(e):
        st = EDGE_STYLE[e["style"]]
        pts = edge_points(e)
        path = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
        d = f' stroke-dasharray="{st["dash"]}"' if st["dash"] else ""
        o.append(f'<path d="{path}" fill="none" stroke="{st["color"]}" stroke-width="{st["sw"]}"{d} '
                 f'marker-end="url(#{st["marker"]})"/>')

    for e in edges:
        if not e["id"].startswith("leg_"):
            draw_edge(e)
    for n in others:
        o += rect(n)
        o += svg_text(n)
    for e in edges:
        if e["id"].startswith("leg_"):
            draw_edge(e)
    o.append("</svg>")
    return "\n".join(o)


# ------------------------------------------------------------------ xuất draw.io
def html_value(n):
    parts = []
    for t, k in n["lines"]:
        fs, lh, bold, col = KINDS[k]
        col = col or n["color"]
        s = f'<span style="font-size:{fs}px;color:{col};{"font-weight:bold;" if bold else ""}">{escape(t)}</span>'
        parts.append(s)
    if not parts:
        return ""
    lh = KINDS[n["lines"][0][1]][1]
    return f'<div style="line-height:{lh}px">' + "<br>".join(parts) + "</div>"


def drawio_style_node(n):
    s = ["html=1", "whiteSpace=wrap", f"fontFamily=Segoe UI", f"fontSize={FS}",
         f"align={n['align']}", f"verticalAlign={n['valign']}", "absoluteArcSize=1",
         f"arcSize={n['rx'] * 2}", "rounded=1" if n["rx"] else "rounded=0",
         f"fillColor={n['fill']}", f"strokeColor={n['stroke']}", f"strokeWidth={n['sw']}",
         f"spacing=0", f"spacingLeft={n['pad']}", f"spacingRight={n['pad']}",
         f"spacingTop={max(n['pad'] - 2, 0)}"]
    if n["dash"]:
        s.append("dashed=1;dashPattern=7 5")
    if n["id"].startswith("lane_") or n["id"].endswith("_bg"):
        s.append("movable=1;container=0")
    return ";".join(s) + ";"


def drawio_style_edge(e):
    st = EDGE_STYLE[e["style"]]
    s = ["html=1", "rounded=0", "edgeStyle=orthogonalEdgeStyle", "endArrow=block", "endFill=1",
         "endSize=7", f"strokeColor={st['color']}", f"strokeWidth={st['sw']}"]
    if st["dash"]:
        s.append("dashed=1;dashPattern=8 5")
    if e["src"]:
        s += [f"exitX={e['ex']:.4f}", f"exitY={e['ey']:.4f}", "exitDx=0", "exitDy=0",
              f"entryX={e['nx']:.4f}", f"entryY={e['ny']:.4f}", "entryDx=0", "entryDy=0"]
    return ";".join(s) + ";"


def to_drawio():
    o = ['<mxfile host="generate_workflow.py">',
         '<diagram id="workflow6" name="Workflow 6 bước">',
         f'<mxGraphModel dx="{W}" dy="{H:.0f}" grid="1" gridSize="10" guides="1" tooltips="1" '
         f'connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{W}" '
         f'pageHeight="{H:.0f}" background="#FFFFFF" math="0" shadow="0">',
         '<root>', '<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    lanes = [n for n in nodes if n["id"].startswith("lane_")]
    others = [n for n in nodes if not n["id"].startswith("lane_")]

    def cell(n):
        par = n["parent"] or "1"
        x, y = n["x"], n["y"]
        if n["parent"]:
            p = by_id[n["parent"]]
            x, y = x - p["x"], y - p["y"]
        return (f'<mxCell id={quoteattr(n["id"])} value={quoteattr(html_value(n))} '
                f'style={quoteattr(drawio_style_node(n))} vertex="1" parent="{par}">'
                f'<mxGeometry x="{x:.1f}" y="{y:.1f}" width="{n["w"]:.1f}" height="{n["h"]:.1f}" '
                f'as="geometry"/></mxCell>')

    def ecell(e):
        attrs = f'source="{e["src"]}" target="{e["tgt"]}" ' if e["src"] else ""
        geo = '<mxGeometry relative="1" as="geometry">'
        if not e["src"]:
            geo += (f'<mxPoint x="{e["p0"][0]}" y="{e["p0"][1]}" as="sourcePoint"/>'
                    f'<mxPoint x="{e["p1"][0]}" y="{e["p1"][1]}" as="targetPoint"/>')
        if e["pts"]:
            geo += '<Array as="points">' + "".join(
                f'<mxPoint x="{x}" y="{y}"/>' for x, y in e["pts"]) + "</Array>"
        geo += "</mxGeometry>"
        return (f'<mxCell id={quoteattr(e["id"])} value="" style={quoteattr(drawio_style_edge(e))} '
                f'edge="1" parent="1" {attrs}>{geo}</mxCell>')

    for n in lanes:
        o.append(cell(n))
    o += [ecell(e) for e in edges if not e["id"].startswith("leg_")]
    o += [cell(n) for n in others]
    o += [ecell(e) for e in edges if e["id"].startswith("leg_")]
    o += ["</root>", "</mxGraphModel>", "</diagram>", "</mxfile>"]
    return "\n".join(o)


if __name__ == "__main__":
    with open(os.path.join(OUT, "workflow.svg"), "w", encoding="utf-8") as f:
        f.write(to_svg())
    with open(os.path.join(OUT, "workflow.drawio"), "w", encoding="utf-8") as f:
        f.write(to_drawio())
    print(f"OK  {W}x{H:.0f}  ->  workflow.svg, workflow.drawio")
