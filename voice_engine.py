import os
from pathlib import Path

import soundfile as sf
from voxcpm import VoxCPM


class VoiceEngine:
    """Thin inference wrapper around the official VoxCPM2 Python API."""

    def __init__(self) -> None:
        model_id = os.environ.get("VOXCPM_MODEL", "openbmb/VoxCPM2")
        self.model = VoxCPM.from_pretrained(model_id, load_denoiser=False)

    def generate(
        self,
        text: str,
        reference_audio: str,
        output_path: str,
        reference_transcript: str | None = None,
    ) -> str:
        reference = Path(reference_audio)
        if not reference.is_file():
            raise FileNotFoundError("Reference voice file was not found.")

        kwargs = {
            "text": text,
            "reference_wav_path": str(reference),
            "cfg_value": 2.0,
            "inference_timesteps": 10,
        }
        # Official VoxCPM2 "ultimate cloning" path: reference audio plus its exact transcript.
        if reference_transcript:
            kwargs["prompt_wav_path"] = str(reference)
            kwargs["prompt_text"] = reference_transcript

        audio = self.model.generate(**kwargs)
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        sf.write(output_path, audio, self.model.tts_model.sample_rate)
        return output_path
