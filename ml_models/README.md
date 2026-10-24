# ML Models Directory

This directory is reserved for machine learning models used by the AI Interview Coach.

## 📦 Planned Models

### 1. Face Emotion Recognition (`face_emotion.onnx`)
- **Purpose**: Detect emotions from facial expressions
- **Format**: ONNX (Open Neural Network Exchange)
- **Alternative**: Currently using MediaPipe + geometric heuristics
- **Future**: Deploy DeepFace or FER+ model

### 2. Wav2Lip (`wav2lip/`)
- **Purpose**: Generate realistic lip-sync videos
- **Repository**: https://github.com/Rudrabha/Wav2Lip
- **Requirements**: 
  - Pre-trained checkpoint
  - Face detection model
  - GPU recommended for real-time generation

### 3. Whisper (`whisper/`)
- **Purpose**: High-accuracy speech-to-text
- **Provider**: OpenAI Whisper
- **Models**: tiny, base, small, medium, large
- **Current**: Using Google Speech Recognition API
- **Future**: Deploy Whisper locally for privacy

## 🚀 How to Add Models

### Wav2Lip Setup

1. **Clone Repository**:
   ```bash
   git clone https://github.com/Rudrabha/Wav2Lip.git
   cd Wav2Lip
   ```

2. **Download Checkpoint**:
   ```bash
   wget "https://iiitaphyd-my.sharepoint.com/:u:/g/personal/radrabha_m_research_iiit_ac_in/Eb3LEzbfuKlJiR600lQWRxgBIY27JZg80f7V9jtMfbNDaQ?download=1" -O "checkpoints/wav2lip_gan.pth"
   ```

3. **Move to Project**:
   ```bash
   cp -r checkpoints/ /path/to/AI_Interview_Coach/ml_models/wav2lip/
   ```

### Whisper Setup

1. **Install Whisper**:
   ```bash
   pip install openai-whisper
   ```

2. **Download Model**:
   ```python
   import whisper
   model = whisper.load_model("base")  # or "small", "medium"
   ```

3. **Save to Directory**:
   Models are automatically cached in `~/.cache/whisper/`
   
   Optionally copy to project:
   ```bash
   cp ~/.cache/whisper/* /path/to/ml_models/whisper/
   ```

### Face Emotion Model

1. **Option A: Use DeepFace**:
   ```python
   from deepface import DeepFace
   # Models auto-download on first use
   ```

2. **Option B: Download ONNX Model**:
   - FER+ Model: https://github.com/onnx/models/tree/main/vision/body_analysis/emotion_ferplus
   - Place in `ml_models/face_emotion.onnx`

## 🔧 Integration Guide

### Update `avatar_service.py`

```python
import torch
from wav2lip import Wav2Lip

class AvatarEngine:
    def __init__(self):
        self.model = Wav2Lip()
        self.model.load_state_dict(torch.load('ml_models/wav2lip/wav2lip_gan.pth'))
    
    def generate_talking_video(self, audio_path, avatar_image_path):
        # Implementation here
        pass
```

### Update `speech_service.py`

```python
import whisper

class SpeechService:
    def __init__(self):
        self.whisper_model = whisper.load_model("base")
    
    def transcribe_audio(self, audio_path):
        result = self.whisper_model.transcribe(audio_path)
        return result["text"]
```

## 📊 Model Sizes

| Model | Size | Accuracy | Speed |
|-------|------|----------|-------|
| Whisper Tiny | 39 MB | Good | Very Fast |
| Whisper Base | 74 MB | Better | Fast |
| Whisper Small | 244 MB | Great | Medium |
| Wav2Lip | ~150 MB | High | Slow (GPU needed) |
| FER+ | ~35 MB | Good | Fast |

## ⚠️ Important Notes

- **GPU Recommended**: For Wav2Lip and large Whisper models
- **Privacy**: Local models = no data sent to external APIs
- **License**: Check each model's license before commercial use
- **Storage**: Ensure sufficient disk space (~500MB for all models)

## 🔗 Resources

- **Wav2Lip**: https://github.com/Rudrabha/Wav2Lip
- **Whisper**: https://github.com/openai/whisper
- **DeepFace**: https://github.com/serengil/deepface
- **ONNX Models**: https://github.com/onnx/models

---

**Status**: Placeholder directory (models not yet deployed)  
**Next Steps**: Download and integrate models as needed
