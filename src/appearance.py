"""Per-session theme. No global config changes."""
import streamlit as st


def dark():
    return st.session_state.get("color_mode") == "Koyu"


def selector():
    st.segmented_control("Görünüm", ["Açık", "Koyu"], default="Açık",
        format_func=lambda value: "☀  Açık" if value == "Açık" else "☾  Koyu",
        key="color_mode", width="stretch", label_visibility="collapsed",
        required=True)
    st.markdown("""<style>
    .st-key-color_mode {margin:0 0 3px; padding:4px;background:#130e20;border-radius:13px}
    .st-key-color_mode button{background:transparent!important;color:#d5cde4!important;border:0!important;border-radius:9px!important;min-height:34px}
    .st-key-color_mode button[data-testid*="Active"],.st-key-color_mode button[aria-checked=true]{background:#60428a!important;color:white!important;box-shadow:inset 0 0 0 1px #926ac6}
    :is(.stSelectbox,.stMultiSelect) [role="group"],[data-testid="stNumberInputContainer"],
    .stTextInput [role="group"],.stTextArea [role="group"]{
      box-sizing:border-box;overflow:hidden;border-radius:10px;max-width:100%;min-width:0}
    :is(.stSelectbox,.stMultiSelect) [role="group"] :is(input,button),
    [data-testid="stNumberInputContainer"] :is(button,input){border-radius:0!important}
    :is(.stNumberInput,.stSelectbox,.stTextInput,.stMultiSelect) input{min-width:0}
    .st-key-color_mode{box-sizing:border-box;max-width:100%}
    [role="dialog"]{max-width:calc(100vw - 24px);overflow-wrap:anywhere}
    [role="dialog"] [data-testid="stMetricValue"]{font-size:clamp(1.35rem,5vw,2rem)}
    [role="listbox"]{max-height:min(328px,46vh)!important;overflow-y:auto;scrollbar-width:thin}
    [data-testid="stMain"] [data-testid="stMetric"]{container-type:inline-size}
    [data-testid="stMain"] [data-testid="stMetricValue"]{font-size:clamp(1rem,17cqi,2rem)!important}
    [data-testid="stMain"] [data-testid="stMetricValue"]>div{white-space:normal;overflow-wrap:anywhere;text-overflow:clip}
    [data-testid="stMain"] [data-testid="stMetricLabel"] p{white-space:normal;overflow-wrap:anywhere}
    @media(max-width:1260px){[class*="st-key-kpi_"] [data-testid="stMetric"]:after{display:none}}
    @media(max-width:760px){[data-testid="stHeader"]{background:#f8f7fb;height:3.4rem}}
    .stSlider [data-testid="stSliderTickBar"]{opacity:1!important;visibility:visible!important}
    </style>""",unsafe_allow_html=True)


def apply_mode():
    if dark():
        st.markdown(DARK_CSS,unsafe_allow_html=True)


