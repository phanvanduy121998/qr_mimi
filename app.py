import os
import time
import math
import wave
import struct
from flask import Flask, request, jsonify, render_template_string
from gtts import gTTS
import pygame

app = Flask(__name__)
pygame.mixer.init()

# 1. ham tu dong tao file am thanh chuong "ting ting" bang song sin 
def tao_chuong_ting_ting(ten_file="ting_ting.wav"):
    if os.path.exists(ten_file):
        return
    sample_rate = 44100
    # hai not nhac trong treo: E5 (659.25 Hz) va G#5 (830.61 Hz)
    not_nhac = [(659.25, 0.14), (830.61, 0.25)]
    with wave.open(ten_file, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        for freq, duration in not_nhac:
            for i in range(int(sample_rate * duration)):
                t = i / sample_rate
                # tao hieu ung ngan vang (decay) tu nhien nhu tieng chuong that
                envelope = math.exp(-6.0 * t)
                value = int(32767 * 0.5 *envelope * math.sin(2 * math.pi * freq * t))
                wf.writeframesraw(struct.pack('<h', value))

# 2. ham phat chuong + so tien tieng viet
def doc_thong_bao(so_tien):
    tao_chuong_ting_ting()

    #phat tieng " ting ting" truoc
    pygame.mixer.music.load("ting_ting.wav")
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        time.sleep(0.05)
    pygame.mixer.music.unload()

    # doc do tien ngay tieng chuong
    cau_noi = f"thanh toan thanh cong, {so_tien:,} đồng".replace(",", ".")
    print(f" Đang đọc: {cau_noi}")

    tts = gTTS(text=cau_noi, lang='vi')
    ten_file = f"audio_{int(time.time())}.mp3"
    tts.save(ten_file)

    pygame.mixer.music.load(ten_file)
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        time.sleep(0.05)

        pygame.mixer.music.unload()
        if os.path.exists(ten_file):
            os.remove(ten_file)

# 3. giao dien web mo phong quay thu ngan va ma VietQR
HTML_GIAO_DIEN = """
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <title>QR Soundbox Simulation</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #f0f4f8; display: flex; justify-content: center;
        align-items: center; height: 100vh; margin: 0; }.card {
            background: white; padding: 30px; border-radius: 16px; box-shadow: 0 10px 25px rgba(0,0,0,0.1); text-align: center; width: 340px; }
            h2 { color: #1e293b; margin-top: 0; }
            img { width: 220px; height: 220px; border: 2px solid #e2e8f0; border-radius: 12px; margin: 15px 0; }
            input { width: 85%; padding: 10px; font-size: 16px; background: #10b981; color: white; border: none; border-radius: 8px; 
            margin-bottom: 15px; font-weight: bold; }
            button { width: 92%; padding: 12px; font-size: 18px; text-align: center; border: 2px solid #cbd5e1; border-radius: 8px; margin-bottom: 15px; font-weight: bold; }
            button:hover { background: #059669;}
            #trang_thai { margin-top: 15px; font-size: 14px; color: #059669; font-weight: 600; min-height: 20px; }

    </style>
</head>
<body>
    <div class="card">
        <h2> loa báo nhận tiền QR</h2>
        <img id="qr_img" src="https://img.vietqr.io/image/MB-0828589834-compact2.png?amount=50000&addInfo=Thanh%toan%20don%20hang" alt="VietQR">
        <input type="number" id="so_tien" value="50000" step="5000" oninput="capNhatQR()">
        <button onclick="gaiLapThanhToan()"> Bấm giả lập chuyển khoản</button>
        <div id="trang_thai"></div>
    </div>

    <script>
        function capNhatQR() {
            const amount = document.getElementById('so_tien').value || 0;
            document.getElementById('qr_img').src = `https://img.vietqr.io/image/MB-0828589834-compact2.png?amount=${amount}&addInfo=Thanh%toan%20don%20hang`;
            }

            async function giaLapThanhToan() {
                const amount = document.getElementById('so_tien').value;
                const statusEL = document.getElementById('trang_thai');
                statusEL.innerText = " Đang gửi tín hiệu Webhook...";

                const res = await fetch('/webhook', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ amount: Number(amount) })
                    });

                    if (res.ok) {
                        statusEL.innerText = ` Đã nhận +${Number(amount).toLocaleString('vi-VN')} đ!`;
                        }

                    }
    </script>
</body>
</html>
"""

@app.route('/')
def trang_chu():
    return render_template_string(HTML_GIAO_DIEN)

@app.route('/webhook', methods=['POST'])
def nhan_giao_dich():
    data = request.get_json()
    if not data or 'amount' not in data:
        return jsonify({"status": "error", "message": "Thiếu số tiền (amount)"}), 400

    so_tien =int(data['amount'])
    print(f"Đã nhận được biến động số dư: +{so_tien:,} VNĐ")
    doc_thong_bao(so_tien)
    return jsonify({"status": "success", "amount": so_tien}), 200

if __name__ == '__main__':
    print(" Mở trình duyệt tại địa chỉ: http://127.0.0.1:5000")
    app.run(host='0.0.0.0', port=5000)
