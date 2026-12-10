import base64
from datetime import timedelta
from html import escape
from pathlib import Path
from textwrap import wrap
from urllib.parse import quote

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv


ANALYZER_DIR = Path(__file__).resolve().parent
DESIGN_LOGOS_DIR = ANALYZER_DIR.parent.parent / "design-system" / "assets" / "logos"
LOCAL_LOGOS_DIR = ANALYZER_DIR / "assets" / "logos"
LUCIDE_DIR = ANALYZER_DIR / "assets" / "lucide"

# Garante leitura do .env local mesmo quando executado a partir da raiz do projeto
load_dotenv(ANALYZER_DIR / ".env")

from database import load_mentions  # noqa: E402
from metrics import (  # noqa: E402
    ALL_BANKS,
    build_report_summary,
    calculate_highlights_ranking,
    calculate_ranking,
    calculate_source_matrix,
    calculate_weekly_variation,
    detect_daily_peaks,
)


TZ = "America/Sao_Paulo"
FONT_SANS = 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif'
FONT_MONO = '"IBM Plex Mono", "Cascadia Mono", Consolas, monospace'

# A estrutura visual é compartilhada. Só os valores semânticos variam por tema.
PALETTES = {
    "dark": {
        "canvas": "#141413", "surface": "#1C1C1A", "surface_alt": "#282825",
        "border": "#3A3934", "primary": "#D5A85A", "text": "#F0EEE8",
        "muted": "#9B9A91", "positive": "#85B89A", "negative": "#D87B75",
        "soft_accent": "#342E24", "positive_bg": "#243129", "negative_bg": "#382725",
        "heat_scale": ["#282825", "#534635", "#796142", "#A38350", "#D5A85A"],
        "template": "plotly_dark",
        "native_header_filter": "invert(.94) sepia(.10) brightness(1.12)",
    },
    "light": {
        "canvas": "#F5F3EE", "surface": "#FFFFFF", "surface_alt": "#EAE7DF",
        "border": "#D6D1C7", "primary": "#A45236", "text": "#24231F",
        "muted": "#77736B", "positive": "#387550", "negative": "#B44444",
        "soft_accent": "#F4E7DF", "positive_bg": "#E8F0E8", "negative_bg": "#F8E8E5",
        "heat_scale": ["#F5F3EE", "#E8CDBB", "#CC9B7D", "#A45236", "#753C2C"],
        "template": "plotly_white",
        "native_header_filter": "invert(.94) sepia(.12) brightness(1.08)",
    },
}

# Identidade institucional dos 14 bancos canônicos de ALL_BANKS com estilos desambiguados
BANK_BRANDS: dict[str, dict[str, str]] = {
    "Banco do Brasil": {
        "color": "#0038A8",
        "dark_color": "#FACC15",
        "initials": "BB",
        "slug": "banco_do_brasil",
        "logo": "branco do brasil.png",
        "dash": "solid",
        "symbol": "circle",
    },
    "Bradesco": {
        "color": "#CC092F",
        "dark_color": "#FB7185",
        "initials": "BRA",
        "slug": "bradesco",
        "logo": "bradesco.png",
        "dash": "solid",
        "symbol": "diamond",
    },
    "Itaú": {
        "color": "#EA580C",
        "dark_color": "#FB923C",
        "initials": "ITA",
        "slug": "itau",
        "logo": "itau.png",
        "dash": "solid",
        "symbol": "square",
    },
    "Santander": {
        "color": "#DC2626",
        "dark_color": "#EF4444",
        "initials": "SAN",
        "slug": "santander",
        "logo": "santander.png",
        "dash": "dash",
        "symbol": "triangle-up",
    },
    "Caixa Econômica Federal": {
        "color": "#005CA9",
        "dark_color": "#38BDF8",
        "initials": "CEF",
        "slug": "caixa",
        "logo": "caixa.png",
        "dash": "solid",
        "symbol": "cross",
    },
    "Banco Safra": {
        "color": "#854D0E",
        "dark_color": "#D4AF37",
        "initials": "SAF",
        "slug": "safra",
        "logo": "safra.png",
        "dash": "dashdot",
        "symbol": "square",
    },
    "BTG Pactual": {
        "color": "#1E3A8A",
        "dark_color": "#60A5FA",
        "initials": "BTG",
        "slug": "btg_pactual",
        "logo": "BTG.png",
        "dash": "dot",
        "symbol": "circle",
    },
    "Banco Inter": {
        "color": "#C2410C",
        "dark_color": "#F97316",
        "initials": "INT",
        "slug": "inter",
        "logo": "inter.png",
        "dash": "dash",
        "symbol": "diamond-open",
    },
    "Nubank": {
        "color": "#7E22CE",
        "dark_color": "#C084FC",
        "initials": "NU",
        "slug": "nubank",
        "logo": "nubank.png",
        "dash": "solid",
        "symbol": "circle",
    },
    "C6 Bank": {
        "color": "#334155",
        "dark_color": "#E2E8F0",
        "initials": "C6",
        "slug": "c6",
        "logo": "c6.png",
        "dash": "solid",
        "symbol": "square-open",
    },
    "Banco BMG": {
        "color": "#9A3412",
        "dark_color": "#FDBA74",
        "initials": "BMG",
        "slug": "bmg",
        "logo": "bmg.png",
        "dash": "dot",
        "symbol": "triangle-up",
    },
    "Banco Pan": {
        "color": "#0284C7",
        "dark_color": "#22D3EE",
        "initials": "PAN",
        "slug": "banco-pan",
        "logo": "banco-pan.png",
        "dash": "solid",
        "symbol": "triangle-right",
    },
    "Sicredi": {
        "color": "#15803D",
        "dark_color": "#4ADE80",
        "initials": "SIC",
        "slug": "sicredi",
        "logo": "sicredi.png",
        "dash": "solid",
        "symbol": "pentagon",
    },
    "Sicoob": {
        "color": "#0F766E",
        "dark_color": "#2DD4BF",
        "initials": "SCO",
        "slug": "sicoob",
        "logo": "sicoob.png",
        "dash": "dash",
        "symbol": "hexagon",
    },
}

# Registro oficial Lucide Icons (prioriza arquivos locais de assets/lucide/*.svg;
# complementa exclusivamente com geometrias oficiais Lucide 24x24, stroke-width=2)
LUCIDE_FALLBACK_PATHS: dict[str, str] = {
    "radar": (
        '<path d="M19.07 4.93A10 10 0 0 0 6.99 3.34"/><path d="M4 6h.01"/>'
        '<path d="M2.29 9.62A10 10 0 1 0 21.31 8.35"/>'
        '<path d="M16.24 7.76A6 6 0 1 0 8.23 16.67"/><path d="M12 18h.01"/>'
        '<path d="M17.99 11.66A6 6 0 0 1 15.77 16.67"/><circle cx="12" cy="12" r="2"/>'
        '<path d="m13.41 10.59 5.66-5.66"/>'
    ),
    "messages-square": (
        '<path d="M14 9a2 2 0 0 1-2 2H6l-4 4V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2z"/>'
        '<path d="M18 9h2a2 2 0 0 1 2 2v11l-4-4h-6a2 2 0 0 1-2-2v-1"/>'
    ),
    "newspaper": (
        '<path d="M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16a2 2 0 0 1-2 2Zm0 0a2 2 0 0 1-2-2v-9c0-1.1.9-2 2-2h2"/>'
        '<path d="M18 14h-8"/><path d="M15 18h-5"/><path d="M10 6h8v4h-8V6Z"/>'
    ),
    "radio-tower": (
        '<path d="M4.9 19.1C1 15.2 1 8.8 4.9 4.9"/><path d="M7.8 16.2c-2.3-2.3-2.3-6.1 0-8.5"/>'
        '<circle cx="12" cy="12" r="2"/><path d="M16.2 7.8c2.3 2.3 2.3 6.1 0 8.5"/>'
        '<path d="M19.1 4.9C23 8.8 23 15.1 19.1 19"/><path d="m9.5 14 5 8"/><path d="m14.5 14-5 8"/>'
        '<path d="M8.5 20h7"/>'
    ),
    "calendar-days": (
        '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/>'
        '<path d="M3 10h18"/><path d="M8 14h.01"/><path d="M12 14h.01"/><path d="M16 14h.01"/>'
        '<path d="M8 18h.01"/><path d="M12 18h.01"/><path d="M16 18h.01"/>'
    ),
    "layout-dashboard": (
        '<rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/>'
        '<rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/>'
    ),
    "bar-chart-3": (
        '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/>'
        '<path d="M13 17V5"/><path d="M8 17v-3"/>'
    ),
    "git-compare-arrows": (
        '<circle cx="5" cy="6" r="3"/><path d="M12 6h5a2 2 0 0 1 2 2v7"/><path d="m15 9-3-3 3-3"/>'
        '<circle cx="19" cy="18" r="3"/><path d="M12 18H7a2 2 0 0 1-2-2V9"/><path d="m9 15 3 3-3 3"/>'
    ),
    "trending-up": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    "trending-down": '<polyline points="22 17 13.5 8.5 8.5 13.5 2 7"/><polyline points="16 17 22 17 22 11"/>',
    "refresh-cw": (
        '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/>'
        '<path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>'
    ),
    "download": (
        '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
        '<polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>'
    ),
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "sliders-horizontal": (
        '<line x1="21" x2="14" y1="4" y2="4"/><line x1="10" x2="3" y1="4" y2="4"/>'
        '<line x1="21" x2="12" y1="12" y2="12"/><line x1="8" x2="3" y1="12" y2="12"/>'
        '<line x1="21" x2="16" y1="20" y2="20"/><line x1="12" x2="3" y1="20" y2="20"/>'
        '<line x1="14" x2="14" y1="2" y2="6"/><line x1="8" x2="8" y1="10" y2="14"/>'
        '<line x1="16" x2="16" y1="18" y2="22"/>'
    ),
    "external-link": (
        '<path d="M15 3h6v6"/><path d="M10 14 21 3"/>'
        '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>'
    ),
    "alert-triangle": (
        '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/>'
        '<path d="M12 9v4"/><path d="M12 17h.01"/>'
    ),
    "check-circle-2": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "bookmark": '<path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"/>',
    "file-text": (
        '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>'
        '<path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>'
    ),
    "grid-3x3": (
        '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M3 9h18"/><path d="M3 15h18"/>'
        '<path d="M9 3v18"/><path d="M15 3v18"/>'
    ),
    "pie-chart": '<path d="M21.21 15.89A10 10 0 1 1 8 2.83"/><path d="M22 12A10 10 0 0 0 12 2v10z"/>',
    "arrow-up-right": '<path d="M7 7h10v10"/><path d="M7 17 17 7"/>',
    "arrow-down-right": '<path d="m7 7 10 10"/><path d="M17 7v10H7"/>',
}

NAV_ITEMS: list[tuple[str, str, str]] = [
    ("dashboard", "Visão Geral", "layout-dashboard"),
    ("mentions", "Menções", "messages-square"),
    ("analytics", "Ranking & Matriz", "bar-chart-3"),
    ("compare", "Comparar Bancos", "git-compare-arrows"),
    ("trends", "Tendências & Picos", "trending-up"),
]


# Resolve SVG Lucide em Data URI base64 (lê de services/analyzer/assets/lucide primeiro)
@st.cache_data(show_spinner=False)
def get_lucide_data_uri(name: str) -> str:
    local_svg = LUCIDE_DIR / f"{name}.svg"
    if local_svg.is_file():
        svg_bytes = local_svg.read_bytes()
    else:
        inner = LUCIDE_FALLBACK_PATHS.get(name, LUCIDE_FALLBACK_PATHS["radar"])
        svg_str = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
            'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{inner}</svg>'
        )
        svg_bytes = svg_str.encode("utf-8")
    encoded = base64.b64encode(svg_bytes).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


# Renderiza ícone Lucide monocromático via CSS mask herdando currentColor
def lucide_icon_html(name: str, size: int = 16, extra_class: str = "") -> str:
    uri = get_lucide_data_uri(name)
    cls = f"br-icon {extra_class}".strip()
    return (
        f'<span class="{cls}" aria-hidden="true" '
        f'style="width:{size}px;height:{size}px;--br-icon:url(\'{uri}\');"></span>'
    )


def get_theme_palette() -> dict:
    mode = st.session_state.get("br_editorial_mode", "dark")
    p = PALETTES[mode]
    return {
        **p, "mode": mode, "surface_subtle": p["surface_alt"], "border_strong": p["muted"],
        "text_secondary": p["text"], "subtle": p["muted"], "accent": p["primary"],
        "primary_strong": p["primary"], "primary_soft": p["soft_accent"],
        "primary_fill": p["soft_accent"], "positive_border": p["positive"],
        "negative_border": p["negative"], "warning": p["primary"],
        "warning_bg": p["soft_accent"], "warning_border": p["border"],
        "neutral_bar": p["muted"], "secondary_bar": p["primary"],
        "highlight_color": p["primary"], "citation_color": p["muted"],
        "sidebar_bg": p["surface"], "sidebar_surface": p["surface_alt"],
        "sidebar_border": p["border"], "sidebar_text": p["text"], "sidebar_muted": p["muted"],
        "sidebar_active_bg": p["soft_accent"], "sidebar_active_fg": p["primary"],
        "hover_bg": p["surface_alt"], "hover_text": p["text"], "hover_border": p["muted"],
        "focus_ring": f"0 0 0 2px {p['surface']}, 0 0 0 4px {p['primary']}",
    }


