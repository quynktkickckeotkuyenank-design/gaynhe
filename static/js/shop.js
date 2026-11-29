// Nút +/- số lượng và đổi ảnh sản phẩm
document.addEventListener("click", e => {
  const d = e.target.dataset.d;
  if (d) { const i = e.target.parentNode.querySelector("input"); i.value = Math.max(1, Math.min(99, (+i.value || 1) + +d)); }
  if (e.target.dataset.big) document.getElementById("big").src = e.target.dataset.big;
});
// ===== Popup lưu ý: hiện 1 lần mỗi lượt vào web, đọc xong tắt được, bấm "Lưu ý mua hàng" để xem lại =====
(function () {
  const m = document.getElementById("rulesModal"); if (!m) return;
  const close = () => { m.classList.remove("open"); try { sessionStorage.setItem("rules_seen", "1"); } catch (e) {} };
  m.querySelectorAll("[data-close]").forEach(b => b.onclick = close);
  m.onclick = e => { if (e.target === m) close(); };
  document.getElementById("rulesBtn").onclick = e => { e.preventDefault(); m.classList.add("open"); };
  let seen = false; try { seen = sessionStorage.getItem("rules_seen"); } catch (e) {}
  if (!seen) m.classList.add("open");
})();
// ===== Tìm kiếm: gợi ý khi đang gõ, nút xóa từ khóa =====
(function () {
  const q = document.getElementById("q"); if (!q) return;
  const box = document.getElementById("sugg"), clr = document.getElementById("qclear"); let t;
  const msg = s => { box.innerHTML = ""; const d = document.createElement("div"); d.textContent = s; box.appendChild(d); };
  q.oninput = () => {
    clr.style.display = q.value ? "block" : "none"; clearTimeout(t);
    if (!q.value.trim()) { box.innerHTML = ""; return; }
    t = setTimeout(() => fetch("/api/search?q=" + encodeURIComponent(q.value)).then(r => r.json()).then(list => {
      if (!list.length) return msg("Không tìm thấy sản phẩm phù hợp");
      box.innerHTML = "";
      list.forEach(p => { const a = document.createElement("a"); a.href = "/p/" + p.id;
        if (p.img) { const i = document.createElement("img"); i.src = p.img; i.alt = ""; a.appendChild(i); }
        const s = document.createElement("span"); s.textContent = p.name + " · " + p.price + " · " + p.status; a.appendChild(s); box.appendChild(a); });
    }), 200);
  };
  clr.onclick = () => { q.value = ""; box.innerHTML = ""; clr.style.display = "none"; q.focus(); };
  document.addEventListener("click", e => { if (!e.target.closest(".searchbar")) box.innerHTML = ""; });
})();
// ===== Chọn màu / size (dữ liệu lấy từ database) =====
(function () {
  const el = document.getElementById("opts"); if (!el) return;
  const O = JSON.parse(el.textContent), box = document.getElementById("pick"), btn = document.getElementById("addbtn"), info = document.getElementById("stockinfo");
  let color = O.has_color ? null : "", size = O.has_size ? null : "";
  const priceEl = document.getElementById("pprice"), fmt = n => Math.round(n).toLocaleString("vi-VN") + "đ";
  const all = O.groups.flatMap(g => g.items.map(i => i.price)), lo = Math.min(...all), hi = Math.max(...all);
  const rangeText = lo === hi ? fmt(lo) : fmt(lo) + " – " + fmt(hi);
  const out = it => O.enforce && it.stock <= 0;
  const mk = (cls, label, dis, fn, hex) => { const b = document.createElement("button"); b.type = "button"; b.className = cls; b.disabled = dis; b.onclick = fn;
    if (hex !== undefined) { const i = document.createElement("i"); i.style.background = hex || "#eee"; b.appendChild(i); } b.appendChild(document.createTextNode(label)); return b; };
  const row = t => { const d = document.createElement("div"); d.className = "opt"; const b = document.createElement("b"); b.textContent = t; d.appendChild(b); return d; };
  function render() {
    box.innerHTML = "";
    if (O.has_color) { const r = row("Màu sắc:");
      O.groups.forEach(g => { const o = g.items.every(out); r.appendChild(mk("sw" + (color === g.name ? " on" : "") + (o ? " out" : ""), g.name + (o ? " (hết)" : ""), o,
        () => { color = g.name; size = O.has_size ? null : ""; if (g.image) { const big = document.getElementById("big"); big.src = g.image; big.style.display = "block"; } render(); }, g.hex)); });
      box.appendChild(r); }
    const g = color === null ? null : O.groups.find(x => x.name === color);
    if (O.has_size) { const r = row("Size:");
      if (!g) r.appendChild(document.createTextNode("(chọn màu trước)"));
      else g.items.forEach(it => r.appendChild(mk("sz" + (size === it.size ? " on" : "") + (out(it) ? " out" : ""), it.size + (out(it) ? " (hết)" : ""), out(it), () => { size = it.size; render(); })));
      box.appendChild(r); }
    const it = g && size !== null ? g.items.find(i => i.size === size) : null;
    document.getElementById("fcolor").value = color || ""; document.getElementById("fsize").value = size || "";
    info.textContent = it ? (O.enforce ? "Còn " + it.stock + " sản phẩm" : "") : "Vui lòng chọn " + [O.has_color && color === null ? "màu sắc" : "", O.has_size && size === null ? "size" : ""].filter(Boolean).join(" và ") + " trước khi thêm vào giỏ";
    btn.disabled = !it || out(it);
    if (priceEl) priceEl.textContent = it ? fmt(it.price) : rangeText;  // giá đổi ngay khi khách đổi size
  }
  render();
})();
// ===== Sao chép nội dung chuyển khoản =====
(function () {
  const b = document.getElementById("copytc"); if (!b) return;
  b.onclick = () => { const t = document.getElementById("tc").textContent; (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(() => b.textContent = "Đã sao chép ✓").catch(() => { const r = document.createRange(); r.selectNode(document.getElementById("tc")); getSelection().removeAllRanges(); getSelection().addRange(r); b.textContent = "Hãy bấm Ctrl+C"; }); };
})();
// ===== Popup bảng size =====
(function () {
  const b = document.getElementById("sizeBtn"), m = document.getElementById("sizeModal"); if (!b || !m) return;
  const close = () => m.classList.remove("open");
  b.onclick = () => m.classList.add("open"); m.querySelectorAll("[data-close]").forEach(x => x.onclick = close); m.onclick = e => { if (e.target === m) close(); };
})();
