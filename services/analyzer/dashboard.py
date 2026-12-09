import base64
from html import escape
from pathlib import Path
from textwrap import wrap

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv


ANALYZER_DIR = Path(__file__).resolve().parent
LOGOS_DIR = ANALYZER_DIR / "assets" / "logos"

# Garante leitura do .env local mesmo quando executado fora de services/analyzer.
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
FONT_FAMILY = 'Inter, "Segoe UI", Arial, sans-serif'

LIGHT_PALETTE = {
    "mode": "light", "canvas": "#F8FAFC", "surface": "#FFFFFF", "border": "#E2E8F0",
    "text": "#0F172A", "muted": "#64748B", "primary": "#2563EB", "leader": "#059669",
    "negative": "#DC2626", "peak": "#D97706", "threshold": "#64748B",
    "sidebar_bg": "#0F172A", "sidebar_border": "#334155", "sidebar_text": "#F8FAFC",
    "sidebar_muted": "#CBD5E1", "sidebar_btn_bg": "#1E293B", "sidebar_btn_hover": "#334155",
    "sidebar_btn_border": "#475569", "sidebar_tag_bg": "#1E3A5F",
    "warn_bg": "#FFFBEB", "warn_text": "#78350F", "info_bg": "#EFF6FF", "info_text": "#1E3A5F",
    "heat_scale": ["#EFF6FF", "#BFDBFE", "#60A5FA", "#2563EB", "#1E40AF"],
    "template": "plotly_white", "hover_bg": "#0F172A", "hover_text": "#FFFFFF",
}

DARK_PALETTE = {
    "mode": "dark", "canvas": "#0B1220", "surface": "#141F31", "border": "#35455C",
    "text": "#F1F5F9", "muted": "#AFBDD0", "primary": "#78ADFF", "leader": "#42D6A2",
    "negative": "#FF9292", "peak": "#F7B955", "threshold": "#A3B5CD",
    "sidebar_bg": "#0D1626", "sidebar_border": "#304058", "sidebar_text": "#F1F5F9",
    "sidebar_muted": "#B5C3D5", "sidebar_btn_bg": "#1D2C42", "sidebar_btn_hover": "#2C405B",
    "sidebar_btn_border": "#50647D", "sidebar_tag_bg": "#253F62",
    "warn_bg": "#342817", "warn_text": "#FFDC9C", "info_bg": "#192D47", "info_text": "#C2DEFF",
    "heat_scale": ["#1B2A40", "#253F62", "#315B91", "#457BC1", "#69A0DC"],
    "template": "plotly_dark", "hover_bg": "#E2E8F0", "hover_text": "#0F172A",
}

BANK_BRANDS: dict[str, dict[str, str]] = {
    "Banco do Brasil": {
        "color": "#0038A8", "dark_color": "#5F91FF",
        "initials": "BB",
        "logo": "banco-do-brasil.png",
    },
    "Bradesco": {"color": "#CC092F", "dark_color": "#F7617D", "initials": "BRA", "logo": "bradesco.png"},
    "Itaú": {"color": "#EC7000", "initials": "ITA", "logo": "itau.png"},
    "Santander": {"color": "#EC0000", "initials": "SAN", "logo": "santander.png"},
    "Caixa Econômica Federal": {
        "color": "#005CA9", "dark_color": "#52B4F8",
        "initials": "CEF",
        "logo": "caixa.png",
    },
    "Banco Safra": {"color": "#0C2340", "dark_color": "#83A9C9", "initials": "SAF", "logo": "safra.png"},
    "BTG Pactual": {"color": "#001E62", "dark_color": "#829DF4", "initials": "BTG", "logo": "btg-pactual.png"},
    "Banco Inter": {"color": "#FF7A00", "initials": "INT", "logo": "banco-inter.png"},
    "Nubank": {"color": "#820AD1", "dark_color": "#B877EF", "initials": "NU", "logo": "nubank.png"},
    "C6 Bank": {"color": "#1A1A1A", "dark_color": "#CED4DC", "initials": "C6", "logo": "c6-bank.png"},
    "Banco BMG": {"color": "#FF6B00", "initials": "BMG", "logo": "banco-bmg.png"},
    "Banco Pan": {"color": "#00A8E8", "initials": "PAN", "logo": "banco-pan.png"},
    "Sicredi": {"color": "#3FA110", "initials": "SIC", "logo": "sicredi.png"},
    "Sicoob": {"color": "#003641", "dark_color": "#60C7BB", "initials": "SCO", "logo": "sicoob.png"},
}


def get_theme_palette() -> dict:
    context = getattr(st, "context", None)
    theme = getattr(context, "theme", None)
    mode = "dark" if getattr(theme, "type", "light") == "dark" else "light"

    # O menu pode trocar o tema no navegador antes da próxima execução Python.
    components = getattr(st.components, "v2", None)
    if components is not None:
        sync_theme = components.component(
            "bankradar_theme_sync",
            js="""
            export default function({data, setStateValue, parentElement}) {
                const app = parentElement.host.closest(".stApp");
                if (!app) return;
                let last = data;
                const sync = () => {
                    const mode = getComputedStyle(app).colorScheme;
                    if ((mode === "dark" || mode === "light") && mode !== last) {
                        last = mode;
                        setStateValue("mode", mode);
                    }
                };
                const observer = new MutationObserver(sync);
                observer.observe(app, {attributes: true, attributeFilter: ["class", "style"]});
                sync();
                return () => observer.disconnect();
            }
            """,
        )
        key = "bankradar_theme"
        previous = st.session_state.get(key, {}).get("mode") or mode
        with st.container(key="theme_sync"):
            result = sync_theme(key=key, data=previous, on_mode_change=lambda: None)
        mode = result.get("mode") or mode

    return DARK_PALETTE if mode == "dark" else LIGHT_PALETTE