def toggle_editorial_theme() -> None:
    dark = st.session_state.get("br_editorial_mode", "dark") == "dark"
    st.session_state["br_editorial_mode"] = "light" if dark else "dark"


@st.cache_data(show_spinner=False)
def editorial_font_faces() -> str:
    faces = (
        ("Inter", "100 900", "inter-variable"),
        ("IBM Plex Mono", "400", "plex-mono-regular"),
        ("IBM Plex Mono", "600 700", "plex-mono-semibold"),
    )
    rules = []
    for family, weight, name in faces:
        data = (ANALYZER_DIR / "assets" / "fonts" / f"{name}.woff2").read_bytes()
        uri = base64.b64encode(data).decode("ascii")
        rules.append(
            f"@font-face {{font-family:'{family}'; font-weight:{weight}; font-display:swap;"
            f"src:url(data:font/woff2;base64,{uri}) format('woff2');}}"
        )
    return "\n".join(rules)


# Obtém a cor institucional do banco adaptada ao tema atual
def get_bank_color(bank_name: str, theme: dict) -> str:
    brand = BANK_BRANDS.get(bank_name, {"color": str(theme["primary"])})
    if theme["mode"] == "dark":
        return brand.get("dark_color", brand["color"])
    return brand["color"]


# Gera regras CSS para injetar ícones Lucide nos widgets nativos do Streamlit sem misturar bibliotecas
def _build_widget_icon_css(theme: dict) -> str:
    widget_icons = {
        ".st-key-editorial_theme_button button::before": "sun" if theme["mode"] == "dark" else "moon",
        ".st-key-nav_btn_dashboard button::before": "layout-dashboard",
        ".st-key-nav_btn_mentions button::before": "messages-square",
        ".st-key-nav_btn_analytics button::before": "bar-chart-3",
        ".st-key-nav_btn_compare button::before": "git-compare-arrows",
        ".st-key-nav_btn_trends button::before": "trending-up",
        ".st-key-sb_refresh_btn button::before": "refresh-cw",
        ".st-key-top_refresh button::before": "refresh-cw",
        ".st-key-top_export_csv button::before": "download",
        ".st-key-pop_period [data-testid='stPopover'] button::before": "calendar-days",
        ".st-key-pop_sources [data-testid='stPopover'] button::before": "sliders-horizontal",
        ".st-key-top_search_box [data-testid='stTextInputRootElement']::before": "search",
    }
    rules = []
    for selector, icon_name in widget_icons.items():
        uri = get_lucide_data_uri(icon_name)
        rules.append(
            f"{selector} {{"
            'content: ""; display: inline-block; width: 15px; height: 15px; flex: 0 0 15px; '
            "background-color: currentColor; "
            f"-webkit-mask: url('{uri}') center / contain no-repeat; "
            f"mask: url('{uri}') center / contain no-repeat; "
            "margin-right: 7px; opacity: 0.88;"
            "}"
        )
    return "\n".join(rules)


