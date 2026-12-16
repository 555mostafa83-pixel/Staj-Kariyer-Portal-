document.addEventListener("DOMContentLoaded", function () {
    const htmlEl = document.documentElement;
    const langAttr = (htmlEl.getAttribute("lang") || "").toLowerCase();
    const pathParts = window.location.pathname.split("/").filter(Boolean);
    const urlLang = ["ar", "tr", "en"].includes(pathParts[0]) ? pathParts[0] : "";
    const activeLang = urlLang || langAttr.split("-")[0] || "ar";
    const isRTL = activeLang === "ar";

    htmlEl.setAttribute("lang", activeLang);
    htmlEl.setAttribute("dir", isRTL ? "rtl" : "ltr");
    document.body.setAttribute("dir", isRTL ? "rtl" : "ltr");

    const style = document.createElement("style");
    style.innerHTML = `
        /* الخلفية والبطاقات بهوية Dark Navy */
        body.dark-mode,
        .dark-mode .content-wrapper,
        .dark-mode .main-footer {
            background-color: #0b1120 !important;
            color: #e2e8f0 !important;
        }

        .dark-mode .card,
        .dark-mode .module {
            background-color: #111827 !important;
            border: 1px solid #1e293b !important;
            border-radius: 12px !important;
        }

        .dark-mode .main-header.navbar,
        .dark-mode .main-sidebar {
            background-color: #0f172a !important;
            border-color: #1e293b !important;
        }

        /* إصلاح تداخل مسار التنقل وتوافق الاتجاه مع اللغة */
        .breadcrumb {
            display: inline-flex !important;
            align-items: center !important;
            gap: 6px !important;
            padding: 6px 12px !important;
            border-radius: 8px !important;
            background-color: #1e293b !important;
            direction: ${isRTL ? "rtl" : "ltr"} !important;
        }

        /* توحيد أزرار الأدمن ومنع تغير لونها عند الوقوف أو الضغط */
        .btn,
        .button,
        input[type="submit"],
        .main-header.navbar .btn,
        .main-header.navbar a.btn,
        .main-header.navbar button.btn {
            border-radius: 8px !important;
            font-weight: 500 !important;
            transition: none !important;
            box-shadow: none !important;
        }

        .btn-primary,
        .btn-primary:hover,
        .btn-primary:focus,
        .btn-primary:active,
        .btn-success,
        .btn-success:hover,
        .btn-success:focus,
        .btn-success:active,
        .btn-info,
        .btn-info:hover,
        .btn-info:focus,
        .btn-info:active {
            background-color: #1d4ed8 !important;
            border-color: #2563eb !important;
            color: #ffffff !important;
        }

        .btn-secondary,
        .btn-secondary:hover,
        .btn-secondary:focus,
        .btn-secondary:active,
        .btn-outline-secondary,
        .btn-outline-secondary:hover,
        .btn-outline-secondary:focus,
        .btn-outline-secondary:active,
        .btn-default,
        .btn-default:hover,
        .btn-default:focus,
        .btn-default:active {
            background-color: #1e293b !important;
            border-color: #334155 !important;
            color: #f8fafc !important;
        }

        .btn-danger,
        .btn-danger:hover,
        .btn-danger:focus,
        .btn-danger:active,
        .btn-outline-danger,
        .btn-outline-danger:hover,
        .btn-outline-danger:focus,
        .btn-outline-danger:active {
            background-color: rgba(239, 68, 68, 0.14) !important;
            border-color: #ef4444 !important;
            color: #fca5a5 !important;
        }

        /* مواءمة النصوص العربية والتركية والإنجليزية داخل الجداول */
        .module table td,
        .module table th,
        table td,
        table th {
            border-color: #1e293b !important;
            text-align: ${isRTL ? "right" : "left"} !important;
        }
    `;
    document.head.appendChild(style);
});