def get_bank_color(bank_name: str, palette: dict) -> str:
    brand = BANK_BRANDS[bank_name]
    if palette["mode"] == "dark":
        return brand.get("dark_color", brand["color"])
    return brand["color"]


def inject_custom_css(palette: dict) -> None:
    st.html(
        f"""
        <style>
        .st-key-theme_sync {{ display: none; }}
        .stApp {{
            font-family: {FONT_FAMILY}; background: {palette['canvas']};
            --br-gap: 16px; --br-radius: 12px; --br-border: 1px solid {palette['border']};
        }}
        .stMainBlockContainer {{
            max-width: 1440px; padding: 4rem clamp(16px, 3vw, 48px) 4rem;
            color: {palette['text']};
        }}
        .stMain h3 {{ color: {palette['text']}; font: 650 1.2rem/1.4 {FONT_FAMILY}; }}
        [data-testid="stHeader"] {{ background: {palette['canvas']}; color: {palette['text']}; }}
        [data-testid="stHeader"] button {{ color: {palette['text']}; background: {palette['canvas']}; }}
        [data-testid="stExpandSidebarButton"] [aria-hidden="true"] {{ color: {palette['text']}; }}
        .stMain label, .stMain details summary {{ color: {palette['text']}; }}
        .stMain details {{ background: {palette['surface']}; border-color: {palette['border']}; }}
        .stMain [data-testid="stCaptionContainer"] {{ color: {palette['muted']}; }}
        .stMain hr {{ border-color: {palette['border']}; }}
        .stMain [role="tab"] {{ color: {palette['muted']}; font-weight: 550; }}
        .stMain [role="tab"][aria-selected="true"] {{ color: {palette['primary']}; }}
        .stMain [role="tab"] .react-aria-SelectionIndicator {{ background: {palette['primary']}; }}
        .stMain [data-testid="stPlotlyChart"] {{
            background: {palette['surface']}; border: var(--br-border);
            border-radius: var(--br-radius); overflow: clip;
        }}
        [data-testid="stSidebar"] {{ background: {palette['sidebar_bg']}; }}
        [data-testid="stSidebar"] :is(h3, label, hr) {{ color: {palette['sidebar_text']}; }}
        [data-testid="stSidebar"] hr {{ border-color: {palette['sidebar_border']}; margin-block: 8px; }}
        [data-testid="stSidebar"] [data-tag] {{ background: {palette['sidebar_tag_bg']}; color: {palette['sidebar_text']}; }}
        [data-testid="stSidebar"] h3 {{ font: 600 .875rem/1.5 {FONT_FAMILY}; }}
        [data-testid="stSidebar"] button[kind="secondary"] {{
            background: {palette['sidebar_btn_bg']}; border: 1px solid {palette['sidebar_btn_border']}; color: {palette['sidebar_text']};
        }}
        [data-testid="stSidebar"] button[kind="secondary"]:hover {{ background: {palette['sidebar_btn_hover']}; }}
        [data-testid="stSidebar"] button[aria-controls="stSidebar"] {{ color: {palette['sidebar_text']}; }}
        .br-brand {{ color: {palette['sidebar_text']}; font: 700 1.5rem/1.25 {FONT_FAMILY}; }}
        .br-brand small {{ display: block; color: {palette['sidebar_muted']}; font: 400 .875rem/1.6 {FONT_FAMILY}; }}
        .br-heading {{
            display: flex; align-items: end; justify-content: space-between;
            flex-wrap: wrap; gap: 8px var(--br-gap); padding-bottom: 8px;
        }}
        .br-heading h1 {{ color: {palette['text']}; font: 700 clamp(1.75rem,3vw,2.25rem)/1.2 {FONT_FAMILY};
            letter-spacing: -.035em; padding: 0; margin: 0; }}
        .br-heading p, .br-period, .br-eyebrow {{ color: {palette['muted']}; margin: 4px 0 0; }}
        .br-period, .br-eyebrow {{ font-size: .8125rem; font-weight: 600; }}
        .br-period time, .br-kpi-value {{ white-space: nowrap; font-variant-numeric: tabular-nums; }}
        .br-kpi-grid {{
            display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 144px), 1fr));
            gap: 12px; margin: 8px 0 16px;
        }}
        .br-kpi-card {{
            background: {palette['surface']}; border: var(--br-border); border-radius: var(--br-radius);
            padding: var(--br-gap); display: flex; flex-direction: column; gap: 8px;
            min-width: 0; container-type: inline-size;
        }}
        .br-kpi-label {{ color: {palette['muted']}; font-size: .8125rem; font-weight: 600; }}
        .br-kpi-value {{ color: {palette['text']}; font-size: clamp(1.125rem, 16cqi, 2rem);
            font-weight: 650; line-height: 1.2; letter-spacing: -.025em; margin-top: auto; }}
        .br-bank-header {{
            display: flex; align-items: center; gap: 12px; padding: 12px var(--br-gap);
            background: {palette['surface']}; border: var(--br-border); border-radius: var(--br-radius);
        }}
        .br-bank-mark, .br-bank-mark img, .br-bank-mark svg {{
            width: 44px; height: 44px; flex: 0 0 44px; display: block;
            object-fit: contain; border-radius: 50%;
        }}
        .br-bank-name {{ color: {palette['text']}; font-size: 1rem; font-weight: 650; line-height: 1.3; }}
        .br-bank-caption {{ color: {palette['muted']}; font-size: .8125rem; }}
        [role="alert"]:has([data-testid="stAlertContentWarning"]) {{
            background: {palette['warn_bg']}; color: {palette['warn_text']}; border-inline-start: 4px solid {palette['peak']};
            border-radius: 8px;
        }}
        [data-testid="stAlertContentWarning"] {{ color: {palette['warn_text']}; }}
        .stAlertContainer:has([data-testid="stAlertContentInfo"]) {{
            background: {palette['info_bg']}; border-inline-start: 4px solid {palette['primary']}; border-radius: 8px;
        }}
        [data-testid="stAlertContentInfo"] {{ color: {palette['info_text']}; }}
        .st-key-matrix_viewport {{ overflow-x: auto; }}
        @media (max-width: 680px) {{
            .stMainBlockContainer {{ padding-inline: 16px; }}
            .br-kpi-grid {{ gap: 8px; }}
            .stMain [role="tablist"] {{ gap: 0 12px; }}
            .stMain [role="tablist"]:has(> [role="tab"]:nth-child(4)) {{
                display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); height: auto;
            }}
        }}
        </style>
        """,
    )


