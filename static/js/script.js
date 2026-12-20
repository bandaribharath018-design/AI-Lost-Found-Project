document.addEventListener("DOMContentLoaded", () => {
  const input = document.querySelector("[data-image-input]");
  const preview = document.querySelector("[data-preview]");
  if (input && preview) {
    input.addEventListener("change", () => {
      const file = input.files && input.files[0];
      if (!file) { preview.textContent = "Image preview will appear here after you choose a photo."; return; }
      if (!file.type.startsWith("image/")) { preview.textContent = "Please choose an image file."; return; }
      const reader = new FileReader();
      reader.onload = e => { preview.innerHTML = ""; const img = document.createElement("img"); img.src = e.target.result; img.alt = "Selected image preview"; preview.appendChild(img); };
      reader.readAsDataURL(file);
    });
  }
  document.querySelectorAll("form[data-confirm]").forEach(form => {
    form.addEventListener("submit", e => { if (!confirm(form.dataset.confirm)) e.preventDefault(); });
  });
});
