"""Design System & Brand Tokens for LokaRasa Kitchen Dashboard (v5 Polish)."""

BRAND = {
    "name": "LokaRasa Kitchen",
    "tagline": "Cita Rasa Nusantara, Ritme Modern",
    "primary": "#163F4D",        # Deep Executive Slate Teal
    "primary_mid": "#1F5668",    # Rich Teal
    "primary_dark": "#0E2A33",   # Midnight Teal
    "primary_soft": "#EBF3F5",   # Soft Teal Tint
    "secondary": "#D97736",      # Warm Terracotta Spice
    "secondary_dark": "#B85C22", # Deep Terracotta
    "secondary_soft": "#FFF4EC", # Soft Terracotta Tint
    "accent": "#2A9D8F",         # Fresh Pandan Teal
    "gold": "#C8962E",           # Warm Turmeric Gold
    "background": "#F3F6F9",     # Clean Modern Off-White Canvas
    "surface": "#FFFFFF",        # Pure White Card
    "surface_alt": "#F8FAFC",    # Subtle Card Subsurface
    "text": "#0F172A",           # Slate 900 (Contrast > 15:1 on white)
    "text_muted": "#475569",     # Slate 600 (Contrast > 7:1 on white)
    "success": "#15803D",        # Forest Emerald (WCAG AA+)
    "success_bg": "#F0FDF4",
    "warning": "#B45309",        # Deep Amber (WCAG AA+)
    "warning_bg": "#FFFBEB",
    "danger": "#B91C1C",         # Crimson Red (WCAG AA+)
    "danger_bg": "#FEF2F2",
    "neutral": "#64748B",        # Cool Slate
    "border": "#E2E8F0",
}

CHART_PALETTE = [
    BRAND["primary"],
    BRAND["secondary"],
    BRAND["accent"],
    BRAND["gold"],
    "#6D597A",
    "#3B82A6",
]

SPACING = {
    "xs": "8px",
    "sm": "16px",
    "md": "24px",
    "radius": "14px",
}


def apply_plotly_theme(
    fig,
    title=None,
    subtitle=None,
    height=420,
    show_legend=None,
    legend_y=-0.24,
    bottom_margin=None,
    right_margin=28,
):
    """Menerapkan design token dan tipografi modern ke setiap grafik Plotly.

    - Memastikan judul & subjudul tidak pernah terpotong atau tertimpa modebar.
    - Legend otomatis ditempatkan rapi di bawah plot tanpa menabrak judul sumbu-X.
    - Hanya menampilkan legend bila jumlah seri > 1 (kecuali di-override).
    """
    title_text = None
    if title:
        if subtitle:
            title_text = (
                f"<b>{title}</b>"
                f"<br><span style='font-size:11.5px;color:{BRAND['text_muted']};font-weight:400;'>{subtitle}</span>"
            )
        else:
            title_text = f"<b>{title}</b>"

    if show_legend is None:
        has_multiple_series = len(fig.data) > 1
        is_heatmap = any(getattr(tr, "type", "") in ("heatmap", "image") for tr in fig.data)
        show_legend = has_multiple_series and (not is_heatmap)

    if bottom_margin is None:
        bottom_margin = 96 if show_legend else 54
    top_margin = 80 if subtitle else (58 if title else 24)

    fig.update_layout(
        title=dict(
            text=title_text,
            font=dict(
                family="Plus Jakarta Sans, Inter, Segoe UI, sans-serif",
                size=14.5,
                color=BRAND["text"],
            ),
            x=0.0,
            xanchor="left",
            y=0.965,
            yanchor="top",
        )
        if title_text
        else None,
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color=BRAND["text"]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        autosize=True,
        margin=dict(l=52, r=right_margin, t=top_margin, b=bottom_margin),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="top",
            y=legend_y,
            xanchor="left",
            x=0.0,
            title_text="",
            bgcolor="rgba(255,255,255,0.0)",
            borderwidth=0,
            font=dict(size=11.5, color=BRAND["text"]),
            itemsizing="constant",
            tracegroupgap=8,
        ),
        hoverlabel=dict(
            bgcolor=BRAND["primary_dark"],
            bordercolor=BRAND["primary_dark"],
            font_size=12,
            font_family="Inter, Segoe UI, sans-serif",
            font_color="#FFFFFF",
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor=BRAND["border"],
        linewidth=1,
        tickfont=dict(color=BRAND["text_muted"], size=11.5),
        title_font=dict(color=BRAND["text_muted"], size=12),
        title_standoff=10,
        automargin=True,
    )
    fig.update_yaxes(
        gridcolor="#EDF2F7",
        gridwidth=1,
        zeroline=False,
        linecolor=BRAND["border"],
        tickfont=dict(color=BRAND["text_muted"], size=11.5),
        title_font=dict(color=BRAND["text_muted"], size=12),
        title_standoff=8,
        automargin=True,
    )
    return fig
