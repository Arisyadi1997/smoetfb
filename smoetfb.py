import sys
import subprocess
import threading
import os
import queue
import streamlit.components.v1 as components

# Pastikan Streamlit terinstal
try:
    import streamlit as st
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "streamlit"])
    import streamlit as st


def run_ffmpeg(video_path, stream_key, is_shorts, log_queue):
    """Jalankan ffmpeg dengan log dikirim real-time ke queue"""
    output_url = f"rtmps://live-api-s.facebook.com:443/rtmp/{stream_key}"
    scale_filter = "-vf scale=720:1280" if is_shorts else "-vf scale=1280:720"

    cmd = [
        "ffmpeg",
        "-re",  # jalankan real-time (lebih smooth)
        "-stream_loop", "-1",
        "-i", video_path,
        "-c:v", "libx264", "-preset", "veryfast", "-tune", "zerolatency",
        "-b:v", "2500k", "-maxrate", "2500k", "-bufsize", "5000k",
        "-g", "60", "-keyint_min", "60",
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
        *scale_filter.split(),
        "-f", "flv", output_url
    ]

    log_queue.put(f"▶ Menjalankan perintah: {' '.join(cmd)}\n")

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True,
        )
        for line in process.stdout:
            log_queue.put(line.strip())
        process.wait()
    except Exception as e:
        log_queue.put(f"⚠ Error: {e}")
    finally:
        log_queue.put("✅ Streaming selesai atau dihentikan.")


def main():
    st.set_page_config(page_title="Live Streaming ke Facebook", page_icon="📺", layout="wide")
    st.title("🎥 Live Streaming ke Facebook")
    st.markdown("Upload atau pilih video lokal, lalu masukkan Facebook Stream Key untuk mulai live.")

    # Area iklan opsional
    show_ads = st.checkbox("Tampilkan Iklan", value=False)
    if show_ads:
        components.html(
            """
            <div style="background:#f7f9fc;padding:15px;border-radius:12px;text-align:center">
                <script type='text/javascript' 
                        src='//pl26562103.profitableratecpm.com/28/f9/95/28f9954a1d5bbf4924abe123c76a68d2.js'>
                </script>
                <p style="color:#777;font-size:14px">Iklan akan muncul di sini</p>
            </div>
            """,
            height=200
        )

    # Pemilihan video
    video_files = [f for f in os.listdir('.') if f.endswith(('.mp4', '.flv'))]
    selected_video = st.selectbox("Pilih Video Lokal", video_files) if video_files else None

    uploaded_file = st.file_uploader("Atau Upload Video Baru (mp4/flv, codec H264/AAC)", type=['mp4', 'flv'])
    video_path = None

    if uploaded_file:
        video_path = uploaded_file.name
        with open(video_path, "wb") as f:
            f.write(uploaded_file.read())
        st.success(f"✅ {uploaded_file.name} berhasil diupload!")

    elif selected_video:
        video_path = selected_video

    stream_key = st.text_input("Masukkan Facebook Stream Key", type="password")
    is_shorts = st.checkbox("Mode Shorts (720x1280)", value=False)

    st.markdown("---")
    start_btn = st.button("🚀 Mulai Streaming", use_container_width=True)
    stop_btn = st.button("🛑 Hentikan Streaming", use_container_width=True)

    log_placeholder = st.empty()
    log_queue = queue.Queue()

    if "ffmpeg_thread" not in st.session_state:
        st.session_state.ffmpeg_thread = None

    # Fungsi update log realtime
    def display_logs():
        logs = []
        while not log_queue.empty():
            logs.append(log_queue.get_nowait())
        if logs:
            log_placeholder.text("\n".join(logs[-25:]))

    if start_btn:
        if not video_path or not stream_key:
            st.error("❗ Harap isi video dan stream key terlebih dahulu.")
        else:
            st.success("🎬 Streaming dimulai... Silakan tunggu beberapa detik.")
            st.session_state.ffmpeg_thread = threading.Thread(
                target=run_ffmpeg,
                args=(video_path, stream_key, is_shorts, log_queue),
                daemon=True
            )
            st.session_state.ffmpeg_thread.start()

    if stop_btn:
        os.system("pkill ffmpeg")
        log_queue.put("🛑 Streaming dihentikan secara manual.")

    # Loop update log (smooth tanpa jeda)
    while True:
        display_logs()
        st.sleep(0.3)


if __name__ == "__main__":
    main()
