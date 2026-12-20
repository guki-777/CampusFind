// CampusFind Interactive Helpers

document.addEventListener("DOMContentLoaded", () => {
  // Initialize Lucide icons
  if (window.lucide) {
    window.lucide.createIcons();
  }

  // Grid / List view toggle on Browse pages
  const viewContainer = document.getElementById("itemsViewContainer");
  const gridBtn = document.getElementById("btnGridView");
  const listBtn = document.getElementById("btnListView");

  if (viewContainer && gridBtn && listBtn) {
    const applyView = (mode) => {
      const cards = viewContainer.querySelectorAll(".cf-browse-col");
      const innerCards = viewContainer.querySelectorAll(".cf-browse-card");
      if (mode === "list") {
        gridBtn.classList.remove("active");
        listBtn.classList.add("active");
        cards.forEach((col) => {
          col.classList.remove("col-md-6", "col-lg-4");
          col.classList.add("col-12");
        });
        innerCards.forEach((card) => card.classList.add("cf-item-list-card"));
      } else {
        listBtn.classList.remove("active");
        gridBtn.classList.add("active");
        cards.forEach((col) => {
          col.classList.remove("col-12");
          col.classList.add("col-md-6", "col-lg-4");
        });
        innerCards.forEach((card) => card.classList.remove("cf-item-list-card"));
      }
      try {
        localStorage.setItem("campusfind_browse_view", mode);
      } catch (e) {}
    };

    const saved = localStorage.getItem("campusfind_browse_view") || "grid";
    applyView(saved);

    gridBtn.addEventListener("click", () => applyView("grid"));
    listBtn.addEventListener("click", () => applyView("list"));
  }

  // Image upload preview on Report forms
  const imageInput = document.querySelector('input[type="file"][name="image"]');
  const previewWrap = document.getElementById("imagePreviewWrap");
  const previewImg = document.getElementById("imagePreviewEl");
  if (imageInput && previewWrap && previewImg) {
    imageInput.addEventListener("change", (event) => {
      const file = event.target.files && event.target.files[0];
      if (!file) {
        previewWrap.classList.add("d-none");
        return;
      }
      const reader = new FileReader();
      reader.onload = (e) => {
        previewImg.src = e.target.result;
        previewWrap.classList.remove("d-none");
      };
      reader.readAsDataURL(file);
    });
  }

  // AJAX Mark Notification Read
  document.querySelectorAll(".js-mark-read-form").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      if (form.dataset.openLink === "1") return;
      e.preventDefault();
      const formData = new FormData(form);
      try {
        const resp = await fetch(form.action, {
          method: "POST",
          headers: { "X-Requested-With": "XMLHttpRequest" },
          body: formData,
        });
        if (resp.ok) {
          const data = await resp.json();
          const card = form.closest(".cf-notification-item");
          if (card) {
            card.classList.remove("border-primary", "bg-primary-subtle");
            const badge = card.querySelector(".cf-unread-pill");
            if (badge) badge.remove();
            form.remove();
          }
          const navDot = document.getElementById("navbarUnreadBadge");
          if (navDot) {
            if (data.unread_count > 0) {
              navDot.textContent = data.unread_count;
            } else {
              navDot.remove();
            }
          }
        }
      } catch (err) {
        form.submit();
      }
    });
  });
});
