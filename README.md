# 007 HUB

Minimal browser-based launcher for Plan, Закупівлі and Око Бога. Static HTML, CSS and JavaScript with local wallpaper assets. No API key or server required.

## GitHub Pages

Public site: https://tarabukinus-stack.github.io/007-HUB/

Upload the contents of this directory to the root of the repository. In Settings → Pages, use Deploy from a branch → main / (root), where available. Repository visibility and access to Pages depend on the account plan; do not make a private project public unless intended.

## Local use

Open index.html or serve the directory with any static HTTP server. Custom projects and preferences are stored in localStorage for each browser and origin; use the built-in export/import to transfer settings between the original ChatGPT Site and GitHub Pages.

## Glass version and local PIN

Four separate 1672 × 941 wallpapers, translucent launcher icons, a browser-local PIN, 15-minute idle lock, and a maximum 12-hour active HUB session. The PIN is stored as a salted PBKDF2 verifier, not in plaintext. This is an interface privacy screen, not server authentication: source files and links are public, and connected apps control their own sign-in and session duration. No external app passwords are stored by HUB.