# Injeta o Design System Editorial & Analítico (inspirado em Bloomberg, Similarweb e Meltwater)
def inject_editorial_design_system(theme: dict) -> None:
    widget_icon_css = _build_widget_icon_css(theme)
    native_mode = getattr(getattr(st.context, "theme", None), "type", "light")
    header_filter = theme["native_header_filter"] if native_mode != theme["mode"] else "none"
    st.html(
        f"""
        <style>
        {editorial_font_faces()}
        :root {{
            --br-font-sans: {FONT_SANS};
            --br-font-mono: {FONT_MONO};
            --br-canvas: {theme["canvas"]};
            --br-surface: {theme["surface"]};
            --br-surface-alt: {theme["surface_alt"]};
            --br-border: {theme["border"]};
            --br-border-strong: {theme["border_strong"]};
            --br-text: {theme["text"]};
            --br-text-sec: {theme["text_secondary"]};
            --br-muted: {theme["muted"]};
            --br-primary: {theme["primary"]};
            --br-radius-sm: 4px;
            --br-radius-md: 6px;
            --br-radius-lg: 8px;
            --br-space-1: 4px;
            --br-space-2: 8px;
            --br-space-3: 12px;
            --br-space-4: 16px;
            --br-space-5: 20px;
        }}

        .stApp, [data-testid="stSidebar"], [data-testid="stPopoverBody"] {{
            color-scheme: {theme["mode"]};
        }}

        .stApp {{
            font-family: var(--br-font-sans);
            background: var(--br-canvas);
            color: var(--br-text);
        }}

        [data-testid="stHeader"] {{
            background: var(--br-canvas);
            border-bottom: 1px solid transparent;
        }}
        [data-testid="stHeader"] button {{
            color: var(--br-text);
        }}

        .stMainBlockContainer {{
            max-width: 1560px;
            padding: 4rem clamp(16px, 2.2vw, 32px) 3rem;
        }}

        /* Utilitário universal de ícones Lucide */
        .br-icon {{
            display: inline-block;
            flex: none;
            background-color: currentColor;
            -webkit-mask: var(--br-icon) center / contain no-repeat;
            mask: var(--br-icon) center / contain no-repeat;
            vertical-align: -2px;
        }}

        {widget_icon_css}

        /* Sidebar técnica de comando */
        [data-testid="stSidebar"] {{
            background: {theme["sidebar_bg"]};
            border-right: 1px solid {theme["sidebar_border"]};
        }}
        [data-testid="stSidebarContent"] {{
            padding-top: 1rem;
        }}
        [data-testid="stSidebar"] button[aria-controls="stSidebar"] {{
            color: {theme["sidebar_text"]};
        }}

        .br-sb-brand {{
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 2px 6px 14px;
            border-bottom: 1px solid {theme["sidebar_border"]};
            margin-bottom: 10px;
        }}
        .br-sb-mark {{
            width: 32px;
            height: 32px;
            border-radius: var(--br-radius-md);
            background: {theme["sidebar_active_bg"]};
            color: {theme["sidebar_active_fg"]};
            display: inline-flex;
            align-items: center;
            justify-content: center;
            border: 1px solid var(--br-border);
            flex: none;
        }}
        .br-sb-title {{
            font-size: 1.08rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: {theme["sidebar_text"]};
            line-height: 1.15;
        }}
        .br-sb-subtitle {{
            font-size: 0.72rem;
            font-weight: 500;
            color: {theme["sidebar_muted"]};
            letter-spacing: 0.02em;
            margin-top: 1px;
        }}

        .br-sb-section-label {{
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: {theme["sidebar_muted"]};
            padding: 10px 8px 6px;
        }}

        .st-key-sb_nav_menu button {{
            border-radius: var(--br-radius-md) !important;
            border: 1px solid transparent !important;
            justify-content: flex-start !important;
            padding: 0.48rem 0.72rem !important;
            font-weight: 500 !important;
            font-size: 0.85rem !important;
            box-shadow: none !important;
            min-height: 36px !important;
            transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
        }}
        .st-key-sb_nav_menu button[kind="primary"] {{
            background: {theme["sidebar_active_bg"]} !important;
            color: {theme["sidebar_active_fg"]} !important;
            border-color: var(--br-primary) !important;
            font-weight: 600 !important;
        }}
        .st-key-sb_nav_menu button[kind="secondary"] {{
            background: transparent !important;
            color: {theme["sidebar_muted"]} !important;
        }}
        .st-key-sb_nav_menu button[kind="secondary"]:hover {{
            background: {theme["sidebar_surface"]} !important;
            color: {theme["sidebar_text"]} !important;
        }}

        .st-key-sb_refresh_wrap button {{
            background: {theme["sidebar_surface"]} !important;
            color: {theme["sidebar_text"]} !important;
            border: 1px solid {theme["sidebar_border"]} !important;
            border-radius: var(--br-radius-md) !important;
            font-size: 0.82rem !important;
            font-weight: 550 !important;
            min-height: 36px !important;
            justify-content: center !important;
        }}
        .st-key-sb_refresh_wrap button:hover {{
            border-color: {theme["primary"]} !important;
        }}

        /* Painel técnico de status de cobertura na sidebar (substitui card promocional) */
        .br-sb-telemetry {{
            margin-top: 14px;
            background: {theme["sidebar_surface"]};
            border: 1px solid {theme["sidebar_border"]};
            border-radius: var(--br-radius-lg);
            padding: 12px 13px;
            color: {theme["sidebar_text"]};
        }}
        .br-sb-telemetry-hdr {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {theme["sidebar_muted"]};
            margin-bottom: 8px;
        }}
        .br-sb-telemetry-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
            margin-bottom: 10px;
        }}
        .br-sb-stat-val {{
            font-family: var(--br-font-mono);
            font-variant-numeric: tabular-nums;
            font-size: 1rem;
            font-weight: 700;
            color: {theme["sidebar_text"]};
            line-height: 1.2;
        }}
        .br-sb-stat-lbl {{
            font-size: 0.71rem;
            color: {theme["sidebar_muted"]};
        }}
        .br-sb-status-tag {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            width: 100%;
            box-sizing: border-box;
            padding: 5px 8px;
            border-radius: var(--br-radius-sm);
            font-size: 0.73rem;
            font-weight: 600;
            border: 1px solid {theme["sidebar_border"]};
            background: var(--br-surface);
            color: {theme["sidebar_text"]};
        }}

        /* O rodapé acompanha o conteúdo quando a janela é baixa. */
        [data-testid="stSidebarContent"], [data-testid="stSidebarUserContent"] {{
            display: flex; flex-direction: column;
        }}
        [data-testid="stSidebarUserContent"],
        [data-testid="stSidebarUserContent"] > [data-testid="stVerticalBlock"] {{ flex: 1; }}
        .st-key-editorial_footer {{
            margin-top: auto; padding: 16px 6px 4px;
            border-top: 1px solid var(--br-border);
        }}
        .st-key-editorial_theme_button button {{
            background: transparent; color: var(--br-text); border: 0;
            padding: 4px 0; font: 500 .8rem/1.5 var(--br-font-sans);
        }}
        .br-credits {{ color: var(--br-muted); font: 400 .76rem/1.5 var(--br-font-sans); }}
        .br-credits strong {{ display: block; color: var(--br-text); font-weight: 600; }}
        .br-profile-links {{ display: flex; flex-wrap: wrap; gap: 16px; margin-top: 6px; }}
        .br-profile-links a {{
            display: inline-flex; align-items: center; gap: 5px; padding: 4px 0;
            color: var(--br-muted); text-decoration: none;
        }}
        .br-profile-links a:hover, .br-profile-links a:focus-visible,
        .st-key-editorial_theme_button button:hover {{ color: var(--br-primary); }}
        .br-profile-links a:focus-visible, .st-key-editorial_theme_button button:focus-visible {{
            outline: 2px solid var(--br-primary); outline-offset: 2px;
        }}

        /* Cabeçalho institucional superior e barra de filtros globais */
        .br-topbar {{
            display: flex;
            align-items: flex-end;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 8px 16px;
            padding-bottom: 10px;
            border-bottom: 1px solid var(--br-border);
            margin-bottom: 10px;
        }}
        .br-page-eyebrow {{
            font-size: 0.7rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: var(--br-primary);
            margin-bottom: 2px;
        }}
        .br-page-title {{
            font-size: 1.42rem;
            font-weight: 700;
            letter-spacing: -0.025em;
            color: var(--br-text);
            margin: 0;
            line-height: 1.2;
        }}
        .br-context-meta {{
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 8px;
            font-size: 0.76rem;
            color: var(--br-muted);
        }}
        .br-meta-chip {{
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 3px 8px;
            background: var(--br-surface);
            border: 1px solid var(--br-border);
            border-radius: var(--br-radius-sm);
            color: var(--br-text-sec);
            font-weight: 500;
            font-variant-numeric: tabular-nums;
        }}
        .br-meta-chip strong {{
            font-weight: 650;
            color: var(--br-text);
        }}

        /* Barra de controles e filtros */
        [class*="st-key-filter_toolbar"] {{
            background: var(--br-surface);
            border: 1px solid var(--br-border);
            border-radius: var(--br-radius-lg);
            padding: 10px 12px;
            margin-bottom: 8px;
        }}
        .st-key-top_search_box [data-baseweb="input"] {{
            background: var(--br-surface-alt) !important;
            border-radius: var(--br-radius-md) !important;
            border: 1px solid var(--br-border-strong) !important;
            padding-inline: 10px !important;
            min-height: 36px !important;
            align-items: center !important;
        }}
        .st-key-top_search_box [data-baseweb="input"]:focus-within {{
            border-color: var(--br-primary) !important;
            box-shadow: {theme["focus_ring"]} !important;
        }}
        .st-key-top_search_box input {{
            color: var(--br-text) !important;
            font-size: 0.83rem !important;
            padding-block: 4px !important;
        }}
        /* Controles nativos e painéis que o Streamlit monta fora da página. */
        :is([data-testid="stTextInputRootElement"], [data-testid="stDateInputField"],
            [data-testid="stMultiSelect"] [role="group"], [data-testid="stSelectbox"] [role="combobox"],
            button[data-variant="segmented_control"]) {{
            background: var(--br-surface-alt) !important;
            color: var(--br-text) !important;
            border-color: var(--br-border) !important;
            font-family: var(--br-font-sans);
        }}
        .st-key-top_search_box [data-testid="stTextInputRootElement"] {{ padding-inline: 10px; }}
        [data-testid="stTextInputField"], [data-testid="stMultiSelect"] input {{
            background: transparent; color: var(--br-text);
        }}
        input::placeholder {{ color: var(--br-muted) !important; opacity: 1; }}
        :is(button[data-variant="segmented_control"][aria-checked="true"], [role="tab"][aria-selected="true"],
            [role="option"][aria-selected="true"], [role="option"]:hover) {{
            background: {theme["primary_soft"]} !important; color: var(--br-primary) !important;
            border-color: var(--br-primary) !important;
        }}
        :is([data-testid="stWidgetLabel"], [data-testid="stMetricValue"], [data-testid="stRadioOption"],
            [data-testid="stDateInputCalendarButton"], [data-testid="stTabs"] [role="tab"],
            [data-testid="stExpander"] summary, [data-testid="stPopoverBody"] label) {{
            color: var(--br-text); font-family: var(--br-font-sans);
        }}
        [data-testid="stCaptionContainer"] {{ color: var(--br-muted); }}
        /* A grade desenha os títulos em um canvas separado das células e dos logos. */
        [data-testid="stDataFrameResizable"] canvas:not([data-testid]) {{ filter: {header_filter}; }}
        :is([data-testid="stPopoverBody"], [data-testid="stTooltipContent"], [role="tooltip"],
            [role="listbox"], [data-testid="stDateInput"] [role="dialog"], [data-testid="stExpander"] details) {{
            background: var(--br-surface) !important; color: var(--br-text) !important;
            border-color: var(--br-border) !important;
        }}
        :is([data-testid="stTextInputRootElement"], [data-testid="stMultiSelect"] [role="group"],
            [data-testid="stDateInputField"]):focus-within {{
            outline: 2px solid var(--br-primary); outline-offset: 1px;
        }}

        .st-key-action_controls button {{
            background: var(--br-surface-alt) !important;
            color: var(--br-text) !important;
            border: 1px solid var(--br-border-strong) !important;
            border-radius: var(--br-radius-md) !important;
            padding: 0.36rem 0.75rem !important;
            font-size: 0.81rem !important;
            font-weight: 600 !important;
            min-height: 36px !important;
            box-shadow: none !important;
            transition: border-color 0.12s ease, background 0.12s ease;
        }}
        .st-key-action_controls button:hover {{
            border-color: var(--br-primary) !important;
            background: {theme["primary_soft"]} !important;
        }}
        .st-key-action_controls button:focus-visible,
        .st-key-sb_nav_menu button:focus-visible,
        .br-mention-link:focus-visible {{
            outline: none !important;
            box-shadow: {theme["focus_ring"]} !important;
        }}

        /* Banner técnico RN-34 e estados */
        .br-notice-bar {{
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 8px 12px;
            border-radius: var(--br-radius-md);
            border: 1px solid {theme["warning_border"]};
            border-left: 3px solid {theme["warning"]};
            background: {theme["warning_bg"]};
            color: var(--br-text);
            font-size: 0.8rem;
            line-height: 1.4;
            margin-bottom: 10px;
        }}
        .br-notice-bar .br-icon {{
            color: {theme["warning"]};
        }}

        /* Painéis analíticos padronizados (qualquer container com key bcard_*) */
        [class*="st-key-bcard_"] {{
            background: var(--br-surface);
            border: 1px solid var(--br-border);
            border-radius: var(--br-radius-lg);
            padding: 14px 16px;
            box-shadow: none;
        }}
        [class*="st-key-bcard_"] [data-testid="stPlotlyChart"] {{
            background: transparent;
            border: none;
        }}

        /* Divisores de seção editorial */
        .br-section-divider {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            margin: 14px 0 6px;
            padding-bottom: 4px;
            border-bottom: 1px solid var(--br-border);
        }}
        .br-section-label {{
            display: inline-flex;
            align-items: center;
            gap: 7px;
            font-size: 0.74rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: var(--br-muted);
        }}
        .br-section-label .br-icon {{
            color: var(--br-primary);
        }}
        .br-section-hint {{
            font-size: 0.74rem;
            color: var(--br-muted);
        }}

        /* Grade de Indicadores Estratégicos (KPIs existentes — alta densidade) */
        .br-kpi-grid {{
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 12px;
            margin-bottom: 4px;
        }}
        @media (max-width: 1120px) {{
            .br-kpi-grid {{
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }}
        }}
        @media (max-width: 560px) {{
            .br-kpi-grid {{
                grid-template-columns: 1fr;
            }}
        }}
        .br-kpi-card {{
            background: var(--br-surface);
            border: 1px solid var(--br-border);
            border-top: 2px solid var(--br-primary);
            border-radius: var(--br-radius-lg);
            padding: 12px 14px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-height: 106px;
        }}
        .br-kpi-card.is-warning {{
            border-top-color: {theme["warning"]};
        }}
        .br-kpi-card.is-positive {{
            border-top-color: {theme["positive"]};
        }}
        .br-kpi-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
        }}
        .br-kpi-title {{
            font-size: 0.76rem;
            font-weight: 650;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: var(--br-muted);
        }}
        .br-kpi-icon {{
            width: 26px;
            height: 26px;
            border-radius: var(--br-radius-sm);
            background: var(--br-surface-alt);
            border: 1px solid var(--br-border);
            color: var(--br-primary);
            display: inline-flex;
            align-items: center;
            justify-content: center;
            flex: none;
        }}
        .br-kpi-num {{
            font-family: var(--br-font-mono);
            font-size: clamp(1.45rem, 2vw, 1.8rem);
            font-weight: 700;
            letter-spacing: -0.03em;
            color: var(--br-text);
            font-variant-numeric: tabular-nums;
            margin: 6px 0 4px;
            line-height: 1.1;
        }}
        .br-kpi-foot {{
            font-size: 0.76rem;
            color: var(--br-muted);
            display: flex;
            align-items: center;
            gap: 5px;
            flex-wrap: wrap;
            font-variant-numeric: tabular-nums;
        }}
        .br-delta-up {{ color: {theme["positive"]}; font-weight: 650; }}
        .br-delta-down {{ color: {theme["negative"]}; font-weight: 650; }}
        .br-delta-warn {{ color: {theme["warning"]}; font-weight: 650; }}

        /* Cabeçalhos internos dos painéis */
        .br-card-hdr {{
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 12px;
            margin-bottom: 6px;
        }}
        .br-card-title {{
            display: flex;
            align-items: center;
            gap: 7px;
            font-size: 0.94rem;
            font-weight: 650;
            color: var(--br-text);
            margin: 0;
            line-height: 1.3;
        }}
        .br-card-title .br-icon {{
            color: var(--br-primary);
        }}
        .br-card-subtitle {{
            font-size: 0.76rem;
            color: var(--br-muted);
            margin-top: 2px;
        }}
        .br-trend-stat {{
            display: flex;
            align-items: baseline;
            gap: 10px;
            margin-top: 2px;
        }}
        .br-trend-big {{
            font-family: var(--br-font-mono);
            font-size: 1.35rem;
            font-weight: 700;
            letter-spacing: -0.025em;
            color: var(--br-text);
            font-variant-numeric: tabular-nums;
        }}

        /* Resumo complementar de Protagonismo Editorial */
        .br-split-stats {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
            margin-top: 6px;
            padding-top: 8px;
            border-top: 1px solid var(--br-border);
        }}
        .br-split-box {{
            background: var(--br-surface-alt);
            border: 1px solid var(--br-border);
            border-radius: var(--br-radius-md);
            padding: 8px 10px;
        }}
        .br-split-lbl {{
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 0.73rem;
            font-weight: 600;
            color: var(--br-muted);
        }}
        .br-swatch {{
            width: 8px;
            height: 8px;
            border-radius: 2px;
            display: inline-block;
        }}
        .br-split-val {{
            font-family: var(--br-font-mono);
            font-variant-numeric: tabular-nums;
            font-size: 0.92rem;
            font-weight: 700;
            color: var(--br-text);
            margin-top: 2px;
        }}

        /* Padronização de Logos Institucionais (preserva proporção original sem corte circular) */
        .br-logo-tile {{
            width: 38px;
            height: 38px;
            flex: 0 0 38px;
        }}
        .br-logo-tile, .br-bank-count img {{
            object-fit: contain;
            display: block;
        }}

        /* Header institucional de banco reutilizável */
        .br-bank-header {{
            display: flex;
            align-items: center;
            gap: 12px;
            padding-bottom: 10px;
            margin-bottom: 10px;
            border-bottom: 1px solid var(--br-border);
        }}
        .br-bank-name {{
            font-size: 0.98rem;
            font-weight: 700;
            color: var(--br-text);
            line-height: 1.2;
        }}
        .br-bank-sub {{
            font-size: 0.76rem;
            color: var(--br-muted);
            margin-top: 2px;
            font-variant-numeric: tabular-nums;
        }}

        /* Feed Editorial de Menções Recentes */
        .br-feed-list {{
            display: flex;
            flex-direction: column;
        }}
        .br-mention-row {{
            display: grid;
            grid-template-columns: 38px minmax(0, 1fr) auto;
            align-items: center;
            gap: 12px;
            padding: 10px 4px;
            border-bottom: 1px solid var(--br-border);
            transition: background 0.12s ease;
        }}
        .br-mention-row:hover {{
            background: var(--br-surface-alt);
        }}
        .br-mention-row:last-child {{
            border-bottom: none;
            padding-bottom: 4px;
        }}
        .br-mention-main {{
            min-width: 0;
        }}
        .br-mention-top {{
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 6px 8px;
            margin-bottom: 3px;
        }}
        .br-mention-bank {{
            font-size: 0.8rem;
            font-weight: 700;
            color: var(--br-text);
        }}
        .br-mention-sep {{
            color: var(--br-muted);
            font-size: 0.75rem;
        }}
        .br-mention-source {{
            font-size: 0.78rem;
            font-weight: 500;
            color: var(--br-text-sec);
        }}
        .br-mention-count {{
            font-size: 0.76rem;
            color: var(--br-muted);
            font-variant-numeric: tabular-nums;
        }}
        .br-mention-breakdown {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 4px 6px;
            margin-top: 4px;
            line-height: 1.5;
        }}
        .br-bank-count {{
            display: inline-flex;
            align-items: center;
            gap: 4px;
            white-space: nowrap;
        }}
        .br-bank-count + .br-bank-count::before {{ content: "·"; margin-right: 2px; }}
        .br-level-tag {{
            display: inline-flex;
            align-items: center;
            gap: 4px;
            font-size: 0.69rem;
            font-weight: 650;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            padding: 1px 6px;
            border-radius: var(--br-radius-sm);
            border: 1px solid var(--br-border);
        }}
        .br-level-tag.is-destaque {{
            background: {theme["primary_soft"]};
            color: var(--br-primary);
            border-color: var(--br-primary);
        }}
        .br-level-tag.is-citacao {{
            background: var(--br-surface-alt);
            color: var(--br-muted);
        }}
        .br-mention-link {{
            font-size: 0.86rem;
            font-weight: 550;
            line-height: 1.38;
            color: var(--br-text) !important;
            text-decoration: none !important;
            display: inline-flex;
            align-items: baseline;
            gap: 5px;
        }}
        .br-mention-link:hover {{
            color: var(--br-primary) !important;
            text-decoration: underline !important;
        }}
        .br-mention-time {{
            font-family: var(--br-font-mono);
            font-variant-numeric: tabular-nums;
            font-size: 0.74rem;
            color: var(--br-muted);
            white-space: nowrap;
            text-align: right;
        }}
        @media (max-width: 680px) {{
            .br-mention-row {{
                grid-template-columns: 38px minmax(0, 1fr);
            }}
            .br-mention-time {{
                grid-column: 2;
                text-align: left;
                margin-top: -4px;
            }}
        }}

        /* Viewport com rolagem horizontal isolada para Matriz Banco x Fonte */
        .st-key-matrix_scroll_home,
        .st-key-matrix_scroll_full {{
            overflow-x: auto;
        }}

        /* Botões terciários de ação interna nos cards */
        .st-key-btn_view_all button,
        .st-key-btn_goto_analytics button,
        .st-key-btn_goto_compare button {{
            color: var(--br-primary) !important;
            font-weight: 650 !important;
            font-size: 0.8rem !important;
            padding: 2px 6px !important;
            min-height: 28px !important;
        }}

        /* Estados vazios e métricas nativas */
        .br-empty-state {{
            padding: 18px 16px;
            border: 1px dashed var(--br-border-strong);
            border-radius: var(--br-radius-md);
            background: var(--br-surface-alt);
            color: var(--br-muted);
            font-size: 0.82rem;
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        [data-testid="stMetricValue"] {{
            font-family: var(--br-font-mono);
            font-variant-numeric: tabular-nums;
            font-size: 1.25rem !important;
            font-weight: 700 !important;
        }}
        [data-testid="stMetricLabel"] {{
            font-size: 0.75rem !important;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}
        </style>
        """
    )


