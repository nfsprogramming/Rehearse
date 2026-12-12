import speech_recognition as sr
import os
try:
    from pydub import AudioSegment
except ImportError:
    print("Warning: pydub not found")

class SpeechService:
    def __init__(self):
        self.recognizer = sr.Recognizer()

    def analyze_audio_file(self, file_path: str):
        if not os.path.exists(file_path):
             return {"error": "File not found"}

        wav_path = file_path
        
        # 1. Speech to Text (Transcription)
        transcript = ""
        try:
            with sr.AudioFile(wav_path) as source:
                audio_data = self.recognizer.record(source)
                try:
                    transcript = self.recognizer.recognize_google(audio_data)
                except sr.UnknownValueError:
                    transcript = ""
                except sr.RequestError:
                    transcript = "(API Error)"
        except Exception as e:
            print(f"STT Error: {e}")
            transcript = ""

        # 2. Filler Word Analysis
        fillers = ['um', 'uh', 'ah', 'er', 'like']
        filler_count = 0
        transcript_lower = transcript.lower()
        for f in fillers:
            filler_count += transcript_lower.count(f" {f} ")
        
        return {
            "transcript": transcript if transcript else "(No speech detected)",
            "filler_word_count": filler_count,
            "fluency_score": max(0, 100 - (filler_count * 5)),
            "feedback": f"Detected {filler_count} filler words." if filler_count > 0 else "Clear speech."
        }
