import os
import re
import subprocess

import speech_recognition as sr


class SpeechService:
    def __init__(self):
        self.recognizer = sr.Recognizer()

    def analyze_audio_file(self, file_path: str):
        """Convert any browser recording to WAV, then transcribe it."""
        wav_path = file_path + ".16k.wav"
        try:
            done = subprocess.run(["ffmpeg", "-y", "-i", file_path, "-ac", "1", "-ar", "16000", wav_path],
                                  capture_output=True, timeout=60)
            if done.returncode != 0:
                raise ValueError("Could not read this audio file")
            with sr.AudioFile(wav_path) as source:
                audio = self.recognizer.record(source)
            transcript = self.recognizer.recognize_google(audio)
        except sr.UnknownValueError:
            raise ValueError("No speech detected")
        except (sr.RequestError, FileNotFoundError, subprocess.TimeoutExpired):
            raise RuntimeError("Speech recognition is unavailable")
        finally:
            if os.path.exists(wav_path):
                os.remove(wav_path)
        fillers = len(re.findall(r"\b(um|uh|ah|er|like)\b", transcript.lower()))
        return {
            "transcript": transcript,
            "filler_word_count": fillers,
            "fluency_score": max(0, 100 - fillers * 5),
            "feedback": f"Detected {fillers} filler words." if fillers else "Clear speech.",
        }