def _style_figure(fig: go.Figure, palette: dict, *, height: int | None = None) -> go.Figure:
    layout: dict = {
        "template": palette["template"],
        "paper_bgcolor": palette['surface'], "plot_bgcolor": palette['surface'],
        "font": {"color": palette['text'], "family": FONT_FAMILY, "size": 12},
        "title_font": {"size": 16}, "title_x": .04,
        "separators": ",.",
        "hoverlabel": {"bgcolor": palette["hover_bg"], "font_color": palette["hover_text"], "align": "left"},
        "legend": {"orientation": "h", "yref": "container", "y": 0, "x": 0,
                   "yanchor": "bottom", "font": {"size": 12}},
        "margin": {"l": 16, "r": 20, "t": 56, "b": 48},
    }
    if height is not None:
        layout["height"] = height
    fig.update_layout(**layout)
    axes = dict(automargin=True, zerolinecolor=palette['border'], tickfont_color=palette['muted'],
                title_font=dict(size=12, color=palette['muted']), title_standoff=8)
    fig.update_xaxes(**axes, showgrid=False, nticks=5)
    fig.update_yaxes(**axes, gridcolor=palette['border'])
    return fig


def _logo_data_uri(bank_name: str) -> str | None:
    brand = BANK_BRANDS[bank_name]
    configured_path = LOGOS_DIR / brand["logo"]
    candidates = [configured_path]
    alternate_suffix = ".svg" if configured_path.suffix.lower() == ".png" else ".png"
    candidates.append(configured_path.with_suffix(alternate_suffix))

    for path in candidates:
        if not path.is_file():
            continue
        mime = "image/svg+xml" if path.suffix.lower() == ".svg" else "image/png"
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{encoded}"
    return None


def _fallback_avatar_svg(bank_name: str) -> str:
    brand = BANK_BRANDS[bank_name]
    initials = escape(brand["initials"])
    color = brand["color"]
    return (
        '<svg viewBox="0 0 48 48" role="img" aria-label="Logo alternativo">'
        f'<circle cx="24" cy="24" r="24" fill="{color}"/>'
        f'<text x="24" y="25" text-anchor="middle" dominant-baseline="middle" '
        'fill="#FFFFFF" font-family="Arial, sans-serif" font-size="13" '
        f'font-weight="700">{initials}</text></svg>'
    )


