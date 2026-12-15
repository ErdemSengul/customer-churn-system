"""ChurnShield'ın ortak arayüz bileşenleri."""
from base64 import b64encode
from html import escape
import streamlit as st


def svg_url(svg):
    return "data:image/svg+xml;base64," + b64encode(svg.encode()).decode()


def fabric():
    # İnce çizgilerle, farklı genişliklere uyum sağlayan dokuma motifi.
    lines = []
    for i in range(42):
        u = i/41
        lines.append(f'<path d="M-30 {130+u*120:.2f} C148 {185-135*u:.2f} 193 {-74+150*u:.2f} 344 {58+u*80:.2f} C476 {180+70*u:.2f} 523 {-75+240*u:.2f} 680 {-22+54*u:.2f}"/>')
    return svg_url("""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 165" preserveAspectRatio="none">
    <defs><linearGradient id="g"><stop stop-color="#77e8ce" stop-opacity="0"/>
    <stop offset=".39" stop-color="#76eace" stop-opacity=".75"/>
    <stop offset=".68" stop-color="#bcf5d8" stop-opacity=".85"/>
    <stop offset="1" stop-color="#d4be84" stop-opacity=".9"/></linearGradient></defs>
    <g stroke="url(#g)" fill="none" stroke-width=".85">""" + "".join(lines) + "</g></svg>")


ICONS = [
    '<circle cx="9" cy="8" r="3"/><path d="M2 20v-2a6 6 0 0 1 12 0v2M16 5a3 3 0 0 1 0 6m1 3q5 1 5 6"/>',
    '<path d="M12 3 2 20h20L12 3Zm0 6v5m0 3v.2"/>',
    '<path d="M3 18a10 10 0 1 1 18 0M12 14l5-5"/><circle cx="12" cy="14" r="1.6"/>',
    '<path d="m4 9 5-5M4 9l5 5M5 9h10a5.5 5.5 0 1 1 0 11H9"/>'
]


