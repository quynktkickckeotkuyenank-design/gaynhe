// Xem trước ảnh + xem công thức giá ngay khi nhập (công thức thật nằm ở services/pricing.py)
const money = n => Math.round(n).toLocaleString("vi-VN") + "đ";
const F = document.getElementById("pform");
if (F) {
  const rate = +F.dataset.rate, perKg = +F.dataset.perkg, dfee = +F.dataset.dfee, mk = +F.dataset.markup || 1;
  const calc = () => {
    const cny = +F.cny.value || 0, kg = +F.kg.value || 0;
    const cost = Math.round(cny * rate), goods = Math.ceil(Math.round(cost * mk) / 1000) * 1000, fee = kg > 0 ? Math.ceil(Math.round(kg * perKg) / 1000) * 1000 : dfee;
    document.getElementById("formula").innerHTML = `Giá nhập quy đổi <b>${money(cost)}</b> (${cny} tệ x ${rate}) x ${mk} = <b>${money(goods)}</b> + tiền cân <b>${money(fee)}</b> (${kg > 0 ? kg + "kg" : "0kg: phí mặc định"}) = giá bán dự kiến <b>${money(goods + fee)}</b>`;
  };
  F.cny.oninput = F.kg.oninput = calc; calc();
  F.images.onchange = () => { const box = document.getElementById("prev"); box.innerHTML = ""; [...F.images.files].forEach(f => { const i = document.createElement("img"); i.src = URL.createObjectURL(f); i.className = "thumb"; box.appendChild(i); }); };
}
