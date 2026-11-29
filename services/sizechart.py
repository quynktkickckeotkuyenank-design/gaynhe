"""Bảng size (quần áo / nón / giày / tùy chỉnh): lưu dạng JSON riêng cho từng sản phẩm.
Cấu trúc: {"type","note","tables":[{"title","unit","columns":[...],"rows":[[...],...]}]}"""
import json

MAX_TABLES, MAX_COLS, MAX_ROWS = 6, 15, 40
B = lambda cols, rows: {"title": "", "unit": "cm", "columns": cols, "rows": rows}
PRESETS = {  # mẫu khởi tạo — số liệu để trống cho admin tự nhập
    "clothes": {"type": "clothes", "note": "", "tables": [
        {**B(["Size", "Vòng ngực", "Vòng eo", "Vòng mông", "Chiều dài áo", "Chiều dài quần", "Chiều rộng vai"], [[s, "", "", "", "", "", ""] for s in ("S", "M", "L", "XL")]), "title": "Bảng số đo"},
        {**B(["Chiều cao", "40–45kg", "45–50kg", "50–55kg", "55–60kg"], [["150–155", "", "", "", ""], ["155–160", "", "", "", ""]]), "title": "Gợi ý size theo chiều cao và cân nặng", "unit": ""}]},
    "hat": {"type": "hat", "note": "", "tables": [{**B(["Size", "Vòng đầu (cm)", "Đường kính (cm)", "Độ rộng vành (cm)"], [["Free size", "", "", ""]]), "title": "Bảng size nón / mũ"}]},
    "shoes": {"type": "shoes", "note": "", "tables": [{**B(["Size giày", "Chiều dài bàn chân (cm)", "Chiều rộng bàn chân (cm)"], [["36", "", ""], ["37", "", ""]]), "title": "Bảng size giày dép"}]},
    "custom": {"type": "custom", "note": "", "tables": [{**B(["Size", "Thông số 1"], [["", ""]]), "title": "Bảng size", "unit": ""}]},
}

def validate(raw):
    """Kiểm tra dữ liệu admin gửi lên; sai định dạng thì ném ValueError. Trả về dict đã làm sạch."""
    try:
        d = json.loads(raw)
    except (TypeError, ValueError):
        raise ValueError("Dữ liệu bảng size không hợp lệ")
    if not isinstance(d, dict):
        raise ValueError("Dữ liệu bảng size không hợp lệ")
    out = {"type": str(d.get("type", "custom"))[:20], "note": str(d.get("note", ""))[:300], "tables": []}
    for t in (d.get("tables") or [])[:MAX_TABLES]:
        if not isinstance(t, dict):
            continue
        cols = [str(c)[:40] for c in (t.get("columns") or [])[:MAX_COLS]]
        if not cols:
            continue
        rows = [[str(x)[:40] for x in (list(r) + [""] * len(cols))[:len(cols)]] for r in (t.get("rows") or [])[:MAX_ROWS] if isinstance(r, list)]
        out["tables"].append({"title": str(t.get("title", ""))[:80], "unit": str(t.get("unit", ""))[:20], "columns": cols, "rows": rows})
    return out

def load(raw):
    try:
        return validate(raw) if raw else None
    except ValueError:
        return None

def for_display(chart):
    """Bản cho khách: bỏ hàng trống và các cột không được nhập (trừ cột đầu); không còn bảng nào thì trả None."""
    if not chart:
        return None
    tables = []
    for t in chart["tables"]:
        rows = [r for r in t["rows"] if any(c.strip() for c in r)]
        keep = [0] + [j for j in range(1, len(t["columns"])) if any(r[j].strip() for r in rows)]
        if rows and len(keep) > 1 or rows and len(t["columns"]) == 1:
            tables.append({"title": t["title"], "unit": t["unit"], "columns": [t["columns"][j] for j in keep], "rows": [[r[j] for j in keep] for r in rows]})
    return {"note": chart["note"], "tables": tables} if tables else None
