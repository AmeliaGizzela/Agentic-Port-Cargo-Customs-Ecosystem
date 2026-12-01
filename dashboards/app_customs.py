"""Dashboard Customs Authority (port 8505) - satu tampilan: web app Meja Petugas Bea Cukai.

Control Center (dan dashboard lain) menautkan Customs ke port 8505. Halaman ini langsung membuka web app petugas
(http://127.0.0.1:8005/ui/, disajikan server Customs), jadi tidak ada dua tampilan Customs yang berbeda. Streamlit yang
mendukung `st.html(..., unsafe_allow_javascript=True)` diarahkan langsung ke web app (tautan "Kembali ke Control Center"
berfungsi normal); versi lama memakai iframe penuh layar sebagai cadangan.
Web app memakai API & agen yang sama: AI hanya merekomendasikan jalur, keputusan Setujui / Tahan / Tolak tetap oleh
role tunggal Customs Officer, dan semuanya tercatat di audit hash-chain.
"""
import inspect
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import requests  # noqa: E402
import streamlit as st  # noqa: E402
import streamlit.components.v1 as components  # noqa: E402

from common.config import api_url, dash_url  # noqa: E402

EID = "customs"
WEB = f"{api_url(EID)}/ui/"

st.set_page_config(page_title="Customs Dashboard", page_icon="🛃", layout="wide", initial_sidebar_state="collapsed")
st.markdown("""<style>
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"], [data-testid="stDecoration"], [data-testid="stStatusWidget"],
footer {display:none !important;}
.block-container, [data-testid="stMainBlockContainer"] {padding:0 !important; max-width:100% !important;}
[data-testid="stAppViewContainer"] > .main, section.main {padding:0 !important;}
[data-testid="stVerticalBlock"] {gap:0 !important;}
iframe {display:block; width:100% !important; height:100vh !important; border:0;}
.cu-down {max-width:720px; margin:12vh auto; padding:28px 32px; border-radius:18px; background:#fff; color:#111418;
  font:16px/1.6 system-ui, sans-serif; border:1px solid #e6e8eb;}
.cu-down h2 {margin:0 0 8px;} .cu-down code {background:#f6f7f8; padding:2px 6px; border-radius:6px;}
</style>""", unsafe_allow_html=True)


def server_up() -> bool:
    try:
        return requests.get(f"{api_url(EID)}/health", timeout=3).status_code == 200
    except requests.RequestException:
        return False


if not server_up():  # satu pesan yang jelas, bukan iframe kosong
    st.markdown(f"<div class='cu-down'><h2>Server Customs belum menyala</h2>"
                f"Web app Meja Petugas disajikan oleh server Customs di <code>{api_url(EID)}</code>, yang saat ini "
                f"tidak menjawab.<ol><li>Jalankan <code>python run_all.py</code> dari folder projek "
                f"(atau cek <code>logs/api_customs.log</code>).</li><li>Muat ulang halaman ini.</li></ol>"
                f"<a href='{dash_url('control_center')}' target='_top'>← Kembali ke Control Center</a></div>",
                unsafe_allow_html=True)
    st.stop()

if "unsafe_allow_javascript" in inspect.signature(st.html).parameters:
    # replace(): tombol Back browser kembali ke Control Center, bukan memutar ke halaman ini lagi
    st.html(f"<script>window.location.replace({json.dumps(WEB)});</script>"
            f"<p style='font:16px system-ui'>Membuka Meja Petugas Bea Cukai… "
            f"<a href='{WEB}'>klik di sini bila tidak terbuka otomatis</a>.</p>", unsafe_allow_javascript=True)
else:
    components.iframe(WEB, height=900, scrolling=True)