def theme():
    css = """
    <style>
    :root{--ink:#12283a;--mute:#576b7c;--line:#dfe7ea;--teal:#09786b}
    [data-testid="stAppViewContainer"],[data-testid="stMain"]{background:#f4f7f8}
    [data-testid="stHeader"]{background:transparent;height:2.6rem}
    [data-testid="stDecoration"]{display:none}
    .block-container{padding:3.35rem clamp(1.15rem,3.2vw,3.8rem) 4rem;max-width:1550px}
    [data-testid="stSidebar"]{background:linear-gradient(166deg,#11283b,#0b1e2e 68%,#102938)}
    [data-testid="stSidebarUserContent"]{padding:0 1.05rem 2rem}
    [data-testid="stSidebarHeader"]{height:2.45rem;padding:0 1rem}
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.32rem}
    [data-testid="stSidebar"] [data-testid="stButton"] button{
      justify-content:flex-start!important;text-align:left;padding:.52rem .85rem;
      background:transparent;color:#d4e1e8;border:1px solid transparent;border-radius:10px;
      min-height:42px;transition:background .15s}
    [data-testid="stSidebar"] [data-testid="stButton"] button p{font-size:.9rem;font-weight:500}
    [data-testid="stSidebar"] [data-testid="stButton"] button:hover{background:#223d4c;color:white}
    [data-testid="stSidebar"] [data-testid="stButton"] button[kind="primary"]{
      color:#a0fae5;background:#17474a;border-color:#28605e;box-shadow:inset 3px 0 #63dfc5}
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{
      font-size:.65rem;letter-spacing:.15em;font-weight:700;color:#90a9bb;margin:0;padding:.85rem 0 .35rem .8rem}
    .brand{display:flex;align-items:center;gap:11px;margin:0 0 .7rem .45rem;padding-bottom:1.2rem;border-bottom:1px solid #294050}
    .brand strong{font-size:1.23rem;letter-spacing:-.045em;color:#fff}
    .brand b{color:#70e6c9;font-weight:600}
    .brand small{display:block;color:#a0b8c6;letter-spacing:.08em;font-size:10px;margin-top:2px}
    .banner{position:relative;isolation:isolate;overflow:hidden;border-radius:21px;
      background:linear-gradient(108deg,#102939 10%,#124144 65%,#165c56);
      margin-bottom:12px;padding:23px 30px 25px;box-shadow:0 6px 18px #142b3c0b}
    .banner:before{content:"";position:absolute;inset:0 0 0 49%;background:url("FABRIC") no-repeat right center;background-size:100% 100%;z-index:-1}
    .banner small{font-size:10px;font-weight:700;color:#9ce9d5;letter-spacing:.16em}
    .banner h1{font-size:clamp(1.6rem,2.6vw,2.45rem);letter-spacing:-.04em;line-height:1.2;color:#fff;padding:7px 0}
    .banner p{color:#d6e8e7;font-size:14px;margin:0;max-width:54%;line-height:1.45}
    .meta{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;
      color:#627685;font-size:12px;margin-bottom:14px;font-weight:500}
    .meta strong{color:#1c5e57;letter-spacing:.08em;font-size:11px}
    [data-testid="stMain"] h2{letter-spacing:-.035em;font-size:1.65rem;color:var(--ink)}
    [data-testid="stMain"] h3{letter-spacing:-.025em;font-size:1.1rem;color:var(--ink)}
    [data-testid="stMain"] [data-testid="stCaptionContainer"] p{color:var(--mute);font-size:.81rem}
    [data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"],
    [data-testid="stMain"] [data-testid="stForm"],
    [data-testid="stMain"] [data-testid="stMetric"]{
      border-color:var(--line);border-radius:16px;background:#fff;box-shadow:0 3px 10px #1a344006}
    [data-testid="stMain"] [data-testid="stMetric"]{padding:17px 19px;position:relative;border:1px solid var(--line)}
    [data-testid="stMetricValue"]{font-variant-numeric:tabular-nums;font-weight:650;letter-spacing:-.045em;color:#142f40}
    [data-testid="stMetricLabel"] p{color:#526775;font-weight:500;font-size:.85rem}
    [data-testid="stMain"] [data-baseweb="select"]>div,
    [data-testid="stMain"] [data-baseweb="input"]{border-radius:10px;background:#fff;border-color:#d5e0e5}
    [data-testid="stMain"] button{border-radius:10px;font-weight:600}
    [data-testid="stMain"] [data-testid="stDataFrame"]{border-radius:14px;overflow:hidden}
    .threshold{display:flex;align-items:center;gap:12px;justify-content:flex-end;flex-wrap:wrap;
       min-height:40px;margin-top:25px;font-size:13px;color:#526775}
    .threshold b{background:#dff2ed;color:#096052;padding:6px 11px;border-radius:8px}
    .editorial{font-size:12px;color:#546e7d;line-height:1.55}
    .insight{background:#e7f3ef;border:1px solid #c9e8de;padding:14px 18px;color:#154c46;
             font-size:14px;border-radius:12px;line-height:1.55}
    [class*="st-key-chart_"]{background:white;border-radius:16px!important;box-shadow:0 3px 10px #1a344006}
    [data-testid="stAppDeployButton"]{display:none}
    [data-testid="stSidebar"] [data-testid="stButton"] button>div{justify-content:flex-start;width:100%}
    .chart-head{display:flex;align-items:center;justify-content:space-between;gap:8px;font-weight:650;color:#162e40;letter-spacing:-.02em;font-size:17px}
    .chart-head span{background:#f0f4f6;font-size:11px;color:#546877;padding:4px 8px;border-radius:6px;white-space:nowrap}
    @media(max-width:760px){.block-container{padding:3.6rem 1rem 2rem}.banner{padding:20px}
      .banner:before{left:48%;opacity:.32}.banner p{max-width:100%}.threshold{margin-top:0;justify-content:flex-start}}
    """
    for n,(path,bg,fg) in enumerate(zip(ICONS,["#e2f4ef","#fff0dc","#e9edff","#f3eafa"],
                                            ["#087769","#b76612","#4a60bb","#8249a2"])):
        url=svg_url(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" stroke="{fg}" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round">{path}</svg>')
        css+=f'.st-key-kpi_{n} [data-testid="stMetric"]:after{{content:"";position:absolute;right:13px;bottom:17px;width:34px;height:34px;background:{bg} url("{url}") center/19px no-repeat;border-radius:11px}}'
    st.markdown(css.replace("FABRIC",fabric()) + """@media(min-width:761px) and (max-width:1180px){
    [class*="st-key-kpi_"] [data-testid="stMetric"]:after{display:none}
    [data-testid="stMetricValue"]{font-size:1.5rem}}</style>""",unsafe_allow_html=True)


def brand():
    mark = svg_url("""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 42 46">
    <path d="M21 2 39 9v12q0 14-18 23Q3 35 3 21V9Z" fill="#68e1c6"/>
    <path d="M12 24l6 5 12-15" fill="none" stroke="#103845" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>""")
    st.markdown(f'<div class="brand"><img alt="" width="38" src="{mark}"><div><strong>ChurnShield <b>AI</b></strong><small>Hazır giyim analitiği</small></div></div>',unsafe_allow_html=True)


def banner(title, text, date=None):
    meta = f'<div class="meta"><strong>HAZIR GİYİM &nbsp; / &nbsp; ANALİZ</strong><span>Sentetik veri &nbsp; · &nbsp; {escape(date)} &nbsp; · &nbsp; PostgreSQL</span></div>' if date else ''
    st.markdown(meta+f'<div class="banner"><h1>{escape(title)}</h1><p>{escape(text)}</p></div>',unsafe_allow_html=True)
