function toggleMenu() {
  document.getElementById("sidebar")?.classList.toggle("open");
}

function togglePassword(inputId, button) {
  const input = document.getElementById(inputId);
  if (!input) return;
  const show = input.type === "password";
  input.type = show ? "text" : "password";
  button.querySelector("i")?.classList.toggle("fa-eye");
  button.querySelector("i")?.classList.toggle("fa-eye-slash");
  button.setAttribute("aria-label", show ? "Hide password" : "Show password");
}cd "C:\Users\my pc\Downloads\CampusFind_Updated (1)\Campus_portal"
python -m pip install -r requirements.txt
python app.py

function previewImage(event, targetId) {
  const target = document.getElementById(targetId);
  const file = event.target.files?.[0];
  if (!target) return;
  if (!file) {
    target.innerHTML = '<i class="fa-solid fa-cloud-arrow-up"></i><p>Image preview</p>';
    return;
  }
  target.innerHTML =
    '<img src="' + URL.createObjectURL(file) + '" alt="Selected item image preview">';
}

document.addEventListener("DOMContentLoaded", function () {
  const sidebar = document.getElementById("sidebar");
  document.addEventListener("click", function (event) {
    if (
      window.innerWidth <= 760 &&
      sidebar?.classList.contains("open") &&
      !sidebar.contains(event.target) &&
      !event.target.closest(".mobile-menu")
    ) {
      sidebar.classList.remove("open");
    }
  });

  document.querySelectorAll("[data-confirm]").forEach(function (element) {
    element.addEventListener("submit", function (event) {
      if (!window.confirm(element.dataset.confirm)) event.preventDefault();
    });
  });
});
