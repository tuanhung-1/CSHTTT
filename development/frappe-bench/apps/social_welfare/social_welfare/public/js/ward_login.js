// Use the native Frappe forms for authentication and style their surrounding page.
(() => {
    function setText(shell, copy) {
        for (const [selector, value] of Object.entries(copy)) {
            shell.querySelectorAll(selector).forEach(element => {
                element.textContent = value;
            });
        }
    }

    function localizePlaceholders(shell, placeholders) {
        for (const [id, placeholder] of Object.entries(placeholders)) {
            shell.querySelectorAll(`input[id="${id}"]`).forEach(input => {
                input.placeholder = placeholder;
            });
        }
    }

    function enableKeyboardPasswordToggle(shell) {
        shell.querySelectorAll(".toggle-password").forEach(toggle => {
            toggle.setAttribute("role", "button");
            toggle.setAttribute("tabindex", "0");
            toggle.setAttribute("aria-label", "Hiện hoặc ẩn mật khẩu");
            toggle.setAttribute("focusable", "true");
            toggle.addEventListener("keydown", event => {
                if (event.key !== "Enter" && event.key !== " ") return;
                event.preventDefault();
                if (!event.repeat) toggle.dispatchEvent(new MouseEvent("click", {bubbles: true}));
            });
        });
    }

    function localizeLogin(shell) {
        setText(shell, {
            ".for-login .page-card-head h4, .for-email-login .page-card-head h4": "Đăng nhập",
            ".for-login .page-card-subtitle, .for-email-login .page-card-subtitle":
                "Dùng tài khoản được cấp để vào hệ thống.",
            "label[for='login_email']": "Email hoặc tên đăng nhập",
            "label[for='login_password']": "Mật khẩu",
            ".form-login button.btn-login:not(.btn-ldap-login)": "Đăng nhập",
            ".form-login a.btn-login-with-email-link": "Đăng nhập bằng liên kết email",
            ".forgot-password-message a": "Quên mật khẩu?",
            ".for-forgot .page-card-head h4": "Khôi phục mật khẩu",
            ".for-forgot .page-card-subtitle": "Nhập email tài khoản để nhận liên kết đặt lại mật khẩu.",
            ".for-forgot .sign-up-message a": "Quay lại đăng nhập",
            ".for-login-with-email-link .page-card-head h4": "Đăng nhập qua email",
            ".for-login-with-email-link .page-card-subtitle": "Nhập email tài khoản để nhận liên kết đăng nhập.",
            ".form-login-with-email-link a.btn-login-option[href='#login']": "Đăng nhập bằng mật khẩu",
            ".login-success-banner span": "Kiểm tra email để mở liên kết đăng nhập.",
            ".btn-resend-link": "Gửi lại",
        });
        localizePlaceholders(shell, {
            login_email: "Nhập email hoặc tên đăng nhập",
            login_password: "Nhập mật khẩu",
            forgot_email: "Nhập email tài khoản",
            login_with_email_link_email: "Nhập email tài khoản",
        });

        // Frappe restores the initial action labels when switching between login sections.
        const syncActionCopy = () => setText(shell, {
            ".form-forgot button.btn-forgot": "Gửi liên kết đặt lại",
            ".form-login-with-email-link button.btn-login-with-email-link": "Gửi liên kết đăng nhập",
        });
        syncActionCopy();
        window.addEventListener("hashchange", () => requestAnimationFrame(syncActionCopy));
    }

    function localizeReset(shell) {
        setText(shell, {
            ".for-reset-password .page-card-head h4": "Đặt lại mật khẩu",
            ".for-reset-password .sign-up-message a": "Quay lại đăng nhập",
            "label[for='old_password']": "Mật khẩu hiện tại",
            "label[for='new_password']": "Mật khẩu mới",
            "label[for='confirm_password']": "Xác nhận mật khẩu mới",
            "#reset-password button#update": "Xác nhận",
        });
        // Let Frappe display its own message when an administrator requires a password change.
        if (!new URLSearchParams(window.location.search).get("password_expired")) {
            setText(shell, {".for-reset-password .page-card-subtitle": "Chọn mật khẩu mới cho tài khoản của bạn."});
        }
        localizePlaceholders(shell, {
            old_password: "Nhập mật khẩu hiện tại",
            new_password: "Nhập mật khẩu mới",
            confirm_password: "Nhập lại mật khẩu mới",
        });
    }

    function renderWardLogin() {
        const path = document.body.dataset.path;
        if (path !== "login" && path !== "update-password") return;
        const anchor = path === "login" ? "section.for-login" : "section.for-reset-password";
        const shell = document.querySelector(`.page_content ${anchor}`)?.parentElement;
        if (!shell || shell.classList.contains("ward-login-shell")) return;

        document.body.classList.add("ward-login-page");
        shell.classList.add("ward-login-shell");

        const brand = document.createElement("header");
        brand.className = "ward-login-brand";
        brand.innerHTML = `
            <img src="/assets/social_welfare/images/social-welfare.svg" alt="" width="56" height="56">
            <div class="ward-login-brand-copy">
                <p class="ward-login-brand-title">An sinh xã hội phường</p>
                <p class="ward-login-brand-description">Quản lý hồ sơ dân cư, xét duyệt hỗ trợ và theo dõi chi trả.</p>
            </div>`;
        shell.prepend(brand);

        enableKeyboardPasswordToggle(shell);
        if (path === "login") {
            localizeLogin(shell);
            document.title = "Đăng nhập | An sinh xã hội phường";
        } else {
            localizeReset(shell);
            document.title = "Đặt lại mật khẩu | An sinh xã hội phường";
        }
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", renderWardLogin, {once: true});
    } else {
        renderWardLogin();
    }
})();