def render_bank_header(bank_name: str) -> None:
    """Renderiza logo local ou avatar SVG sem depender de recursos externos."""
    logo_uri = _logo_data_uri(bank_name)
    mark = (
        f'<img src="{logo_uri}" alt="Logo {escape(bank_name)}">'
        if logo_uri
        else _fallback_avatar_svg(bank_name)
    )
    st.markdown(
        f"""
        <div class="br-bank-header">
            <div class="br-bank-mark">{mark}</div>
            <div>
                <div class="br-bank-name">{escape(bank_name)}</div>
                <div class="br-bank-caption">Banco monitorado</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_kpi_cards(items: list[tuple[str, str]]) -> None:
    cards = "".join(
        (
            '<div class="br-kpi-card">'
            f'<div class="br-kpi-label">{escape(label)}</div>'
            f'<div class="br-kpi-value">{escape(value)}</div>'
            "</div>"
        )
        for label, value in items
    )
    st.markdown(f'<div class="br-kpi-grid">{cards}</div>', unsafe_allow_html=True)


@st.cache_data(ttl=300, show_spinner=False)
def get_cached_mentions() -> pd.DataFrame:
    return load_mentions()


def to_sao_paulo_series(series: pd.Series) -> pd.Series:
    try:
        ts = pd.to_datetime(series, errors="coerce")
    except (ValueError, TypeError):
        ts = pd.to_datetime(series, errors="coerce", utc=True)

    if ts.dt.tz is None:
        return ts.dt.tz_localize(TZ)
    return ts.dt.tz_convert(TZ)


def format_pct_br(value: float, signed: bool = False) -> str:
    prefix = "+" if (signed and value > 0) else ""
    formatted = f"{prefix}{value:.1f}".replace(".", ",")
    return f"{formatted}%"


def render_sidebar(raw_df: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.html('<div class="br-brand">BankRadar<small>Media Intelligence</small></div>')

    if st.sidebar.button("Atualizar dados", width="stretch"):
        st.cache_data.clear()
        st.rerun()

    st.sidebar.divider()
    st.sidebar.subheader("Filtros")

    if raw_df.empty:
        today = pd.Timestamp.now(tz=TZ).date()
        selected_sources: list[str] = []
        start_date = end_date = today
        st.sidebar.multiselect("Fontes", options=[], default=[], disabled=True)
        st.sidebar.date_input(
            "Período de coleta",
            value=(today, today),
            disabled=True,
            format="DD/MM/YYYY",
        )
        filtered_df = raw_df.copy()
    else:
        available_sources = sorted(raw_df["source"].dropna().unique().tolist())
        selected_sources = st.sidebar.multiselect(
            "Fontes",
            options=available_sources,
            default=available_sources,
            placeholder="Selecione ao menos uma fonte",
        )

        collected_sp = to_sao_paulo_series(raw_df["collected_at"])
        min_date = collected_sp.min().date()
        max_date = collected_sp.max().date()
        selected_dates = st.sidebar.date_input(
            "Período de coleta",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            format="DD/MM/YYYY",
        )

        if isinstance(selected_dates, (tuple, list)):
            if len(selected_dates) == 2:
                start_date, end_date = selected_dates
            elif len(selected_dates) == 1:
                start_date = end_date = selected_dates[0]
            else:
                start_date, end_date = min_date, max_date
        else:
            start_date = end_date = selected_dates

        dates_only = collected_sp.dt.date
        mask = (
            raw_df["source"].isin(selected_sources)
            & (dates_only >= start_date)
            & (dates_only <= end_date)
        )
        filtered_df = raw_df.loc[mask].copy()

    filtered_df.attrs["date_range"] = (start_date, end_date)
    filtered_df.attrs["selected_sources"] = selected_sources

    current_ranking = calculate_ranking(filtered_df, all_banks=ALL_BANKS)
    csv_bytes = current_ranking.to_csv(index=False).encode("utf-8-sig")
    st.sidebar.divider()
    st.sidebar.subheader("Exportação")
    st.sidebar.download_button(
        label="Baixar ranking (CSV)",
        data=csv_bytes,
        file_name="ranking_bankradar.csv",
        mime="text/csv",
        width="stretch",
    )
    return filtered_df


def render_page_header(summary: dict, ranking_general: pd.DataFrame, date_range: tuple) -> None:
    start, end = date_range
    st.html(
        '<header class="br-heading"><div><h1>Visão geral</h1>'
        '<p>Monitoramento de presença na mídia do setor bancário</p></div>'
        f'<div class="br-period">Período selecionado<br><time>{start:%d/%m/%Y}</time>'
        f' a <time>{end:%d/%m/%Y}</time></div></header>'
    )
    if summary["period_start"] is not None and summary["period_end"] is not None:
        start_fmt = pd.Timestamp(summary["period_start"]).strftime("%d/%m/%Y")
        end_fmt = pd.Timestamp(summary["period_end"]).strftime("%d/%m/%Y")
        if (start_fmt, end_fmt) != (start.strftime("%d/%m/%Y"), end.strftime("%d/%m/%Y")):
            st.caption(f"Registros no período de {start_fmt} a {end_fmt}")
    else:
        st.caption("Período analisado: **sem registros no recorte atual**")

    if summary["insufficient_data"]:
        st.warning(
            f"**Dados insuficientes para destacar a liderança.** "
            f"Dias coletados no recorte: **{summary['days_collected']}**. "
            "Com menos de 14 dias, pequenas diferenças no ranking podem ser ruído estatístico (RN-34)."
        )
    elif not ranking_general.empty and int(ranking_general.iloc[0]["mentions"]) > 0:
        st.markdown('<div class="br-eyebrow">Líder do período</div>', unsafe_allow_html=True)
        render_bank_header(str(ranking_general.iloc[0]["bank"]))


def render_kpis(summary: dict, total_mentions: int) -> None:
    _render_kpi_cards(
        [
            ("Total de menções", f"{total_mentions:,}".replace(",", ".")),
            ("Artigos analisados", f"{summary['articles_analyzed']:,}".replace(",", ".")),
            ("Fontes ativas", f"{summary['active_sources']:,}".replace(",", ".")),
            ("Dias coletados", f"{summary['days_collected']:,}".replace(",", ".")),
        ]
    )


def build_ranking_chart(
    ranking_df: pd.DataFrame,
    insufficient_data: bool,
    title: str,
    palette: dict,
) -> go.Figure:
    active = ranking_df[ranking_df["mentions"] > 0].iloc[::-1].copy()
    labels = [f"{row.position}º {row.bank}" for row in active.itertuples()]
    colors = [
        palette['leader']
        if (not insufficient_data and row.position == 1)
        else palette['primary']
        for row in active.itertuples()
    ]
    bar_texts = [
        f"{row.mentions} ({format_pct_br(row.share_of_voice)})"
        for row in active.itertuples()
    ]
    hover_pct = [format_pct_br(row.share_of_voice) for row in active.itertuples()]
    max_share = float(active["share_of_voice"].max()) if not active.empty else 0.0
    chart_title = f"{title} (parcial)" if insufficient_data else title

    fig = go.Figure(
        go.Bar(
            x=active["share_of_voice"],
            y=labels,
            orientation="h",
            marker_color=colors,
            text=bar_texts,
            textposition="outside",
            cliponaxis=False,
            customdata=list(zip(active["bank"], active["position"], active["mentions"], hover_pct)),
            hovertemplate=(
                "<b>%{customdata[1]}º %{customdata[0]}</b><br>"
                "Menções: %{customdata[2]}<br>"
                "Share of Voice: %{customdata[3]}<extra></extra>"
            ),
        )
    )
    _style_figure(fig, palette, height=max(256, len(active) * 48 + 112))
    fig.update_layout(
        title=chart_title,
        xaxis_title="Participação nas menções (%)",
        yaxis_title="",
        bargap=.42,
        margin_r=88,
        xaxis_range=[0, max_share * 1.28 if max_share > 0 else 10.0],
    )
    fig.update_yaxes(showgrid=False, tickmode="array", tickvals=labels,
                     ticktext=["<br>".join(wrap(label, 18)) for label in labels])
    fig.update_xaxes(showgrid=True, gridcolor=palette['border'])
    return fig


def format_ranking_table(ranking_df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Posição": [f"{pos}º" for pos in ranking_df["position"]],
            "Banco": ranking_df["bank"],
            "Menções": ranking_df["mentions"],
            "Share of Voice": [format_pct_br(val) for val in ranking_df["share_of_voice"]],
        }
    )


def render_ranking_section(df: pd.DataFrame, summary: dict, ranking_general: pd.DataFrame, palette: dict) -> None:
    st.subheader("Ranking & Share of Voice")
    tab_general, tab_highlights = st.tabs(["Geral", "Apenas Destaques"])
    insufficient = summary["insufficient_data"]

    with tab_general:
        if int(ranking_general["mentions"].sum()) == 0:
            st.info("Nenhuma menção encontrada para os filtros selecionados.")
        else:
            st.plotly_chart(
                build_ranking_chart(ranking_general, insufficient, "Menções gerais", palette),
                width="stretch",
                theme=None,
                key="chart_ranking_general",
            )
        with st.expander("Ver tabela completa (todos os 14 bancos monitorados)"):
            st.dataframe(format_ranking_table(ranking_general), width="stretch", hide_index=True)

    with tab_highlights:
        ranking_highlights = calculate_highlights_ranking(df, all_banks=ALL_BANKS)
        if int(ranking_highlights["mentions"].sum()) == 0:
            st.info("Nenhuma menção classificada como 'destaque' no período selecionado.")
        else:
            st.plotly_chart(
                build_ranking_chart(
                    ranking_highlights,
                    insufficient,
                    "Menções em destaque",
                    palette,
                ),
                width="stretch",
                theme=None,
                key="chart_ranking_highlights",
            )
        with st.expander("Ver tabela completa de destaques"):
            st.dataframe(format_ranking_table(ranking_highlights), width="stretch", hide_index=True)


def render_source_matrix_section(df: pd.DataFrame, palette: dict) -> None:
    st.subheader("Matriz Banco × Fonte")
    matrix = calculate_source_matrix(df)
    if matrix.empty:
        st.info("Não há menções disponíveis para gerar a matriz Banco × Fonte.")
        return

    fig = px.imshow(
        matrix,
        text_auto=True,
        aspect="auto",
        color_continuous_scale=palette["heat_scale"],
        labels=dict(x="Fonte", y="Banco", color="Menções"),
    )
    _style_figure(fig, palette, height=max(320, len(matrix.index) * 40 + 160))
    fig.update_traces(xgap=2, ygap=2,
                      hovertemplate="<b>%{y}</b><br>%{x}<br>Menções: %{z:,d}<extra></extra>")
    fig.update_layout(margin_t=16, coloraxis_colorbar=dict(
        orientation="h", thickness=8, len=.6, xref="container", x=.5, xanchor="center",
        yref="container", y=.01, yanchor="bottom", title_side="top", tickangle=0,
    ))
    fig.update_xaxes(side="bottom", tickmode="array", tickvals=matrix.columns,
                     ticktext=["<br>".join(wrap(name, 12)) for name in matrix.columns])
    fig.update_yaxes(tickmode="array", tickvals=matrix.index,
                     ticktext=["<br>".join(wrap(name, 18)) for name in matrix.index])
    # Em telas estreitas, a rolagem fica restrita à matriz.
    min_width = 160 + 48 * len(matrix.columns)
    st.html(f"<style>.st-key-matrix_plot {{ min-width: {min_width}px; }}</style>")
    with st.container(key="matrix_viewport"):
        with st.container(key="matrix_plot"):
            st.plotly_chart(fig, width="stretch", theme=None, key="chart_source_matrix")

    matrix_table = matrix.copy()
    matrix_table.index.name = "Banco"
    st.dataframe(matrix_table, width="stretch")


def _comparison_stats(
    df: pd.DataFrame,
    bank_name: str,
    ranking: pd.DataFrame,
    highlights_ranking: pd.DataFrame,
) -> dict[str, int | float]:
    bank_df = df[df["bank"] == bank_name] if not df.empty else df
    ranking_row = ranking.loc[ranking["bank"] == bank_name]
    highlights_row = highlights_ranking.loc[highlights_ranking["bank"] == bank_name]
    mentions = int(ranking_row.iloc[0]["mentions"]) if not ranking_row.empty else 0
    highlights = int(highlights_row.iloc[0]["mentions"]) if not highlights_row.empty else 0
    share = float(ranking_row.iloc[0]["share_of_voice"]) if not ranking_row.empty else 0.0
    body_occurrences = (
        int(pd.to_numeric(bank_df["body_occurrences"], errors="coerce").fillna(0).sum())
        if "body_occurrences" in bank_df.columns
        else 0
    )
    return {
        "mentions": mentions,
        "highlights": highlights,
        "citations": int((bank_df["level"] == "citacao").sum()) if "level" in bank_df else 0,
        "share": share,
        "body_occurrences": body_occurrences,
    }


def _render_comparison_card(
    df: pd.DataFrame,
    bank_name: str,
    ranking: pd.DataFrame,
    highlights_ranking: pd.DataFrame,
) -> None:
    stats = _comparison_stats(df, bank_name, ranking, highlights_ranking)
    render_bank_header(bank_name)
    _render_kpi_cards(
        [
            ("Menções totais", str(stats["mentions"])),
            ("Destaques", str(stats["highlights"])),
            ("Citações", str(stats["citations"])),
            ("Share of Voice", format_pct_br(float(stats["share"]))),
            ("Ocorrências no corpo", str(stats["body_occurrences"])),
        ]
    )


def _comparison_date_range(df: pd.DataFrame) -> tuple[pd.Timestamp, pd.Timestamp] | None:
    date_range = df.attrs.get("date_range")
    if date_range:
        return pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
    if df.empty:
        return None
    dates = to_sao_paulo_series(df["collected_at"])
    return dates.min().tz_localize(None).normalize(), dates.max().tz_localize(None).normalize()


def render_bank_comparison(filtered_df: pd.DataFrame, palette: dict) -> None:
    st.subheader("Comparativo entre bancos")
    st.caption("Todos os indicadores abaixo respeitam o período e as fontes selecionados na barra lateral.")

    ranking = calculate_ranking(filtered_df, all_banks=ALL_BANKS)
    highlights_ranking = calculate_highlights_ranking(filtered_df, all_banks=ALL_BANKS)
    ranked_active = ranking.loc[ranking["mentions"] > 0, "bank"].tolist()
    defaults = ranked_active + [bank for bank in ALL_BANKS if bank not in ranked_active]
    bank_a_default = defaults[0]
    bank_b_default = next(bank for bank in defaults if bank != bank_a_default)

    selector_a, selector_b = st.columns(2)
    with selector_a:
        bank_a = st.selectbox("Banco A", ALL_BANKS, index=ALL_BANKS.index(bank_a_default))
    with selector_b:
        bank_b = st.selectbox("Banco B", ALL_BANKS, index=ALL_BANKS.index(bank_b_default))

    card_a, card_b = st.columns(2)
    with card_a:
        _render_comparison_card(filtered_df, bank_a, ranking, highlights_ranking)
    with card_b:
        _render_comparison_card(filtered_df, bank_b, ranking, highlights_ranking)

    if bank_a == bank_b:
        st.warning("Selecione bancos diferentes para visualizar os gráficos comparativos.")
        return
    if filtered_df.empty:
        st.info("Não há menções no recorte atual. Os indicadores permanecem zerados.")
        return

    date_range = _comparison_date_range(filtered_df)
    if date_range is not None:
        calendar = pd.date_range(date_range[0], date_range[1], freq="D")
        daily = pd.DataFrame(index=calendar)
        for bank in (bank_a, bank_b):
            bank_daily = detect_daily_peaks(filtered_df[filtered_df["bank"] == bank])
            if bank_daily.empty:
                daily[bank] = 0
                continue
            mentions = bank_daily.set_index("date")["mentions"]
            mentions.index = pd.to_datetime(mentions.index).tz_localize(None).normalize()
            daily[bank] = mentions.reindex(calendar, fill_value=0).astype(int)

        fig_daily = go.Figure()
        for bank in (bank_a, bank_b):
            fig_daily.add_trace(
                go.Scatter(
                    x=daily.index,
                    y=daily[bank],
                    mode="lines+markers",
                    name=bank,
                    line=dict(color=get_bank_color(bank, palette), width=2.5),
                    marker=dict(size=6),
                    hovertemplate=f"<b>{escape(bank)}</b><br>%{{x|%d/%m/%Y}}<br>Menções: %{{y}}<extra></extra>",
                )
            )
        _style_figure(fig_daily, palette, height=390)
        fig_daily.update_layout(
            title="Evolução diária",
            xaxis_title="Data de coleta",
            yaxis_title="Menções",
        )
        fig_daily.update_xaxes(type="date", tickformat="%d/%m/%Y")
        fig_daily.update_yaxes(rangemode="tozero", tickformat=",d", nticks=6)
        st.plotly_chart(fig_daily, width="stretch", theme=None, key="chart_bank_comparison_daily")

    sources = filtered_df.attrs.get("selected_sources") or sorted(filtered_df["source"].dropna().unique())
    if sources:
        source_matrix = calculate_source_matrix(filtered_df).reindex(
            index=[bank_a, bank_b],
            columns=sources,
            fill_value=0,
        )
        source_comparison = (
            source_matrix.rename_axis(index="bank", columns="source")
            .reset_index()
            .melt(id_vars="bank", var_name="source", value_name="mentions")
        )
        fig_sources = px.bar(
            source_comparison,
            x="source",
            y="mentions",
            color="bank",
            barmode="group",
            color_discrete_map={
                bank_a: get_bank_color(bank_a, palette),
                bank_b: get_bank_color(bank_b, palette),
            },
            labels={"source": "Fonte", "mentions": "Menções", "bank": "Banco"},
            title="Presença por fonte",
        )
        fig_sources.update_traces(hovertemplate="%{x}<br>Menções: %{y}<extra>%{fullData.name}</extra>")
        _style_figure(fig_sources, palette, height=410)
        fig_sources.update_yaxes(rangemode="tozero", tickformat=",d", nticks=6)
        st.plotly_chart(fig_sources, width="stretch", theme=None, key="chart_bank_comparison_sources")


def render_weekly_variation_section(df: pd.DataFrame, palette: dict) -> None:
    st.subheader("Variação Semanal")
    weekly = calculate_weekly_variation(df, all_banks=ALL_BANKS)
    prev_start = weekly["previous_week_start"].strftime("%d/%m/%Y")
    curr_start = weekly["current_week_start"].strftime("%d/%m/%Y")
    status_label = "Semana atual parcial (em andamento)" if weekly["is_partial"] else "Semana concluída"

    st.caption(
        f"**{status_label}** · Semanas iniciadas em {prev_start} e {curr_start}. "
        "A variação aparece como `n/d` quando há menos de 5 menções na semana anterior."
    )
    if df.empty:
        st.info("Sem menções no recorte atual; exibindo quadro semanal zerado.")

    raw_table = weekly["table"]
    display_table = pd.DataFrame(
        {
            "Banco": raw_table["bank"],
            "Semana anterior": raw_table["previous_week"].astype(int),
            "Semana atual": raw_table["current_week"].astype(int),
            "Variação": [
                val if isinstance(val, str) else format_pct_br(float(val), signed=True)
                for val in raw_table["variation_pct"]
            ],
        }
    )
    def variation_style(value: str) -> str:
        color = palette['leader'] if value.startswith("+") else palette['muted']
        if value.startswith("-"):
            color = palette['negative']
        return f"color: {color}; background-color: {palette['surface']}"

    st.dataframe(display_table.style.map(variation_style, subset=["Variação"]),
                 width="stretch", hide_index=True, row_height=32,
                 column_config={"Variação": st.column_config.TextColumn(alignment="right")})


def render_daily_peaks_section(df: pd.DataFrame, palette: dict) -> None:
    st.subheader("Série Diária e Picos de Menções")
    daily_df = detect_daily_peaks(df)
    if daily_df.empty:
        st.info("Não há dados no período selecionado para construir a série diária.")
        return

    date_range = _comparison_date_range(df)
    if date_range is not None:
        calendar = pd.date_range(date_range[0], date_range[1], freq="D", tz=TZ)
        daily_df = daily_df.set_index("date").reindex(calendar).rename_axis("date").reset_index()
        daily_df["mentions"] = daily_df["mentions"].fillna(0).astype(int)
        daily_df["is_peak"] = daily_df["is_peak"].fillna(False).astype(bool)

    dates_iso = pd.to_datetime(daily_df["date"], utc=True).dt.strftime("%Y-%m-%d")
    dates_br = pd.to_datetime(daily_df["date"], utc=True).dt.strftime("%d/%m/%Y")
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=dates_iso,
            y=daily_df["mentions"],
            mode="lines+markers",
            name="Menções diárias",
            line=dict(color=palette['primary'], width=2.5),
            marker=dict(size=6, color=palette['primary']),
            customdata=dates_br,
            hovertemplate="Data: %{customdata}<br>Menções: %{y}<extra></extra>",
        )
    )

    if daily_df["threshold"].notna().any():
        threshold_hover = [
            f"{val:.1f}".replace(".", ",") if pd.notna(val) else "n/d"
            for val in daily_df["threshold"]
        ]
        fig.add_trace(
            go.Scatter(
                x=dates_iso,
                y=daily_df["threshold"],
                mode="lines",
                name="Limiar de pico (média + 2σ)",
                line=dict(color=palette['threshold'], width=1.8, dash="dash"),
                customdata=list(zip(dates_br, threshold_hover)),
                hovertemplate="Data: %{customdata[0]}<br>Limiar: %{customdata[1]}<extra></extra>",
            )
        )

    peaks_df = daily_df.loc[daily_df["is_peak"]]
    if not peaks_df.empty:
        peaks_iso = pd.to_datetime(peaks_df["date"], utc=True).dt.strftime("%Y-%m-%d")
        peaks_br = pd.to_datetime(peaks_df["date"], utc=True).dt.strftime("%d/%m/%Y")
        peaks_thresh = [
            f"{val:.1f}".replace(".", ",") if pd.notna(val) else "n/d"
            for val in peaks_df["threshold"]
        ]
        fig.add_trace(
            go.Scatter(
                x=peaks_iso,
                y=peaks_df["mentions"],
                mode="markers",
                name="Pico detectado",
                marker=dict(color=palette['peak'], size=12, symbol="diamond", line=dict(width=2, color=palette['surface'])),
                customdata=list(zip(peaks_br, peaks_thresh)),
                hovertemplate=(
                    "<b>Pico atípico</b><br>Data: %{customdata[0]}<br>Menções: %{y}<br>"
                    "Limiar (média + 2σ): %{customdata[1]}<extra></extra>"
                ),
            )
        )

    _style_figure(fig, palette, height=400)
    fig.update_layout(
        xaxis_title="Data (horário de São Paulo)",
        yaxis_title="Menções",
    )
    fig.update_xaxes(type="date", tickformat="%d/%m/%Y")
    fig.update_yaxes(rangemode="tozero")
    st.plotly_chart(fig, width="stretch", theme=None, key="chart_daily_peaks")

    if peaks_df.empty:
        st.caption(
            "Nenhum pico atípico (`is_peak == True`) detectado neste intervalo "
            "(requer ao menos 14 dias anteriores de histórico e volume acima de média + 2σ — RN-27)."
        )


def render_latest_mentions_section(df: pd.DataFrame) -> None:
    st.subheader("Últimas menções")
    if df.empty:
        st.info("Nenhuma menção encontrada para exibição na tabela de atribuição.")
        return

    # A consulta já retorna a coleta em collected_at quando falta a publicação.
    article_date = df["published_at"].fillna(df["collected_at"])
    working = df.assign(
        article_date=pd.to_datetime(article_date, utc=True).dt.tz_convert(TZ),
        date_source=df["published_at"].notna().map({True: "Publicação", False: "Coleta"}),
    ).sort_values("article_date", ascending=False)
    mentions_table = pd.DataFrame(
        {
            "Data": working["article_date"],
            "Origem da data": working["date_source"],
            "Fonte": working["source"],
            "Banco": working["bank"],
            "Nível": working["level"],
            "Título": working["title"],
            "Artigo": working["url"],
        }
    )
    st.dataframe(
        mentions_table,
        width="stretch",
        hide_index=True,
        row_height=36,
        column_config={
            "Data": st.column_config.DatetimeColumn(
                "Data (Brasília)",
                width=184,
                format="DD/MM/YYYY HH:mm",
                timezone=TZ,
                help="Data de publicação ou, quando indisponível, de coleta. Horário de Brasília.",
            ),
            "Fonte": st.column_config.TextColumn("Fonte", width="medium"),
            "Banco": st.column_config.TextColumn("Banco", width=184),
            "Nível": st.column_config.SelectboxColumn(
                "Nível", width=108, options=["destaque", "citacao"],
                format_func=lambda level: f"◆ {level}" if level == "destaque" else level,
                help="Classificação da menção: destaque ou citacao",
            ),
            "Título": st.column_config.TextColumn("Título da matéria", width="large"),
            "Artigo": st.column_config.LinkColumn(
                "Artigo original",
                help="Link direto para a publicação original (RN-35)",
                display_text="Abrir artigo ↗",
            ),
        },
    )


def main() -> None:
    st.set_page_config(page_title="BankRadar", page_icon="📊", layout="wide")
    palette = get_theme_palette()
    inject_custom_css(palette)

    try:
        with st.spinner("Carregando menções do banco de dados..."):
            raw_df = get_cached_mentions()
    except Exception as exc:
        st.error(f"Não foi possível carregar os dados do banco: {exc}")
        st.stop()

    filtered_df = render_sidebar(raw_df)
    summary = build_report_summary(filtered_df)
    ranking_general = calculate_ranking(filtered_df, all_banks=ALL_BANKS)
    total_mentions = int(ranking_general["mentions"].sum())

    render_page_header(summary, ranking_general, filtered_df.attrs["date_range"])
    overview_tab, comparison_tab, trends_tab, articles_tab = st.tabs(
        ["Visão Geral", "Comparar Bancos", "Tendências & Picos", "Artigos Recentes"]
    )

    with overview_tab:
        render_kpis(summary, total_mentions)
        render_ranking_section(filtered_df, summary, ranking_general, palette)
        st.divider()
        render_source_matrix_section(filtered_df, palette)

    with comparison_tab:
        render_bank_comparison(filtered_df, palette)

    with trends_tab:
        render_weekly_variation_section(filtered_df, palette)
        st.divider()
        render_daily_peaks_section(filtered_df, palette)

    with articles_tab:
        render_latest_mentions_section(filtered_df)


if __name__ == "__main__":
    main()
