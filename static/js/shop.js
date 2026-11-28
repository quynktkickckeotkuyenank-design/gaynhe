// Nút +/- số lượng và đổi ảnh sản phẩm
document.addEventListener("click", e => {
  const d = e.target.dataset.d;
  if (d) { const i = e.target.parentNode.querySelector("input"); i.value = Math.max(1, Math.min(99, (+i.value || 1) + +d)); }
  if (e.target.dataset.big) document.getElementById("big").src = e.target.dataset.big;
});
