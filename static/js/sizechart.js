// Trình sửa bảng size cho admin: thêm/xóa bảng, hàng, cột, sửa số liệu. Dữ liệu gửi lên dạng JSON khi bấm Lưu.
(function () {
  const area = document.getElementById("sc-area"); if (!area) return;
  const P = JSON.parse(document.getElementById("sc-presets").textContent);
  let S = JSON.parse(document.getElementById("sc-data").textContent) || { type: "custom", note: "", tables: [] };
  const note = document.getElementById("sc-note"); note.value = S.note || "";
  const el = (tag, props, kids) => { const e = Object.assign(document.createElement(tag), props || {}); (kids || []).forEach(k => e.appendChild(k)); return e; };
  const btn = (txt, fn, cls) => el("button", { type: "button", textContent: txt, className: cls || "btn sm", onclick: fn });
  const inp = (v, ph, cls) => el("input", { value: v, placeholder: ph || "", className: cls || "" });
  function sync() {
    area.querySelectorAll(".sct").forEach((box, i) => { const t = S.tables[i];
      t.title = box.querySelector(".t-title").value; t.unit = box.querySelector(".t-unit").value;
      t.columns = [...box.querySelectorAll("thead input")].map(x => x.value);
      t.rows = [...box.querySelectorAll("tbody tr")].map(tr => [...tr.querySelectorAll("td input")].map(x => x.value)); });
    S.note = note.value;
  }
  function render() {
    area.innerHTML = "";
    S.tables.forEach((t, ti) => {
      const head = el("tr"), body = el("tbody");
      t.columns.forEach((c, ci) => head.appendChild(el("th", {}, [inp(c, "Tên cột"), btn("✕", () => { sync(); t.columns.splice(ci, 1); t.rows.forEach(r => r.splice(ci, 1)); render(); }, "x")])));
      head.appendChild(el("th"));
      t.rows.forEach((r, ri) => { const tr = el("tr"); r.forEach(v => tr.appendChild(el("td", {}, [inp(v)]))); tr.appendChild(el("td", {}, [btn("✕", () => { sync(); t.rows.splice(ri, 1); render(); }, "x")])); body.appendChild(tr); });
      area.appendChild(el("div", { className: "sct ocard" }, [
        inp(t.title, "Tên bảng (vd: Bảng số đo)", "t-title"), inp(t.unit, "Đơn vị (cm, kg…)", "t-unit"),
        el("div", { style: "overflow-x:auto" }, [el("table", {}, [el("thead", {}, [head]), body])]),
        btn("+ Hàng", () => { sync(); t.rows.push(t.columns.map(() => "")); render(); }), btn("+ Cột", () => { sync(); t.columns.push(""); t.rows.forEach(r => r.push("")); render(); }),
        btn("Xóa bảng", () => { if (confirm("Xóa bảng này?")) { sync(); S.tables.splice(ti, 1); render(); } })]));
    });
  }
  document.getElementById("sc-new").onclick = () => { sync(); const p = JSON.parse(JSON.stringify(P[document.getElementById("sc-preset").value])); S.type = p.type; S.tables = S.tables.concat(p.tables); render(); };
  document.getElementById("sc-blank").onclick = () => { sync(); S.tables.push({ title: "", unit: "", columns: ["Size", "Thông số"], rows: [["", ""]] }); render(); };
  document.getElementById("scform").addEventListener("submit", () => { sync(); document.getElementById("sc-input").value = JSON.stringify(S); });
  render();
})();
