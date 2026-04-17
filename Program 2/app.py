from flask import Flask, render_template, request
import os
import yt_dlp
from pydub import AudioSegment
import zipfile
import smtplib
from email.message import EmailMessage

app = Flask(__name__)

# ----------------------------
# CONFIGURE YOUR EMAIL HERE
# ----------------------------
SENDER_EMAIL = "vansgarg55@gmail.com"
APP_PASSWORD = "yqjnzlgyrnacpbnr"


# ----------------------------
# Download Videos
# ----------------------------
def download_videos(singer, num):
    os.makedirs("downloads", exist_ok=True)

    search_query = f"ytsearch{num}:{singer} songs"

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': 'downloads/%(title)s.%(ext)s',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
        }],
        'quiet': True
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([search_query])


# ----------------------------
# Cut Audio
# ----------------------------
def cut_audio_files(duration):
    trimmed_files = []

    for file in os.listdir("downloads"):
        if file.endswith(".mp3"):
            path = os.path.join("downloads", file)
            audio = AudioSegment.from_mp3(path)

            trimmed = audio[:duration * 1000]

            new_path = os.path.join("downloads", "cut_" + file)
            trimmed.export(new_path, format="mp3")

            trimmed_files.append(new_path)

    return trimmed_files


# ----------------------------
# Merge
# ----------------------------
def merge_audios(files):
    os.makedirs("output", exist_ok=True)

    combined = AudioSegment.empty()

    for file in files:
        audio = AudioSegment.from_mp3(file)
        combined += audio

    final_path = os.path.join("output", "final.mp3")
    combined.export(final_path, format="mp3")

    return final_path


# ----------------------------
# Zip File
# ----------------------------
def zip_file(filepath):
    os.makedirs("zipped", exist_ok=True)

    zip_path = "zipped/result.zip"

    with zipfile.ZipFile(zip_path, 'w') as zipf:
        zipf.write(filepath)

    return zip_path

# there are some changes for testing related to send email

# ----------------------------
# Send Email
# ----------------------------
def send_email(receiver_email, attachment_path):

    msg = EmailMessage()
    msg['Subject'] = "Your Mashup File"
    msg['From'] = SENDER_EMAIL
    msg['To'] = receiver_email
    msg.set_content("Your mashup file is attached. Enjoy!")

    with open(attachment_path, 'rb') as f:
        file_data = f.read()

    msg.add_attachment(file_data,
                       maintype='application',
                       subtype='zip',
                       filename="mashup.zip")

    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
        smtp.login(SENDER_EMAIL, APP_PASSWORD)
        smtp.send_message(msg)


# ----------------------------
# ROUTE
# ----------------------------
@app.route("/", methods=["GET", "POST"])
def home():
    message = ""

    if request.method == "POST":
        singer = request.form["singer"]
        num = int(request.form["num"])
        duration = int(request.form["duration"])
        email = request.form["email"]

        if num <= 10:
            message = "Number of videos must be greater than 10"
            return render_template("index.html", message=message)

        if duration <= 20:
            message = "Duration must be greater than 20 seconds"
            return render_template("index.html", message=message)

        try:
            download_videos(singer, num)
            files = cut_audio_files(duration)
            final_file = merge_audios(files)
            zip_path = zip_file(final_file)

            send_email(email, zip_path)

            message = "Mashup created and sent successfully!"

        except Exception as e:
            message = f"Error: {str(e)}"

    return render_template("index.html", message=message)


if __name__ == "__main__":
    app.run(debug=True)
