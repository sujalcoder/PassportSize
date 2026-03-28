from flask import Flask, render_template, request, send_file
from PIL import Image, ImageOps
import requests
import os
import base64

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# SIZE OPTIONS
sizes = {
    "passport": (413, 531),
    "visa": (600, 600),
    "normal": (800, 1000)
}

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process():

    file = request.files['image']
    bgcolor = request.form['bgcolor']
    size_type = request.form['size']
    copies = int(request.form['copies'])

    input_path = os.path.join(UPLOAD_FOLDER, "input.jpg")
    no_bg_path = os.path.join(UPLOAD_FOLDER, "no_bg.png")
    final_path = os.path.join(UPLOAD_FOLDER, "final.jpg")

    # 🔥 HANDLE CROPPED IMAGE
    cropped_data = request.form.get("cropped_image")

    if cropped_data and "base64" in cropped_data:
        try:
            header, encoded = cropped_data.split(",", 1)
            data = base64.b64decode(encoded)

            with open(input_path, "wb") as f:
                f.write(data)

            print("✅ Cropped image saved")

        except Exception as e:
            print("❌ Crop error:", e)
            file.save(input_path)
    else:
        print("⚠️ Using original image")
        file.save(input_path)

    # 🔥 REMOVE BACKGROUND (API)
    response = requests.post(
        'https://api.remove.bg/v1.0/removebg',
        files={'image_file': open(input_path, 'rb')},
        data={'size': 'auto'},
        headers={'X-Api-Key': 'DjbFMfqey5t4He3WVYTNnq34'},
    )

    if response.status_code == 200:
        with open(no_bg_path, 'wb') as out:
            out.write(response.content)
    else:
        return f"API Error: {response.text}"

    size = sizes[size_type]

    # 🎯 IMAGE LOAD (NO STRETCH)
# 🎯 IMAGE LOAD
    person = Image.open(no_bg_path).convert("RGBA")

# 🔥 FULL FIT (NO GAP, NO STRETCH)
    person = ImageOps.fit(person, size)

# 🎨 BACKGROUND
    bg = Image.new("RGBA", size, bgcolor)

# ✅ ONLY ONE PASTE
    bg.paste(person, (0, 0), person)

    bg = bg.convert("RGB")

    # 🎨 NORMAL MODE
    if size_type == "normal":
        bg.save(final_path)
        return send_file(final_path, as_attachment=True)

    # 📄 CREATE SHEET
    sheet_width, sheet_height = 1240, 1754
    sheet = Image.new('RGB', (sheet_width, sheet_height), 'white')

    # 👉 SINGLE PHOTO
    if copies == 1:
        x = (sheet_width - size[0]) // 2
        y = (sheet_height - size[1]) // 2
        sheet.paste(bg, (x, y))

    # 👉 MULTIPLE GRID
    else:
        cols = sheet_width // size[0]
        rows = sheet_height // size[1]

        total_slots = cols * rows
        copies = min(copies, total_slots)

        start_x = (sheet_width - (cols * size[0])) // 2
        start_y = (sheet_height - (rows * size[1])) // 2

        x = start_x
        y = start_y

        count = 0
        for r in range(rows):
            for c in range(cols):
                if count >= copies:
                    break
                sheet.paste(bg, (x, y))
                x += size[0]
                count += 1
            x = start_x
            y += size[1]

    # ✅ SAVE & RETURN
    sheet.save(final_path)
    return send_file(final_path, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)