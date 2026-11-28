function csrfToken() {
    const match = document.cookie.match(/(?:^|; )csrftoken=([^;]*)/);
    return match ? decodeURIComponent(match[1]) : "";
}

async function postForm(url, fields) {
    const body = new URLSearchParams(fields);
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "X-CSRFToken": csrfToken(),
            "Content-Type": "application/x-www-form-urlencoded",
        },
        body,
    });
    if (!response.ok) throw new Error("Не вдалося оновити кошик");
    return response.json();
}

document.querySelectorAll(".favorite, .detail-favorite").forEach((button) => {
    button.addEventListener("click", async () => {
        try {
            const data = await postForm("/favorites/toggle/", { item: button.dataset.item });
            button.classList.toggle("active", data.active);
            if (button.classList.contains("detail-favorite")) {
                button.textContent = data.active ? "♥ В обраному" : "♡ В обране";
            } else {
                button.textContent = data.active ? "♥" : "♡";
            }
            if (!data.active && button.closest(".favorites-grid")) {
                button.closest(".product-card").remove();
                if (!document.querySelector(".favorites-grid .product-card")) {
                    window.location.reload();
                }
            }
            const headerCount = document.querySelector(".favorite-count");
            if (headerCount) {
                headerCount.textContent = data.count;
                if (data.count === 0) headerCount.remove();
            } else if (data.count > 0) {
                const favoriteLink = document.querySelector('a[aria-label="Обране"]');
                if (favoriteLink) {
                    const badge = document.createElement("span");
                    badge.className = "favorite-count";
                    badge.textContent = data.count;
                    favoriteLink.appendChild(badge);
                }
            }
        } catch (error) {
            alert(error.message);
        }
    });
});

document.querySelectorAll(".buy-button").forEach((button) => {
    button.addEventListener("click", async () => {
        const original = button.textData || button.textContent;
        try {
            const data = await postForm("/cart/add/", { item: button.dataset.item });
            document.querySelectorAll(".cart-count").forEach((count) => {
                count.textContent = data.count;
            });

            const checkoutButton = document.querySelector(".cart-summary button");
            if (checkoutButton) {
                checkoutButton.addEventListener("click", () => {
                    alert("Оформлення замовлення незабаром буде доступне.");
                });
            }
            button.textData = original;
            button.textContent = "Додано ✓";
            button.style.background = "#ff6b00";
            button.style.color = "#fff";
            window.setTimeout(() => {
                button.textContent = original;
                button.style.background = "";
                button.style.color = "";
            }, 1200);
        } catch (error) {
            alert(error.message);
        }
    });
});

document.querySelectorAll(".profile-menu").forEach((menu) => {
    const button = menu.querySelector(".profile-action");
    button.addEventListener("click", (event) => {
        event.stopPropagation();
        menu.classList.toggle("open");
        button.setAttribute("aria-expanded", menu.classList.contains("open"));
    });
});

document.addEventListener("click", () => {
    document.querySelectorAll(".profile-menu.open").forEach((menu) => {
        menu.classList.remove("open");
        menu.querySelector(".profile-action").setAttribute("aria-expanded", "false");
    });
});
