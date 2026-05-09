from faster_whisper import WhisperModel
import sounddevice as sd
import scipy.io.wavfile as wav

model = WhisperModel("small", device="cpu", compute_type="int8")

print("Speak now...")

duration = 5
fs = 16000

recording = sd.rec(int(duration * fs), samplerate=fs, channels=1)
sd.wait()

wav.write("input.wav", fs, recording)

segments, info = model.transcribe(
    "input.wav",
    beam_size=5,
)

print("Detected language:", info.language)

for segment in segments:
    text = segment.text.lower()
    print("You said:", segment.text)