# Carrega menções do PostgreSQL com cache de 5 minutos (consulta original preservada)
@st.cache_data(ttl=300, show_spinner=False)
def get_cached_mentions() -> pd.DataFrame:
    return load_mentions()


# Converte coluna de datas para o fuso America/Sao_Paulo com segurança
def to_sao_paulo_series(series: pd.Series) -> pd.Series:
    try:
        ts = pd.to_datetime(series, errors="coerce")
    except (ValueError, TypeError):
        ts = pd.to_datetime(series, errors="coerce", utc=True)

    if ts.dt.tz is None:
        return ts.dt.tz_localize(TZ)
    return ts.dt.tz_convert(TZ)


# Formata percentual no padrão brasileiro com vírgula (ex.: 28,6%)
def format_pct_br(value: float, signed: bool = False) -> str:
    prefix = "+" if (signed and value > 0) else ""
    formatted = f"{prefix}{value:.1f}".replace(".", ",")
    return f"{formatted}%"


# Formata números inteiros com separador de milhar brasileiro
def format_int_br(value: int) -> str:
    return f"{int(value):,}".replace(",", ".")


# Busca o arquivo de logo local (.png ou .svg).
def resolve_bank_logo_uri(bank_name: str) -> str | None:
    brand = BANK_BRANDS.get(bank_name)
    if not brand:
        return None

    slug = brand["slug"]
    logo_file = brand["logo"]
    candidates = [
        DESIGN_LOGOS_DIR / logo_file,
        LOCAL_LOGOS_DIR / logo_file,
        LOCAL_LOGOS_DIR / f"{slug}.png",
        LOCAL_LOGOS_DIR / f"{slug}.svg",
        DESIGN_LOGOS_DIR / f"{slug}.png",
        DESIGN_LOGOS_DIR / f"{slug}.svg",
    ]
    for path in candidates:
        if path.is_file() and path.stat().st_size > 0:
            try:
                mime = "image/svg+xml" if path.suffix.lower() == ".svg" else "image/png"
                encoded = base64.b64encode(path.read_bytes()).decode("ascii")
                return f"data:{mime};base64,{encoded}"
            except OSError:
                continue
    return None


# Gera monograma retangular arredondado SVG quando não há arquivo de logo disponível em assets
def build_fallback_avatar_svg(bank_name: str) -> str:
    brand = BANK_BRANDS.get(bank_name, {"color": "#334155", "initials": "BK"})
    initials = escape(brand["initials"])
    color = brand["color"]
    font_size = 11 if len(initials) >= 3 else 13
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 38 38" role="img" '
        f'aria-label="Identificação {escape(bank_name)}">'
        f'<rect width="38" height="38" rx="6" fill="{color}"/>'
        f'<text x="19" y="19.5" text-anchor="middle" dominant-baseline="central" '
        f'fill="#FFFFFF" font-family="Inter, Arial, sans-serif" font-size="{font_size}" '
        f'font-weight="700">{initials}</text></svg>'
    )


# Usa o arquivo original ou o monograma quando o logo está indisponível.
@st.cache_data(show_spinner=False)
def get_bank_logo_uri(bank_name: str) -> str:
    raw_uri = resolve_bank_logo_uri(bank_name)
    if raw_uri:
        return raw_uri
    encoded = base64.b64encode(build_fallback_avatar_svg(bank_name).encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def get_bank_mark_html(bank_name: str) -> str:
    return f'<img class="br-logo-tile" src="{get_bank_logo_uri(bank_name)}" alt="Logo {escape(bank_name)}">'


@st.cache_data(show_spinner=False)
def get_weekly_bank_cell(bank_name: str, text_color: str) -> str:
    label = escape(bank_name)
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="170" height="56" viewBox="0 0 170 56">'
        f'<title>{label}</title>'
        f'<image href="{get_bank_logo_uri(bank_name)}" x="69" y="1" width="32" height="32"/>'
        f'<text x="85" y="50" text-anchor="middle" font-family="Inter, Arial, sans-serif" '
        f'font-size="13" fill="{text_color}">{label}</text></svg>'
    )
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;name={quote(bank_name, safe='')};base64,{encoded}"