DARK_CSS = """
<style>
:root{--ink:#f7f4ff;--mute:#c3bcd1;--line:#383344}
[data-testid="stAppViewContainer"],[data-testid="stMain"]{
 background:#050506!important;
 color:#f3effb}
[data-testid="stSidebar"]{background:#09090b;border-right:1px solid #2c2c31}
[data-testid="stMain"] :is([data-testid="stVerticalBlockBorderWrapper"],[data-testid="stForm"],[data-testid="stMetric"],[class*="st-key-chart_"],[data-testid="stExpander"] details){
 background:#111114!important;border-color:#34343a!important;box-shadow:none}
[data-testid="stMain"] :is(h1,h2,h3,h4,[data-testid="stMetricValue"],.chart-head),[role="dialog"] :is(h2,h3){color:#faf7ff}
[data-testid="stMain"] :is([data-testid="stMetricLabel"] p,.meta,.threshold,.editorial,[data-testid="stCaptionContainer"] p){color:#dbdbe1!important}
.meta strong{color:#c6a5ff}
.chart-head span,.threshold b{background:#2c233c;color:#e2cbff}
.insight{background:#17131e;border-color:#503874;color:#e0ccff}
[data-testid="stMain"] :is([data-baseweb="select"]>div,[data-baseweb="input"],[data-baseweb="base-input"],[data-baseweb="textarea"],input,textarea,[data-testid="stNumberInput"] button),
[role="dialog"] :is(input,textarea,[data-baseweb="base-input"]){
 background:#19191d!important;color:#f7f5fc!important;border-color:#56565f!important;-webkit-text-fill-color:#f7f5fc}
[data-testid="stMain"] :is([data-testid="stWidgetLabel"],[data-testid="stWidgetLabel"] p,summary,[data-baseweb="select"] *),[data-testid="stToolbar"] button{color:#ece6fa}
[data-testid="stMain"] [data-baseweb="select"] svg{fill:#d3c7ec}
[data-testid="stMain"] button[kind="secondary"],[data-testid="stMain"] [data-testid="stDownloadButton"] button{
 background:#212127;border-color:#575761;color:#f5eefe}
[data-testid="stMain"] button[kind="secondary"]:hover{background:#423059}
[data-testid="stMain"] button[kind="primary"],[data-testid="stMain"] button[kind="primaryFormSubmit"]{background:#8052c7;border-color:#976bda;color:white}
[data-testid="stMain"] [data-testid="stDataFrame"] canvas{filter:invert(.965) hue-rotate(180deg)}
[data-testid="stMain"] [data-testid="stSelectbox"] [role="combobox"]{color:#f7f5fc}
[data-testid="stMain"] [data-testid="stSelectbox"] button{background:#26262c;color:#eee6ff}
[data-testid="stMain"] hr{border-color:#37373d}
[data-testid="stMain"] [data-testid="stAlert"]{color:#f3efff}
[data-testid="stMain"] [data-testid="stAlertContainer"]{background:#1e1929;color:#f3eaff}
[data-testid="stMain"] [data-testid="stRadio"] p{color:#eee8fa}
[role="dialog"]{background:#121215!important;color:#f8f4ff}
[role="dialog"] :is([data-testid="stVerticalBlock"],[data-testid="stMarkdownContainer"],[data-testid="stWidgetLabel"],[data-testid="stMetricValue"],[data-testid="stMetricLabel"],label,summary),
[role="dialog"]>button,[role="dialog"] button[aria-label*="lose"]{color:#f8f4ff!important}
[role="dialog"] :is([data-testid="stCaptionContainer"],[data-testid="stMetricLabel"]) p{color:#d1c6df!important}
[role="dialog"] button[kind="secondary"]{background:#403451;border-color:#71588b;color:white}
[role="dialog"] [data-testid="stAlert"] [data-testid="stMarkdownContainer"]{color:#b6fad5!important}
:is(.stSelectbox,.stMultiSelect,.stTextInput,.stTextArea) [role="group"],
[data-testid="stNumberInputContainer"],[data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"]{
 background:#19191d!important;color:#f7f5fc!important;border-color:#606069!important}
:is(.stSelectbox,.stMultiSelect,.stTextInput,.stTextArea) [role="group"]:focus-within,
[data-testid="stNumberInputContainer"]:focus-within{outline:2px solid #b997ff;outline-offset:1px}
:is(.stSelectbox,.stMultiSelect,.stNumberInput,.stTextInput,.stTextArea) button:not(:disabled){color:#f4efff!important;background:#26262c!important}
:is(.stSelectbox,.stMultiSelect,.stNumberInput,.stTextInput,.stTextArea) button:not(:disabled):hover{background:#574272!important}
:is(.stTextInput,.stTextArea,.stSelectbox) :is(input,textarea)::placeholder{color:#c8bdd8!important;-webkit-text-fill-color:#c8bdd8!important}
[role="listbox"],[role="listbox"] [role="option"]{background:#18181c!important;color:#f6f1ff!important}
[role="option"]>div{color:inherit!important}
[role="listbox"] [role="option"]:is(:hover,[aria-selected=true],[data-focused]){background:#553d76!important;color:#fff!important}
[data-testid="stExpander"] summary:hover{background:#362c49!important;color:white!important}
[data-testid="stExpander"] details[open] [data-testid="stMarkdownContainer"]{color:#efeaf8}
[data-testid="stMain"] [data-testid="stButton"] button[kind="secondary"] p{color:inherit}

[data-testid="stApp"],[data-testid="stAppViewContainer"]{background:#050506!important}
[data-testid="stMain"] .banner{background:linear-gradient(112deg,#111114,#17121f 65%,#271935);border:1px solid #393141;box-shadow:none}
.banner:before{opacity:.76}
[data-testid="stSidebar"] .brand{border-color:#35353b}
[data-testid="stSidebar"] .brand small,[data-testid="stSidebar"] [style*="letter-spacing"]{color:#d4cedf!important}
[data-testid="stSidebar"] [data-testid="stButton"] button{color:#f2f1f6}
[data-testid="stSidebar"] [data-testid="stButton"] button[kind="primary"]{background:#2d203f;border-color:#725297;box-shadow:inset 3px 0 #cfacff}
[data-testid="stSidebar"] .st-key-color_mode{background:#18181d}
[data-testid="stSidebar"] .st-key-color_mode button[aria-checked=true]{background:#392956!important}
[data-testid="stMain"] :is(.stCaptionContainer,[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p, .stCaptionContainer p),
[role="dialog"] :is(.stCaptionContainer,.stCaptionContainer p){color:#d1cfd8!important;opacity:1}
[data-testid="stMain"] [data-testid="stMetricValue"]{color:#fff}
[data-testid="stMain"] [data-testid="stMetric"]:after{background-color:#27242e!important;filter:brightness(1.7) saturate(.8)}
[data-testid="stMain"] [data-testid="stMetric"]{border-color:#37373b!important}
[data-testid="stMain"] [data-testid="stProgress"] [role="progressbar"]{background:#303038}
[data-testid="stMain"] [data-testid="stProgress"] [role="progressbar"]>div{background:#303038}
[data-testid="stMain"] [role="progressbar"]>div>div{background:#b68aff}
:is([role="dialog"],[data-testid="stMain"]) [data-testid="stAlertContainer"]{background:#201b29!important;border:1px solid #51465e;color:#f6f2ff!important}
[role="dialog"] [data-testid="stAlertContainer"]{background:#122a21!important}
[role="dialog"] [data-testid="stVerticalBlock"]{border-color:#44444a!important}
[data-testid="stMain"] .st-key-shopphone{background:#101014!important;border-color:#41394b!important}
.st-key-shopphone .shop-message{background:#212126!important;color:#fff!important}
[data-testid="stMain"] .st-key-shopphone button{background:#432e63!important;color:white!important}
[data-testid="stMain"] .st-key-shopphone button p{color:white!important}
[data-testid="stMain"] .st-key-shopphone button:hover{background:#553b7b!important}
[data-testid="stMain"] :is([style*="background:#e8eef2"],[style*="background: rgb(232, 238, 242)"]){background:#343439!important}
[data-testid="stMain"] :is([style*="background:#be414a"],[style*="background: rgb(190, 65, 74)"]){background:#fa7984!important}
[data-testid="stMain"] :is([style*="background:#047861"],[style*="background: rgb(4, 120, 97)"]){background:#44cd9c!important}
[data-testid="stMain"] button:focus-visible,[role="dialog"] button:focus-visible{outline:2px solid #d4baff;outline-offset:2px}

[data-testid="stMain"] [data-testid="stFormSubmitButton"] button[kind="secondaryFormSubmit"],
[data-testid="stMain"] [data-testid="stFormSubmitButton"] button[type="submit"]{
 background:#533384!important;color:#fff!important;border:1px solid #a784da!important}
[data-testid="stMain"] [data-testid="stFormSubmitButton"] button:hover{background:#7047a8!important}
[data-testid="stMain"] .stSlider :is(span,div,output){color:#e5dff5!important}
[data-testid="stMain"] .stSlider [data-testid="stSliderThumbValue"]{color:#d8baff!important;font-weight:650}
[data-testid="stExpandSidebarButton"] button,[data-testid="stSidebarCollapsedControl"] button,
button[data-testid="stExpandSidebarButton"]{background:#282233!important;color:#fff!important;border:1px solid #66567d!important;border-radius:9px}
[data-testid="stExpandSidebarButton"] :is(svg,span),[data-testid="stSidebarCollapsedControl"] :is(svg,span){color:#fff!important}
@media(max-width:760px){[data-testid="stHeader"]{background:#050506!important;height:3.4rem}}
</style>
"""
