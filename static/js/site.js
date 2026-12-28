const menuToggle = document.querySelector(".menu-toggle");
const header = document.querySelector(".header");

if (menuToggle && header) {
  menuToggle.addEventListener("click", () => {
    const isOpen = header.classList.toggle("header--menu-open");
    menuToggle.setAttribute("aria-expanded", String(isOpen));
  });
}