# Renderiza cabeçalho institucional do banco com logo padronizado
def render_bank_header(bank_name: str, subtitle: str = "Instituição monitorada") -> None:
    mark = get_bank_mark_html(bank_name)
    st.markdown(
        f"""
        <div class="br-bank-header">
            {mark}
            <div>
                <div class="br-bank-name">{escape(bank_name)}</div>
                <div class="br-bank-sub">{escape(subtitle)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# Renderiza estado vazio padronizado com ícone Lucide
def render_empty_state(message: str, icon_name: str = "file-text") -> None:
    st.html(
        f'<div class="br-empty-state">{lucide_icon_html(icon_name, 16)}'
        f"<span>{escape(message)}</span></div>"
    )


# Renderiza aviso técnico RN-34 de amostra parcial (< 14 dias)
def render_rn34_banner(days_collected: int) -> None:
    st.html(
        f"""
        <div class="br-notice-bar" role="status">
            {lucide_icon_html("alert-triangle", 16)}
            <div>
                <strong>Amostra parcial ({days_collected} de 14 dias — RN-34):</strong>
                pequenas oscilações de ranking podem refletir ruído estatístico; a liderança não recebe destaque cromático até completar 14 dias.
            </div>
        </div>
        """
    )


# Renderiza cabeçalho de seção na página inicial
def render_section_divider(title: str, icon_name: str, hint: str = "") -> None:
    hint_html = f'<span class="br-section-hint">{escape(hint)}</span>' if hint else ""
    st.html(
        f"""
        <div class="br-section-divider">
            <span class="br-section-label">{lucide_icon_html(icon_name, 14)}{escape(title)}</span>
            {hint_html}
        </div>
        """
    )


# Padroniza estética analítica dos gráficos Plotly
def style_editorial_figure(fig: go.Figure, theme: dict, height: int = 300) -> go.Figure:
    fig.update_layout(
        template=str(theme["template"]),
        paper_bgcolor=str(theme["surface"]),
        plot_bgcolor=str(theme["surface"]),
        font=dict(family=FONT_SANS, color=str(theme["text"]), size=12),
        separators=",.",
        height=height,
        margin=dict(l=8, r=16, t=14, b=24),
        hoverlabel=dict(
            bgcolor=str(theme["hover_bg"]),
            font_color=str(theme["hover_text"]),
            bordercolor=str(theme["hover_border"]),
            font_family=FONT_SANS,
            font_size=12,
            align="left",
        ),
    )
    fig.update_xaxes(
        automargin=True,
        showgrid=False,
        zeroline=False,
        linecolor=str(theme["border"]),
        tickfont=dict(color=str(theme["muted"]), size=11),
        title_font=dict(color=str(theme["muted"]), size=11),
    )
    fig.update_yaxes(
        automargin=True,
        gridcolor=str(theme["border"]),
        zeroline=False,
        tickfont=dict(color=str(theme["muted"]), size=11),
        title_font=dict(color=str(theme["muted"]), size=11),
    )
    return fig


# Renderiza sidebar técnica com navegação Lucide e telemetria de cobertura
def render_sidebar_footer(theme: dict) -> None:
    with st.sidebar.container(key="editorial_footer"):
        target = "claro" if theme["mode"] == "dark" else "escuro"
        st.button(f"Usar tema {target}", key="editorial_theme_button",
                  type="tertiary", on_click=toggle_editorial_theme)
        st.html(
            '<footer class="br-credits">Desenvolvido por<strong>Gustavo Jonas Baltieri</strong>'
            '<div class="br-profile-links">'
            '<a href="https://github.com/gjbaltieri" target="_blank" rel="noopener noreferrer">'
            f'{lucide_icon_html("github", 15)} GitHub</a>'
            '<a href="https://www.linkedin.com/in/gustavo-baltieri/" target="_blank" rel="noopener noreferrer">'
            f'{lucide_icon_html("linkedin", 15)} LinkedIn</a></div></footer>'
        )


def render_sidebar_navigation(summary: dict) -> str:
    if "active_nav" not in st.session_state:
        st.session_state["active_nav"] = "dashboard"

    with st.sidebar:
        st.html(
            f"""
            <div class="br-sb-brand">
                <span class="br-sb-mark">{lucide_icon_html("radar", 18)}</span>
                <div>
                    <div class="br-sb-title">BankRadar</div>
                    <div class="br-sb-subtitle">Inteligência de Mídia</div>
                </div>
            </div>
            <div class="br-sb-section-label">Navegação</div>
            """
        )

        with st.container(key="sb_nav_menu"):
            for nav_id, label, _icon_name in NAV_ITEMS:
                is_active = st.session_state["active_nav"] == nav_id
                if st.button(
                    label,
                    key=f"nav_btn_{nav_id}",
                    type="primary" if is_active else "secondary",
                    width="stretch",
                ):
                    st.session_state["active_nav"] = nav_id
                    st.rerun()

        st.html('<div class="br-sb-section-label">Sincronização</div>')
        with st.container(key="sb_refresh_wrap"):
            if st.button(
                "Atualizar dados",
                width="stretch",
                key="sb_refresh_btn",
            ):
                st.cache_data.clear()
                st.rerun()

        is_consolidated = not summary["insufficient_data"]
        status_icon = "check-circle-2" if is_consolidated else "alert-triangle"
        status_label = (
            "Base consolidada (≥ 14d)"
            if is_consolidated
            else f"Coleta parcial ({summary['days_collected']}/14d)"
        )
        st.html(
            f"""
            <div class="br-sb-telemetry">
                <div class="br-sb-telemetry-hdr">
                    <span>Cobertura Total</span>
                    {lucide_icon_html("newspaper", 13)}
                </div>
                <div class="br-sb-telemetry-grid">
                    <div>
                        <div class="br-sb-stat-val">{format_int_br(summary["articles_analyzed"])}</div>
                        <div class="br-sb-stat-lbl">Artigos únicos</div>
                    </div>
                    <div>
                        <div class="br-sb-stat-val">{format_int_br(summary["active_sources"])}</div>
                        <div class="br-sb-stat-lbl">Fontes ativas</div>
                    </div>
                </div>
                <div class="br-sb-status-tag">
                    {lucide_icon_html(status_icon, 13)}
                    <span>{escape(status_label)}</span>
                </div>
            </div>
            """
        )

    return str(st.session_state["active_nav"])


# Renderiza cabeçalho institucional e barra global de filtros preservando toda a lógica original
def render_top_controls(raw_df: pd.DataFrame, active_nav: str) -> tuple[pd.DataFrame, str]:
    nav_titles = {item[0]: item[1] for item in NAV_ITEMS}
    page_title = nav_titles.get(active_nav, "Visão Geral")

    # Pré-calcula metadados do período/fontes para exibir seleção ativa no cabeçalho
    if raw_df.empty:
        today = pd.Timestamp.now(tz=TZ).date()
        preview_sources_text = "0 fontes"
    else:
        collected_sp = to_sao_paulo_series(raw_df["collected_at"])
        min_date = collected_sp.min().date()
        max_date = collected_sp.max().date()
        available_sources = sorted(raw_df["source"].dropna().unique().tolist())
        saved_sources = st.session_state.get("sources_multi_filter", available_sources)
        preview_sources_text = (
            f"Todas as fontes ({len(available_sources)})"
            if len(saved_sources) == len(available_sources)
            else f"{len(saved_sources)} de {len(available_sources)} fontes"
        )

    with st.container(key="filter_toolbar"):
        bar_search, bar_actions = st.columns([1.15, 1.85], vertical_alignment="center")
        with bar_search:
            with st.container(key="top_search_box"):
                search_query = st.text_input(
                    "Buscar menções",
                    value="",
                    placeholder="Buscar por título da notícia, instituição ou veículo...",
                    label_visibility="collapsed",
                )

        with bar_actions:
            with st.container(key="action_controls"):
                p1, p2, p3, p4 = st.columns([1.2, 1.15, 0.85, 0.85], gap="small")

                if raw_df.empty:
                    start_date = end_date = today
                    selected_sources: list[str] = []
                    with p1:
                        with st.container(key="pop_period"):
                            with st.popover("Sem datas", width="stretch"):
                                st.caption("Nenhum registro carregado no banco.")
                    with p2:
                        with st.container(key="pop_sources"):
                            with st.popover("0 Fontes", width="stretch"):
                                st.caption("Nenhuma fonte disponível.")
                    filtered_df = raw_df.copy()
                else:
                    period_label = st.session_state.get("date_preset_radio", "Todo o período")
                    with p1:
                        with st.container(key="pop_period"):
                            with st.popover(period_label, width="stretch"):
                                preset = st.radio(
                                    "Atalho de período",
                                    options=[
                                        "Todo o período",
                                        "Últimos 7 dias",
                                        "Últimos 14 dias",
                                        "Últimos 30 dias",
                                        "Personalizado",
                                    ],
                                    index=0,
                                    key="date_preset_radio",
                                )
                                if preset == "Últimos 7 dias":
                                    default_range = (max(min_date, max_date - timedelta(days=6)), max_date)
                                elif preset == "Últimos 14 dias":
                                    default_range = (max(min_date, max_date - timedelta(days=13)), max_date)
                                elif preset == "Últimos 30 dias":
                                    default_range = (max(min_date, max_date - timedelta(days=29)), max_date)
                                else:
                                    default_range = (min_date, max_date)

                                selected_dates = st.date_input(
                                    "Intervalo de coleta",
                                    value=default_range,
                                    min_value=min_date,
                                    max_value=max_date,
                                    format="DD/MM/YYYY",
                                    disabled=(preset != "Personalizado"),
                                )

                    if preset != "Personalizado":
                        start_date, end_date = default_range
                    elif isinstance(selected_dates, (tuple, list)):
                        if len(selected_dates) == 2:
                            start_date, end_date = selected_dates
                        elif len(selected_dates) == 1:
                            start_date = end_date = selected_dates[0]
                        else:
                            start_date, end_date = min_date, max_date
                    else:
                        start_date = end_date = selected_dates

                    saved_sources = st.session_state.get("sources_multi_filter", available_sources)
                    channels_label = (
                        "Todas as fontes"
                        if len(saved_sources) == len(available_sources)
                        else f"{len(saved_sources)} fontes"
                    )
                    with p2:
                        with st.container(key="pop_sources"):
                            with st.popover(channels_label, width="stretch"):
                                selected_sources = st.multiselect(
                                    "Fontes monitoradas",
                                    options=available_sources,
                                    default=available_sources,
                                    placeholder="Selecione ao menos uma fonte",
                                    key="sources_multi_filter",
                                )

                    dates_only = collected_sp.dt.date
                    mask = (
                        raw_df["source"].isin(selected_sources)
                        & (dates_only >= start_date)
                        & (dates_only <= end_date)
                    )
                    filtered_df = raw_df.loc[mask].copy()
                    preview_sources_text = (
                        f"Todas as fontes ({len(available_sources)})"
                        if len(selected_sources) == len(available_sources)
                        else f"{len(selected_sources)} de {len(available_sources)} fontes"
                    )

                filtered_df.attrs["date_range"] = (start_date, end_date)
                filtered_df.attrs["selected_sources"] = selected_sources

                with p3:
                    if st.button("Atualizar", width="stretch", key="top_refresh"):
                        st.cache_data.clear()
                        st.rerun()

                current_ranking = calculate_ranking(filtered_df, all_banks=ALL_BANKS)
                csv_bytes = current_ranking.to_csv(index=False).encode("utf-8-sig")
                with p4:
                    st.download_button(
                        label="Exportar CSV",
                        data=csv_bytes,
                        file_name="ranking_bankradar.csv",
                        mime="text/csv",
                        width="stretch",
                        key="top_export_csv",
                    )

    clean_query = search_query.strip()
    search_chip = (
        f'<span class="br-meta-chip">{lucide_icon_html("search", 12)}'
        f'Busca: <strong>{escape(clean_query)}</strong></span>'
        if clean_query
        else ""
    )
    st.html(
        f"""
        <header class="br-topbar">
            <div>
                <div class="br-page-eyebrow">Monitoramento de Imprensa Financeira · 14 Instituições</div>
                <h1 class="br-page-title">{escape(page_title)}</h1>
            </div>
            <div class="br-context-meta">
                <span class="br-meta-chip">
                    {lucide_icon_html("calendar-days", 13)}
                    Recorte: <strong>{start_date:%d/%m/%Y} — {end_date:%d/%m/%Y}</strong>
                </span>
                <span class="br-meta-chip">
                    {lucide_icon_html("radio-tower", 13)}
                    <strong>{escape(preview_sources_text)}</strong>
                </span>
                {search_chip}
            </div>
        </header>
        """
    )

    return filtered_df, clean_query


# Filtra DataFrame pelo termo de busca textual (usado no feed e tabela de artigos)
def apply_text_search(df: pd.DataFrame, query: str) -> pd.DataFrame:
    if df.empty or not query:
        return df
    needle = query.casefold()
    title_match = df["title"].fillna("").astype(str).str.casefold().str.contains(needle, regex=False)
    bank_match = df["bank"].fillna("").astype(str).str.casefold().str.contains(needle, regex=False)
    source_match = df["source"].fillna("").astype(str).str.casefold().str.contains(needle, regex=False)
    return df.loc[title_match | bank_match | source_match].copy()


# Calcula variação semanal agregada a partir da tabela oficial de calculate_weekly_variation
def compute_aggregate_weekly_delta(weekly: dict) -> str | None:
    table = weekly["table"]
    prev_total = int(table["previous_week"].sum())
    curr_total = int(table["current_week"].sum())
    if prev_total < 5:
        return None
    pct = round((curr_total - prev_total) / prev_total * 100, 1)
    icon_name = "arrow-up-right" if pct >= 0 else "arrow-down-right"
    cls = "br-delta-up" if pct >= 0 else "br-delta-down"
    return (
        f'<span class="{cls}">{lucide_icon_html(icon_name, 13)} '
        f"{escape(format_pct_br(abs(pct)))}</span> vs. semana anterior"
    )


# Renderiza os 4 cartões de KPI existentes (RN-33 / RN-34) com Lucide Icons e tipografia tabular
def render_kpi_strip(
    df: pd.DataFrame,
    summary: dict,
    total_mentions: int,
    weekly: dict,
) -> None:
    highlights_count = int((df["level"] == "destaque").sum()) if not df.empty else 0
    citations_count = int((df["level"] == "citacao").sum()) if not df.empty else 0

    weekly_delta_html = compute_aggregate_weekly_delta(weekly)
    if weekly_delta_html is None:
        mentions_foot = (
            f"<strong>{format_int_br(highlights_count)}</strong> destaques · "
            f"<strong>{format_int_br(citations_count)}</strong> citações"
        )
    else:
        mentions_foot = weekly_delta_html

    avg_per_article = (
        f"{(total_mentions / summary['articles_analyzed']):.1f}".replace(".", ",")
        if summary["articles_analyzed"] > 0
        else "0,0"
    )
    articles_foot = f"Média de <strong>{avg_per_article}</strong> menções/artigo"
    sources_foot = f"<strong>{format_int_br(highlights_count)}</strong> menções em manchete"

    if summary["insufficient_data"]:
        days_card_cls = "br-kpi-card is-warning"
        days_foot = (
            f'<span class="br-delta-warn">{lucide_icon_html("alert-triangle", 13)} '
            "Amostra parcial (&lt; 14 dias · RN-34)</span>"
        )
    else:
        days_card_cls = "br-kpi-card is-positive"
        days_foot = (
            f'<span class="br-delta-up">{lucide_icon_html("check-circle-2", 13)} '
            "Base consolidada (≥ 14 dias)</span>"
        )

    st.html(
        f"""
        <div class="br-kpi-grid">
            <div class="br-kpi-card">
                <div class="br-kpi-top">
                    <span class="br-kpi-title">Total de menções</span>
                    <span class="br-kpi-icon">{lucide_icon_html("messages-square", 15)}</span>
                </div>
                <div class="br-kpi-num">{format_int_br(total_mentions)}</div>
                <div class="br-kpi-foot">{mentions_foot}</div>
            </div>
            <div class="br-kpi-card">
                <div class="br-kpi-top">
                    <span class="br-kpi-title">Artigos analisados</span>
                    <span class="br-kpi-icon">{lucide_icon_html("newspaper", 15)}</span>
                </div>
                <div class="br-kpi-num">{format_int_br(summary["articles_analyzed"])}</div>
                <div class="br-kpi-foot">{articles_foot}</div>
            </div>
            <div class="br-kpi-card">
                <div class="br-kpi-top">
                    <span class="br-kpi-title">Fontes ativas</span>
                    <span class="br-kpi-icon">{lucide_icon_html("radio-tower", 15)}</span>
                </div>
                <div class="br-kpi-num">{format_int_br(summary["active_sources"])}</div>
                <div class="br-kpi-foot">{sources_foot}</div>
            </div>
            <div class="{days_card_cls}">
                <div class="br-kpi-top">
                    <span class="br-kpi-title">Dias coletados</span>
                    <span class="br-kpi-icon">{lucide_icon_html("calendar-days", 15)}</span>
                </div>
                <div class="br-kpi-num">{format_int_br(summary["days_collected"])}</div>
                <div class="br-kpi-foot">{days_foot}</div>
            </div>
        </div>
        """
    )


# Obtém intervalo contínuo de datas para séries diárias completas com zeros (RN-22)
def get_active_date_bounds(df: pd.DataFrame) -> tuple[pd.Timestamp, pd.Timestamp] | None:
    date_range = df.attrs.get("date_range")
    if date_range and not df.empty:
        return pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
    if df.empty:
        return None
    dates = to_sao_paulo_series(df["collected_at"])
    return dates.min().tz_localize(None).normalize(), dates.max().tz_localize(None).normalize()


# Constrói gráfico analítico linear de evolução diária com destaque de picos (RN-22 / RN-27)
def build_daily_trend_chart(
    df: pd.DataFrame,
    theme: dict,
    show_threshold: bool = True,
    height: int = 285,
) -> tuple[go.Figure | None, int]:
    daily_df = detect_daily_peaks(df)
    if daily_df.empty:
        return None, 0

    bounds = get_active_date_bounds(df)
    if bounds is not None:
        calendar = pd.date_range(bounds[0], bounds[1], freq="D", tz=TZ)
        daily_df = daily_df.set_index("date").reindex(calendar).rename_axis("date").reset_index()
        daily_df["mentions"] = daily_df["mentions"].fillna(0).astype(int)
        daily_df["is_peak"] = daily_df["is_peak"].fillna(False).astype(bool)

    dates_iso = pd.to_datetime(daily_df["date"], utc=True).dt.tz_convert(TZ).dt.strftime("%Y-%m-%d")
    dates_br = pd.to_datetime(daily_df["date"], utc=True).dt.tz_convert(TZ).dt.strftime("%d/%m/%Y")
    show_markers = len(daily_df) <= 45

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=dates_iso,
            y=daily_df["mentions"],
            mode="lines+markers" if show_markers else "lines",
            name="Menções diárias",
            line=dict(color=str(theme["primary"]), width=2.4, shape="linear"),
            marker=dict(size=5, color=str(theme["primary"])),
            fill="tozeroy",
            fillcolor=str(theme["primary_fill"]),
            customdata=dates_br,
            hovertemplate="<b>%{customdata}</b><br>Menções: <b>%{y:,d}</b><extra></extra>",
        )
    )

    if show_threshold and daily_df["threshold"].notna().any():
        thresh_fmt = [
            f"{val:.1f}".replace(".", ",") if pd.notna(val) else "n/d"
            for val in daily_df["threshold"]
        ]
        fig.add_trace(
            go.Scatter(
                x=dates_iso,
                y=daily_df["threshold"],
                mode="lines",
                name="Limiar estatístico (média + 2σ)",
                line=dict(color=str(theme["warning"]), width=1.6, dash="dash"),
                customdata=list(zip(dates_br, thresh_fmt)),
                hovertemplate="<b>%{customdata[0]}</b><br>Limiar 2σ: <b>%{customdata[1]}</b><extra></extra>",
            )
        )

    peaks_df = daily_df.loc[daily_df["is_peak"]]
    if not peaks_df.empty:
        peaks_iso = pd.to_datetime(peaks_df["date"], utc=True).dt.tz_convert(TZ).dt.strftime("%Y-%m-%d")
        peaks_br = pd.to_datetime(peaks_df["date"], utc=True).dt.tz_convert(TZ).dt.strftime("%d/%m/%Y")
        peaks_thresh = [
            f"{val:.1f}".replace(".", ",") if pd.notna(val) else "n/d"
            for val in peaks_df["threshold"]
        ]
        fig.add_trace(
            go.Scatter(
                x=peaks_iso,
                y=peaks_df["mentions"],
                mode="markers",
                name="Pico atípico (RN-27)",
                marker=dict(
                    color=str(theme["warning"]),
                    size=11,
                    symbol="diamond",
                    line=dict(width=2, color=str(theme["surface"])),
                ),
                customdata=list(zip(peaks_br, peaks_thresh)),
                hovertemplate=(
                    "<b>Pico atípico · %{customdata[0]}</b><br>"
                    "Menções: <b>%{y:,d}</b> (limiar: %{customdata[1]})<extra></extra>"
                ),
            )
        )

    has_extra_series = bool(daily_df["threshold"].notna().any()) or not peaks_df.empty
    style_editorial_figure(fig, theme, height=height)
    fig.update_layout(
        showlegend=bool(show_threshold and has_extra_series),
        legend=dict(orientation="h", y=1.12, x=1.0, xanchor="right", yanchor="bottom", font_size=11),
    )
    fig.update_xaxes(type="date", tickformat="%d/%m")
    fig.update_yaxes(rangemode="tozero", tickformat=",d")
    return fig, len(peaks_df)


# Constrói gráfico horizontal de Ranking & Share of Voice (RN-23, RN-24, RN-34)
def build_editorial_ranking_chart(
    ranking_df: pd.DataFrame,
    insufficient_data: bool,
    theme: dict,
    max_items: int | None = None,
) -> go.Figure:
    active = ranking_df[ranking_df["mentions"] > 0].copy()
    if max_items is not None:
        active = active.head(max_items)
    active = active.iloc[::-1]

    labels = [f"{row.position}º  {row.bank}" for row in active.itertuples()]
    # Só aplica cor institucional/destaque quando houver >= 14 dias de coleta (RN-34)
    colors = [
        get_bank_color(str(row.bank), theme)
        if not insufficient_data
        else str(theme["neutral_bar"])
        for row in active.itertuples()
    ]
    texts = [
        f"{format_int_br(int(row.mentions))} ({format_pct_br(float(row.share_of_voice))})"
        for row in active.itertuples()
    ]
    hover_pct = [format_pct_br(float(row.share_of_voice)) for row in active.itertuples()]
    max_share = float(active["share_of_voice"].max()) if not active.empty else 0.0

    fig = go.Figure(
        go.Bar(
            x=active["share_of_voice"],
            y=labels,
            orientation="h",
            marker=dict(color=colors, cornerradius=3),
            text=texts,
            textposition="outside",
            cliponaxis=False,
            customdata=list(zip(active["bank"], active["position"], active["mentions"], hover_pct)),
            hovertemplate=(
                "<b>%{customdata[1]}º · %{customdata[0]}</b><br>"
                "Menções: <b>%{customdata[2]:,d}</b><br>"
                "Share of Voice: <b>%{customdata[3]}</b><extra></extra>"
            ),
        )
    )
    chart_height = max(235, len(active) * 34 + 44)
    style_editorial_figure(fig, theme, height=chart_height)
    fig.update_layout(
        bargap=0.30,
        margin=dict(l=6, r=96, t=8, b=20),
        xaxis_range=[0, max_share * 1.34 if max_share > 0 else 10.0],
    )
    fig.update_xaxes(showgrid=True, gridcolor=str(theme["border"]), griddash="dot", ticksuffix="%")
    fig.update_yaxes(showgrid=False)
    return fig


def themed_table(frame: pd.DataFrame, theme: dict):
    # Acima do limite do Styler, mantenha a grade completa e interativa.
    if frame.size > pd.get_option("styler.render.max_elements"):
        return frame
    return frame.style.set_properties(**{"background-color": theme["surface"], "color": theme["text"]})


# Constrói tabela formatada de Ranking com logotipo padronizado da instituição
def render_ranking_dataframe(rk_df: pd.DataFrame, theme: dict) -> None:
    formatted_tbl = pd.DataFrame(
        {
            "Posição": [f"{int(p)}º" for p in rk_df["position"]],
            "Logo": [get_bank_logo_uri(str(b)) for b in rk_df["bank"]],
            "Instituição": rk_df["bank"],
            "Menções": rk_df["mentions"].astype(int),
            "Share of Voice": [format_pct_br(float(v)) for v in rk_df["share_of_voice"]],
        }
    )
    st.dataframe(
        themed_table(formatted_tbl, theme),
        width="stretch",
        hide_index=True,
        row_height=38,
        column_config={
            "Posição": st.column_config.TextColumn("Pos.", width="small"),
            "Logo": st.column_config.ImageColumn("", width="small", help="Identidade institucional"),
            "Instituição": st.column_config.TextColumn("Instituição", width="medium"),
            "Menções": st.column_config.NumberColumn("Menções", format="%d"),
            "Share of Voice": st.column_config.TextColumn("Share of Voice"),
        },
    )


# Estiliza coluna de variação semanal preservando valores originais
def _style_weekly_table(display_tbl: pd.DataFrame, theme: dict):
    pos_color = str(theme["positive"])
    neg_color = str(theme["negative"])
    muted_color = str(theme["muted"])

    def _color_variation(val: object) -> str:
        text = str(val)
        if text.startswith("+"):
            return f"color: {pos_color}; font-weight: 700;"
        if text.startswith("-"):
            return f"color: {neg_color}; font-weight: 700;"
        return f"color: {muted_color};"

    try:
        return themed_table(display_tbl, theme).map(_color_variation, subset=["Variação"])
    except Exception:
        return display_tbl


# Renderiza tabela comparativa de Variação Semanal por Banco (RN-25 / RN-26)
def render_weekly_variation_table(
    weekly: dict,
    is_empty: bool,
    theme: dict,
    compact_active_only: bool = False,
) -> None:
    prev_start = weekly["previous_week_start"].strftime("%d/%m/%Y")
    curr_start = weekly["current_week_start"].strftime("%d/%m/%Y")
    status = "Semana atual parcial (em andamento)" if weekly["is_partial"] else "Semana concluída"

    st.caption(
        f"**{status}** · Semana anterior ({prev_start}) vs. semana atual ({curr_start}). "
        "Exibe `n/d` quando a semana anterior possui menos de 5 menções (RN-25)."
    )
    if is_empty:
        render_empty_state("Sem menções no recorte atual; exibindo quadro semanal zerado.")

    raw_tbl = weekly["table"]
    if compact_active_only and not is_empty:
        active_rows = raw_tbl[(raw_tbl["current_week"] > 0) | (raw_tbl["previous_week"] > 0)]
        if not active_rows.empty:
            raw_tbl = active_rows

    display_tbl = pd.DataFrame(
        {
            "Instituição": [get_weekly_bank_cell(str(b), theme["text"]) for b in raw_tbl["bank"]],
            "Banco": raw_tbl["bank"],
            "Semana anterior": raw_tbl["previous_week"].astype(int),
            "Semana atual": raw_tbl["current_week"].astype(int),
            "Variação": [
                v if isinstance(v, str) else format_pct_br(float(v), signed=True)
                for v in raw_tbl["variation_pct"]
            ],
        }
    ).set_index("Banco")

    st.dataframe(
        _style_weekly_table(display_tbl, theme),
        width="stretch",
        hide_index=True,
        row_height=64,
        column_config={
            "Instituição": st.column_config.ImageColumn("Instituição", width=184),
            "Semana anterior": st.column_config.NumberColumn("Semana anterior", format="%d"),
            "Semana atual": st.column_config.NumberColumn("Semana atual", format="%d"),
            "Variação": st.column_config.TextColumn("Variação (%)", width="small"),
        },
    )


# Painel de Distribuição por Fonte (volume de menções por veículo)
def render_source_distribution_card(
    df: pd.DataFrame,
    theme: dict,
    matrix: pd.DataFrame | None = None,
) -> None:
    with st.container(key="bcard_sources"):
        st.html(
            f'<div class="br-card-hdr"><div>'
            f'<div class="br-card-title">{lucide_icon_html("radio-tower", 15)}'
            "Volume por Veículo</div>"
            '<div class="br-card-subtitle">Total de menções capturadas por fonte ativa</div>'
            "</div></div>"
        )
        src_matrix = calculate_source_matrix(df) if matrix is None else matrix
        if src_matrix.empty:
            render_empty_state("Sem menções por fonte no período selecionado.")
            return

        totals = src_matrix.sum(axis=0).sort_values(ascending=True)
        max_count = int(totals.max()) if not totals.empty else 0
        bar_texts = [format_int_br(int(v)) for v in totals.values]

        fig = go.Figure(
            go.Bar(
                x=totals.values,
                y=totals.index.tolist(),
                orientation="h",
                text=bar_texts,
                textposition="outside",
                cliponaxis=False,
                marker=dict(color=str(theme["primary"]), cornerradius=3),
                hovertemplate="<b>%{y}</b><br>Menções: <b>%{x:,d}</b><extra></extra>",
            )
        )
        style_editorial_figure(fig, theme, height=max(240, len(totals) * 34 + 44))
        fig.update_layout(
            bargap=0.32,
            margin=dict(l=4, r=46, t=6, b=20),
            xaxis_range=[0, max_count * 1.22 if max_count > 0 else 10],
        )
        fig.update_xaxes(showgrid=True, gridcolor=str(theme["border"]), griddash="dot")
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig, width="stretch", theme=None, key="bento_source_dist")


# Constrói Heatmap da Matriz Banco x Fonte (RN-28) ordenando linhas/colunas por volume
def render_source_matrix_heatmap(
    matrix: pd.DataFrame,
    theme: dict,
    chart_key: str,
    scroll_key: str,
) -> None:
    if matrix.empty:
        render_empty_state("Não há menções disponíveis para gerar a matriz Banco × Fonte.")
        return

    ordered_rows = matrix.sum(axis=1).sort_values(ascending=False).index
    ordered_cols = matrix.sum(axis=0).sort_values(ascending=False).index
    ordered_matrix = matrix.loc[ordered_rows, ordered_cols]

    fig_mat = px.imshow(
        ordered_matrix,
        text_auto=True,
        aspect="auto",
        color_continuous_scale=list(theme["heat_scale"]),
        labels=dict(x="Veículo", y="Instituição", color="Menções"),
    )
    style_editorial_figure(fig_mat, theme, height=max(260, len(ordered_matrix.index) * 34 + 100))
    fig_mat.update_traces(
        xgap=2,
        ygap=2,
        hovertemplate="<b>%{y}</b> · %{x}<br>Menções: <b>%{z:,d}</b><extra></extra>",
    )
    fig_mat.update_layout(
        coloraxis_showscale=False,
        margin=dict(l=8, r=12, t=8, b=36),
    )
    fig_mat.update_xaxes(
        side="bottom",
        tickmode="array",
        tickvals=ordered_matrix.columns,
        ticktext=["<br>".join(wrap(str(c), 13)) for c in ordered_matrix.columns],
    )
    fig_mat.update_yaxes(
        tickmode="array",
        tickvals=ordered_matrix.index,
        ticktext=["<br>".join(wrap(str(idx), 18)) for idx in ordered_matrix.index],
    )

    min_width = 180 + 54 * len(ordered_matrix.columns)
    st.html(f"<style>.st-key-{scroll_key}_inner {{ min-width: {min_width}px; }}</style>")
    with st.container(key=scroll_key):
        with st.container(key=f"{scroll_key}_inner"):
            st.plotly_chart(fig_mat, width="stretch", theme=None, key=chart_key)


# Painel de Rosca (Donut) comparando Destaques vs. Citações (RN-17 / RN-44)
def render_level_donut_card(df: pd.DataFrame, theme: dict) -> None:
    with st.container(key="bcard_donut"):
        st.html(
            f'<div class="br-card-hdr"><div>'
            f'<div class="br-card-title">{lucide_icon_html("pie-chart", 15)}'
            "Protagonismo Editorial</div>"
            '<div class="br-card-subtitle">Proporção entre manchetes (destaque) e citações no corpo</div>'
            "</div></div>"
        )
        if df.empty:
            render_empty_state("Sem menções no recorte atual.")
            return

        destaques = int((df["level"] == "destaque").sum())
        citacoes = int((df["level"] == "citacao").sum())
        total = destaques + citacoes
        if total == 0:
            render_empty_state("Sem classificações registradas.")
            return

        pct_dest = format_pct_br(round(destaques / total * 100, 1))
        pct_cit = format_pct_br(round(citacoes / total * 100, 1))

        fig = go.Figure(
            go.Pie(
                labels=["Destaques (título)", "Citações (corpo)"],
                values=[destaques, citacoes],
                hole=0.68,
                sort=False,
                marker=dict(
                    colors=[str(theme["highlight_color"]), str(theme["citation_color"])],
                    line=dict(color=str(theme["surface"]), width=2),
                ),
                textinfo="none",
                customdata=[pct_dest, pct_cit],
                hovertemplate="<b>%{label}</b><br>%{value:,d} menções (%{customdata})<extra></extra>",
            )
        )
        style_editorial_figure(fig, theme, height=205)
        fig.update_layout(
            showlegend=False,
            annotations=[
                dict(
                    text=f"<b>{pct_dest}</b><br><span style='font-size:11px'>em título</span>",
                    x=0.5,
                    y=0.5,
                    font=dict(size=15, color=str(theme["text"])),
                    showarrow=False,
                )
            ],
            margin=dict(l=8, r=8, t=6, b=8),
        )
        st.plotly_chart(fig, width="stretch", theme=None, key="bento_level_donut")

        st.html(
            f"""
            <div class="br-split-stats">
                <div class="br-split-box">
                    <div class="br-split-lbl">
                        <span class="br-swatch" style="background:{theme['highlight_color']};"></span>
                        Destaques
                    </div>
                    <div class="br-split-val">{format_int_br(destaques)} ({pct_dest})</div>
                </div>
                <div class="br-split-box">
                    <div class="br-split-lbl">
                        <span class="br-swatch" style="background:{theme['citation_color']};"></span>
                        Citações
                    </div>
                    <div class="br-split-val">{format_int_br(citacoes)} ({pct_cit})</div>
                </div>
            </div>
            """
        )


def format_article_bank_count(bank: str, occurrences: int | None) -> str:
    name = escape(str(bank))
    if pd.isna(occurrences):
        return f"{name} (sem contagem)"
    unit = "vez" if occurrences == 1 else "vezes"
    return f"{name} {format_int_br(occurrences)} {unit}"


# Feed Editorial de Menções Recentes com logos originais e link atribuído (RN-35)
def render_recent_mentions_card(
    df: pd.DataFrame, search_query: str, ranking: pd.DataFrame, limit: int = 8
) -> None:
    with st.container(key="bcard_recent"):
        hdr_l, hdr_r = st.columns([3.2, 0.8], vertical_alignment="center")
        with hdr_l:
            st.html(
                f'<div class="br-card-title">{lucide_icon_html("newspaper", 15)}'
                "Notícias e Menções Recentes</div>"
                '<div class="br-card-subtitle">Últimas matérias capturadas com atribuição direta ao veículo original (RN-35)</div>'
            )
        with hdr_r:
            with st.container(key="btn_view_all"):
                if st.button("Ver todas as menções →", type="tertiary", width="stretch", key="goto_mentions"):
                    st.session_state["active_nav"] = "mentions"
                    st.rerun()

        searched = apply_text_search(df, search_query)
        if searched.empty:
            msg = (
                f"Nenhuma matéria corresponde à busca '{search_query}'."
                if search_query
                else "Nenhuma menção disponível no período selecionado."
            )
            render_empty_state(msg, icon_name="search")
            return

        # A busca seleciona matérias; o detalhamento inclui todos os bancos de cada uma.
        articles = searched.drop_duplicates("article_id")
        if search_query:
            ranking = calculate_ranking(df.loc[df["article_id"].isin(articles["article_id"])])
        totals_by_bank = ranking.set_index("bank")["mentions"]
        article_ts = articles["published_at"].fillna(articles["collected_at"])
        recent = (
            articles.assign(display_ts=to_sao_paulo_series(article_ts))
            .sort_values(["display_ts", "article_id"], ascending=False)
            .head(limit)
        )
        mentions = df.loc[df["article_id"].isin(recent["article_id"])].copy()
        mentions["body_occurrences"] = pd.to_numeric(mentions.get("body_occurrences"), errors="coerce")
        by_article = (
            mentions.sort_values(["body_occurrences", "level", "bank"], ascending=[False, False, True])
            .drop_duplicates(["article_id", "bank"])
            .groupby("article_id", sort=False)
        )

        items_html = []
        ext_icon = lucide_icon_html("external-link", 12)
        for row in recent.itertuples():
            banks = by_article.get_group(row.article_id)
            leader = banks.iloc[0]
            bank_name = str(leader["bank"])
            mark = get_bank_mark_html(bank_name)
            counts = "".join(
                f'<span class="br-bank-count"><img src="{get_bank_logo_uri(bank.bank)}" '
                f'width="20" height="20" alt="">'
                f'{format_article_bank_count(bank.bank, bank.body_occurrences)}</span>'
                for bank in banks.itertuples()
            )
            period_label = ""
            if bank_name in totals_by_bank:
                total = totals_by_bank[bank_name]
                unit = "menção" if total == 1 else "menções"
                period_label = f"{format_int_br(total)} {unit} no recorte"
            is_destaque = leader["level"] == "destaque"
            tag_cls = "br-level-tag is-destaque" if is_destaque else "br-level-tag is-citacao"
            tag_icon = lucide_icon_html("bookmark", 10) if is_destaque else ""
            tag_label = "Destaque" if is_destaque else "Citação"
            time_str = row.display_ts.strftime("%d/%m/%Y · %H:%M")
            safe_url = escape(str(row.url), quote=True)
            safe_title = escape(str(row.title))

            items_html.append(
                f"""
                <article class="br-mention-row">
                    {mark}
                    <div class="br-mention-main">
                        <div class="br-mention-top">
                            <span class="br-mention-bank">{escape(bank_name)}</span>
                            <span class="br-mention-sep">·</span>
                            <span class="br-mention-source">{escape(str(row.source))}</span>
                            <span class="{tag_cls}">{tag_icon}{tag_label}</span>
                            <span class="br-mention-count">{period_label}</span>
                        </div>
                        <a class="br-mention-link" href="{safe_url}" target="_blank" rel="noopener noreferrer">
                            <span>{safe_title}</span>
                            {ext_icon}
                        </a>
                        <div class="br-mention-count br-mention-breakdown"><span>Citações no corpo:</span>{counts}</div>
                    </div>
                    <time class="br-mention-time">{time_str}</time>
                </article>
                """
            )

        st.html(f'<div class="br-feed-list">{"".join(items_html)}</div>')


# Página inicial organizada em 7 zonas verticais hierárquicas usando apenas cálculos existentes
def render_dashboard_home_view(
    filtered_df: pd.DataFrame,
    summary: dict,
    ranking_general: pd.DataFrame,
    total_mentions: int,
    search_query: str,
    theme: dict,
) -> None:
    if summary["insufficient_data"]:
        render_rn34_banner(int(summary["days_collected"]))

    weekly = calculate_weekly_variation(filtered_df, all_banks=ALL_BANKS)
    matrix = calculate_source_matrix(filtered_df)

    # 2. Indicadores Estratégicos (acima da dobra)
    render_kpi_strip(filtered_df, summary, total_mentions, weekly)

    # 3. Evolução Temporal
    render_section_divider(
        "Evolução Temporal",
        "trending-up",
        "Série diária contínua com preenchimento de zeros (RN-22) e limiar estatístico 2σ (RN-27)",
    )
    with st.container(key="bcard_trend"):
        delta_inline = compute_aggregate_weekly_delta(weekly) or (
            f"<span>{summary['days_collected']} dia(s) na janela selecionada</span>"
        )
        st.html(
            f"""
            <div class="br-card-hdr">
                <div>
                    <div class="br-card-title">{lucide_icon_html("trending-up", 15)}Evolução Diária das Menções</div>
                    <div class="br-trend-stat">
                        <span class="br-trend-big">{format_int_br(total_mentions)}</span>
                        <span class="br-kpi-foot">{delta_inline}</span>
                    </div>
                </div>
            </div>
            """
        )
        trend_fig, peak_count = build_daily_trend_chart(
            filtered_df, theme, show_threshold=True, height=275
        )
        if trend_fig is None:
            render_empty_state("Sem registros no intervalo selecionado para construir a série diária.")
        else:
            st.plotly_chart(trend_fig, width="stretch", theme=None, key="bento_trend_plot")
            if peak_count == 0:
                st.caption(
                    "Nenhum pico atípico detectado no intervalo "
                    "(exige histórico mínimo de 14 dias anteriores e volume acima de média + 2σ — RN-27)."
                )

    # 4. Participação na Mídia e Rankings
    render_section_divider(
        "Participação na Mídia e Rankings",
        "bar-chart-3",
        "Share of Voice institucional (RN-23 / RN-24) e qualidade de exposição editorial",
    )
    sov_col, donut_col = st.columns([1.6, 1.0], gap="medium")
    with sov_col:
        with st.container(key="bcard_ranking_mini"):
            r_hdr, r_seg = st.columns([1.35, 1.0], vertical_alignment="center")
            with r_hdr:
                title_suffix = " (amostra parcial)" if summary["insufficient_data"] else ""
                st.html(
                    f'<div class="br-card-title">{lucide_icon_html("bar-chart-3", 15)}'
                    f"Ranking & Share of Voice{escape(title_suffix)}</div>"
                )
            with r_seg:
                mode_choice = st.segmented_control(
                    "Recorte de ranking",
                    options=["Geral", "Destaques"],
                    default="Geral",
                    label_visibility="collapsed",
                    key="bento_sov_mode",
                )
            active_ranking = (
                calculate_highlights_ranking(filtered_df, all_banks=ALL_BANKS)
                if mode_choice == "Destaques"
                else ranking_general
            )
            if int(active_ranking["mentions"].sum()) == 0:
                render_empty_state("Sem menções registradas neste recorte de classificação.")
            else:
                fig_sov = build_editorial_ranking_chart(
                    active_ranking,
                    insufficient_data=summary["insufficient_data"],
                    theme=theme,
                    max_items=10,
                )
                st.plotly_chart(fig_sov, width="stretch", theme=None, key="bento_sov_plot")

            with st.container(key="btn_goto_analytics"):
                if st.button(
                    "Abrir ranking completo dos 14 bancos →",
                    type="tertiary",
                    key="home_to_analytics",
                ):
                    st.session_state["active_nav"] = "analytics"
                    st.rerun()

    with donut_col:
        render_level_donut_card(filtered_df, theme)

    # 5. Comparativos entre Instituições (variação semanal já calculada na home)
    render_section_divider(
        "Comparativo entre Instituições",
        "git-compare-arrows",
        "Evolução semanal banco a banco (segunda a domingo · America/Sao_Paulo — RN-25 / RN-26)",
    )
    with st.container(key="bcard_home_weekly"):
        wk_l, wk_r = st.columns([3.0, 1.0], vertical_alignment="center")
        with wk_l:
            st.html(
                f'<div class="br-card-title">{lucide_icon_html("git-compare-arrows", 15)}'
                "Quadro Comparativo Semanal</div>"
            )
        with wk_r:
            with st.container(key="btn_goto_compare"):
                if st.button(
                    "Comparar dois bancos →",
                    type="tertiary",
                    width="stretch",
                    key="home_to_compare",
                ):
                    st.session_state["active_nav"] = "compare"
                    st.rerun()
        render_weekly_variation_table(
            weekly,
            is_empty=filtered_df.empty,
            theme=theme,
            compact_active_only=True,
        )

    # 6. Análise de Fontes (Distribuição + Heatmap Banco x Fonte já calculados)
    render_section_divider(
        "Análise de Fontes",
        "radio-tower",
        "Distribuição de cobertura por veículo e matriz de concentração Banco × Fonte (RN-28)",
    )
    src_left, src_right = st.columns([1.0, 1.55], gap="medium")
    with src_left:
        render_source_distribution_card(filtered_df, theme, matrix=matrix)
    with src_right:
        with st.container(key="bcard_home_matrix"):
            st.html(
                f'<div class="br-card-hdr"><div>'
                f'<div class="br-card-title">{lucide_icon_html("grid-3x3", 15)}'
                "Matriz Instituição × Veículo</div>"
                '<div class="br-card-subtitle">Cruzamento de menções ordenado por volume total</div>'
                "</div></div>"
            )
            render_source_matrix_heatmap(
                matrix,
                theme=theme,
                chart_key="home_matrix_heat",
                scroll_key="matrix_scroll_home",
            )

    # 7. Notícias Recentes
    render_section_divider(
        "Notícias Recentes",
        "newspaper",
        "Clipping recente filtrado pelos critérios ativos",
    )
    render_recent_mentions_card(filtered_df, search_query, ranking_general, limit=8)


# Página dedicada de Ranking completo (RN-23 / RN-24) e Matriz Banco × Fonte (RN-28)
def render_analytics_view(
    filtered_df: pd.DataFrame,
    summary: dict,
    ranking_general: pd.DataFrame,
    theme: dict,
) -> None:
    if summary["insufficient_data"]:
        render_rn34_banner(int(summary["days_collected"]))

    if not summary["insufficient_data"] and int(ranking_general["mentions"].sum()) > 0:
        leaders = ranking_general[
            (ranking_general["position"] == 1) & (ranking_general["mentions"] > 0)
        ]
        with st.container(key="bcard_leaders"):
            cols = st.columns(max(1, len(leaders)))
            for col, row in zip(cols, leaders.itertuples()):
                with col:
                    render_bank_header(
                        str(row.bank),
                        subtitle=(
                            f"1º lugar · {format_int_br(int(row.mentions))} menções "
                            f"({format_pct_br(float(row.share_of_voice))})"
                        ),
                    )

    with st.container(key="bcard_full_ranking"):
        st.html(
            f'<div class="br-card-title">{lucide_icon_html("bar-chart-3", 15)}'
            "Ranking & Share of Voice Completo</div>"
        )
        tab_gen, tab_high = st.tabs(["Geral", "Apenas Destaques"])

        for tab, rk_df, key_suffix in (
            (tab_gen, ranking_general, "gen"),
            (tab_high, calculate_highlights_ranking(filtered_df, all_banks=ALL_BANKS), "high"),
        ):
            with tab:
                if int(rk_df["mentions"].sum()) == 0:
                    render_empty_state("Nenhuma menção encontrada neste recorte.")
                else:
                    fig = build_editorial_ranking_chart(
                        rk_df,
                        insufficient_data=summary["insufficient_data"],
                        theme=theme,
                    )
                    st.plotly_chart(fig, width="stretch", theme=None, key=f"full_rk_{key_suffix}")

                with st.expander("Ver tabela completa dos 14 bancos monitorados"):
                    render_ranking_dataframe(rk_df, theme)

    with st.container(key="bcard_matrix"):
        st.html(
            f'<div class="br-card-hdr"><div>'
            f'<div class="br-card-title">{lucide_icon_html("grid-3x3", 15)}'
            "Matriz Banco × Fonte (RN-28)</div>"
            '<div class="br-card-subtitle">Distribuição completa de menções entre instituições e portais</div>'
            "</div></div>"
        )
        matrix = calculate_source_matrix(filtered_df)
        if matrix.empty:
            render_empty_state("Não há menções disponíveis para gerar a matriz Banco × Fonte.")
            return

        render_source_matrix_heatmap(
            matrix,
            theme=theme,
            chart_key="full_matrix_heat",
            scroll_key="matrix_scroll_full",
        )

        with st.expander("Ver tabela numérica da Matriz Banco × Fonte"):
            matrix_tbl = matrix.copy()
            matrix_tbl.index.name = "Instituição"
            st.dataframe(themed_table(matrix_tbl, theme), width="stretch")


# Página dedicada ao comparativo direto entre dois bancos
def render_bank_comparison(filtered_df: pd.DataFrame, theme: dict) -> None:
    ranking = calculate_ranking(filtered_df, all_banks=ALL_BANKS)
    highlights_ranking = calculate_highlights_ranking(filtered_df, all_banks=ALL_BANKS)

    ranked_active = ranking.loc[ranking["mentions"] > 0, "bank"].tolist()
    defaults = ranked_active + [b for b in ALL_BANKS if b not in ranked_active]
    default_a = defaults[0]
    default_b = next(b for b in defaults if b != default_a)

    sel_a, sel_b = st.columns(2, gap="medium")
    with sel_a:
        bank_a = st.selectbox("Instituição A", ALL_BANKS, index=ALL_BANKS.index(default_a), key="v2_bank_a")
    with sel_b:
        bank_b = st.selectbox("Instituição B", ALL_BANKS, index=ALL_BANKS.index(default_b), key="v2_bank_b")

    col_a, col_b = st.columns(2, gap="medium")
    for idx, (col, bank) in enumerate(((col_a, bank_a), (col_b, bank_b))):
        with col:
            with st.container(key=f"bcard_cmp_{idx}"):
                rk_row = ranking.loc[ranking["bank"] == bank].iloc[0]
                hi_row = highlights_ranking.loc[highlights_ranking["bank"] == bank].iloc[0]
                bank_df = filtered_df[filtered_df["bank"] == bank] if not filtered_df.empty else filtered_df
                mentions = int(rk_row["mentions"])
                destaques = int(hi_row["mentions"])
                citacoes = int((bank_df["level"] == "citacao").sum()) if "level" in bank_df else 0
                sov = format_pct_br(float(rk_row["share_of_voice"]))
                body_occ = (
                    int(pd.to_numeric(bank_df["body_occurrences"], errors="coerce").fillna(0).sum())
                    if "body_occurrences" in bank_df.columns
                    else 0
                )
                sub = f"{int(rk_row['position'])}º no ranking geral" if mentions > 0 else "Sem menções no período"
                render_bank_header(bank, subtitle=sub)

                m1, m2, m3, m4, m5 = st.columns(5)
                m1.metric("Menções", format_int_br(mentions))
                m2.metric("Destaques", format_int_br(destaques))
                m3.metric("Citações", format_int_br(citacoes))
                m4.metric("Share", sov)
                m5.metric("No corpo", format_int_br(body_occ))

    if bank_a == bank_b:
        st.html(
            f'<div class="br-notice-bar">{lucide_icon_html("alert-triangle", 16)}'
            "<span>Selecione duas instituições distintas para visualizar os gráficos comparativos.</span></div>"
        )
        return
    if filtered_df.empty:
        render_empty_state("Não há menções no recorte selecionado.")
        return

    bounds = get_active_date_bounds(filtered_df)
    if bounds is not None:
        with st.container(key="bcard_cmp_daily"):
            st.html(
                f'<div class="br-card-title">{lucide_icon_html("trending-up", 15)}'
                "Evolução Diária Comparativa (RN-22)</div>"
            )
            calendar = pd.date_range(bounds[0], bounds[1], freq="D")
            fig_cmp = go.Figure()
            for idx_b, bank in enumerate((bank_a, bank_b)):
                b_daily = detect_daily_peaks(filtered_df[filtered_df["bank"] == bank])
                if b_daily.empty:
                    series = pd.Series(0, index=calendar)
                else:
                    s = b_daily.set_index("date")["mentions"]
                    s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
                    series = s.reindex(calendar, fill_value=0).astype(int)

                brand_cfg = BANK_BRANDS.get(bank, {})
                color = get_bank_color(bank, theme)
                dash = brand_cfg.get("dash", "solid")
                symbol = brand_cfg.get("symbol", "circle")
                if idx_b == 1 and color.lower() == get_bank_color(bank_a, theme).lower():
                    dash = "dot"

                fig_cmp.add_trace(
                    go.Scatter(
                        x=calendar,
                        y=series.values,
                        mode="lines+markers",
                        name=bank,
                        line=dict(color=color, width=2.4, shape="linear", dash=dash),
                        marker=dict(size=6, color=color, symbol=symbol),
                        hovertemplate=(
                            f"<b>{escape(bank)}</b><br>%{{x|%d/%m/%Y}}<br>"
                            "Menções: <b>%{y:,d}</b><extra></extra>"
                        ),
                    )
                )
            style_editorial_figure(fig_cmp, theme, height=340)
            fig_cmp.update_layout(
                legend=dict(orientation="h", y=1.12, x=0, yanchor="bottom"),
            )
            fig_cmp.update_xaxes(type="date", tickformat="%d/%m/%Y")
            fig_cmp.update_yaxes(rangemode="tozero", tickformat=",d")
            st.plotly_chart(fig_cmp, width="stretch", theme=None, key="v2_cmp_daily_plot")

    sources = filtered_df.attrs.get("selected_sources") or sorted(filtered_df["source"].dropna().unique())
    if sources:
        with st.container(key="bcard_cmp_sources"):
            st.html(
                f'<div class="br-card-title">{lucide_icon_html("radio-tower", 15)}'
                "Presença Comparativa por Fonte</div>"
            )
            matrix = calculate_source_matrix(filtered_df).reindex(
                index=[bank_a, bank_b],
                columns=sources,
                fill_value=0,
            )
            fig_bar = go.Figure()
            for bank in (bank_a, bank_b):
                vals = matrix.loc[bank].astype(int).values
                fig_bar.add_trace(
                    go.Bar(
                        x=sources,
                        y=vals,
                        name=bank,
                        marker=dict(color=get_bank_color(bank, theme), cornerradius=3),
                        hovertemplate=(
                            f"<b>{escape(bank)}</b> · %{{x}}<br>"
                            "Menções: <b>%{y:,d}</b><extra></extra>"
                        ),
                    )
                )
            style_editorial_figure(fig_bar, theme, height=340)
            fig_bar.update_layout(
                barmode="group",
                legend=dict(orientation="h", y=1.12, x=0, yanchor="bottom"),
            )
            fig_bar.update_yaxes(rangemode="tozero", tickformat=",d")
            st.plotly_chart(fig_bar, width="stretch", theme=None, key="v2_cmp_sources_plot")


# Página dedicada a Série Diária com Picos (RN-22/27) e Variação Semanal (RN-25/26)
def render_trends_view(filtered_df: pd.DataFrame, theme: dict) -> None:
    with st.container(key="bcard_peaks_full"):
        st.html(
            f'<div class="br-card-title">{lucide_icon_html("trending-up", 15)}'
            "Série Diária e Detecção de Picos (RN-22 / RN-27)</div>"
        )
        fig, peak_count = build_daily_trend_chart(filtered_df, theme, show_threshold=True, height=350)
        if fig is None:
            render_empty_state("Não há dados no período selecionado para construir a série diária.")
        else:
            st.plotly_chart(fig, width="stretch", theme=None, key="v2_full_peaks_plot")
            if peak_count == 0:
                st.caption(
                    "Nenhum pico atípico (`is_peak == True`) detectado neste intervalo "
                    "(exige histórico mínimo de 14 dias prévios e volume > média + 2σ — RN-27)."
                )

    with st.container(key="bcard_weekly_full"):
        st.html(
            f'<div class="br-card-title">{lucide_icon_html("git-compare-arrows", 15)}'
            "Variação Semanal por Banco (RN-25 / RN-26)</div>"
        )
        weekly = calculate_weekly_variation(filtered_df, all_banks=ALL_BANKS)
        render_weekly_variation_table(
            weekly,
            is_empty=filtered_df.empty,
            theme=theme,
            compact_active_only=False,
        )


# Página dedicada à tabela completa de menções com busca, logos e link original (RN-35)
def render_mentions_view(filtered_df: pd.DataFrame, search_query: str, theme: dict) -> None:
    with st.container(key="bcard_mentions_table"):
        st.html(
            f'<div class="br-card-hdr"><div>'
            f'<div class="br-card-title">{lucide_icon_html("messages-square", 15)}'
            "Menções & Artigos com Atribuição (RN-35)</div>"
            '<div class="br-card-subtitle">Base detalhada de matérias monitoradas e classificação editorial</div>'
            "</div></div>"
        )
        f_col1, f_col2 = st.columns([1.0, 1.4])
        with f_col1:
            level_filter = st.segmented_control(
                "Classificação",
                options=["Todos", "destaque", "citacao"],
                default="Todos",
                key="mentions_level_seg",
            )
        with f_col2:
            bank_filter = st.multiselect(
                "Filtrar por instituição",
                options=ALL_BANKS,
                default=[],
                placeholder="Todos os 14 bancos",
                key="mentions_bank_multi",
            )

        working = apply_text_search(filtered_df, search_query)
        if not working.empty and level_filter in ("destaque", "citacao"):
            working = working[working["level"] == level_filter]
        if not working.empty and bank_filter:
            working = working[working["bank"].isin(bank_filter)]

        if working.empty:
            render_empty_state(
                "Nenhuma menção encontrada para os critérios selecionados.",
                icon_name="search",
            )
            return

        article_date = working["published_at"].fillna(working["collected_at"])
        working = working.assign(
            article_date=to_sao_paulo_series(article_date),
            date_origin=working["published_at"].notna().map({True: "Publicação", False: "Coleta"}),
        ).sort_values("article_date", ascending=False)

        mentions_table = pd.DataFrame(
            {
                "Data": working["article_date"],
                "Origem": working["date_origin"],
                "Logo": [get_bank_logo_uri(str(b)) for b in working["bank"]],
                "Banco": working["bank"],
                "Fonte": working["source"],
                "Nível": working["level"].map(
                    {"destaque": "Destaque (título)", "citacao": "Citação (corpo)"}
                ).fillna(working["level"]),
                "Título": working["title"],
                "Artigo": working["url"],
            }
        )
        st.dataframe(
            themed_table(mentions_table, theme),
            width="stretch",
            hide_index=True,
            row_height=38,
            column_config={
                "Data": st.column_config.DatetimeColumn(
                    "Data (Brasília)",
                    format="DD/MM/YYYY HH:mm",
                    timezone=TZ,
                ),
                "Origem": st.column_config.TextColumn("Origem", width="small"),
                "Logo": st.column_config.ImageColumn("", width="small"),
                "Banco": st.column_config.TextColumn("Instituição", width="medium"),
                "Fonte": st.column_config.TextColumn("Veículo", width="medium"),
                "Nível": st.column_config.TextColumn("Classificação", width="medium"),
                "Título": st.column_config.TextColumn("Título da matéria", width="large"),
                "Artigo": st.column_config.LinkColumn(
                    "Matéria original",
                    help="Link clicável para a publicação original (RN-35)",
                    display_text="Abrir matéria ↗",
                ),
            },
        )


def main() -> None:
    radar_favicon = LUCIDE_DIR / "radar.svg"
    st.set_page_config(
        page_title="BankRadar · Inteligência de Mídia",
        page_icon=str(radar_favicon) if radar_favicon.is_file() else None,
        layout="wide",
    )
    theme = get_theme_palette()
    inject_editorial_design_system(theme)

    try:
        with st.spinner("Sincronizando menções do banco de dados..."):
            raw_df = get_cached_mentions()
    except Exception as exc:
        st.error(f"Não foi possível carregar os dados do banco: {exc}")
        render_sidebar_footer(theme)
        st.stop()

    raw_summary = build_report_summary(raw_df)
    active_nav = render_sidebar_navigation(raw_summary)
    render_sidebar_footer(theme)

    filtered_df, search_query = render_top_controls(raw_df, active_nav)
    summary = build_report_summary(filtered_df)
    ranking_general = calculate_ranking(filtered_df, all_banks=ALL_BANKS)
    total_mentions = int(ranking_general["mentions"].sum())

    if active_nav == "dashboard":
        render_dashboard_home_view(
            filtered_df,
            summary,
            ranking_general,
            total_mentions,
            search_query,
            theme,
        )
    elif active_nav == "mentions":
        render_mentions_view(filtered_df, search_query, theme)
    elif active_nav == "analytics":
        render_analytics_view(filtered_df, summary, ranking_general, theme)
    elif active_nav == "compare":
        render_bank_comparison(filtered_df, theme)
    elif active_nav == "trends":
        render_trends_view(filtered_df, theme)


if __name__ == "__main__":
    main()
