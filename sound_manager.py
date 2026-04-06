# ============================================================
# COLOR CLASH — Sound Manager
# Generates and plays simple sound effects using pygame + numpy
# ============================================================

import os
import wave
import struct
import numpy as np

# Try to import pygame for audio; fail gracefully
try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False

from config import SOUNDS_DIR


class SoundManager:
    """Generates and plays sound effects."""

    def __init__(self):
        self.sounds = {}
        self.enabled = False

        if not PYGAME_AVAILABLE:
            print("  ⚠ pygame not available, audio disabled")
            return

        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.enabled = True
            self._generate_sounds()
            print("  ✓ Sound system initialized")
        except Exception as e:
            print(f"  ⚠ Could not init audio: {e}")

    def _generate_sounds(self):
        """Generate all sound effects as WAV files."""
        os.makedirs(SOUNDS_DIR, exist_ok=True)

        defs = {
            "countdown": self._gen_beep(440, 0.15),
            "go":        self._gen_beep(880, 0.3),
            "tick":      self._gen_beep(600, 0.05),
            "buzzer":    self._gen_buzzer(),
            "select":    self._gen_beep(520, 0.1),
            "victory":   self._gen_victory(),
        }

        for name, samples in defs.items():
            path = os.path.join(SOUNDS_DIR, f"{name}.wav")
            self._write_wav(path, samples)
            try:
                self.sounds[name] = pygame.mixer.Sound(path)
            except Exception:
                pass

    def _gen_beep(self, freq, duration, sample_rate=22050):
        """Generate a simple sine wave beep."""
        t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
        # Apply a tiny fade to prevent clicks
        samples = np.sin(2 * np.pi * freq * t) * 0.5
        fade = min(100, len(samples) // 4)
        samples[:fade] *= np.linspace(0, 1, fade)
        samples[-fade:] *= np.linspace(1, 0, fade)
        return (samples * 32767).astype(np.int16)

    def _gen_buzzer(self, sample_rate=22050):
        """Generate a harsh buzzer sound."""
        duration = 0.5
        t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
        # Square-ish wave for harsh sound
        s1 = np.sin(2 * np.pi * 200 * t)
        s2 = np.sin(2 * np.pi * 250 * t)
        samples = (s1 + s2 * 0.5) * 0.4
        fade = 200
        samples[:fade] *= np.linspace(0, 1, fade)
        samples[-fade:] *= np.linspace(1, 0, fade)
        return (samples * 32767).astype(np.int16)

    def _gen_victory(self, sample_rate=22050):
        """Generate ascending victory notes."""
        notes = [523, 659, 784, 1047]  # C5, E5, G5, C6
        all_samples = []
        for freq in notes:
            s = self._gen_beep(freq, 0.15, sample_rate)
            all_samples.append(s)
            # Small gap
            gap = np.zeros(int(sample_rate * 0.05), dtype=np.int16)
            all_samples.append(gap)
        return np.concatenate(all_samples)

    def _write_wav(self, path, samples, sample_rate=22050):
        """Write 16-bit mono WAV file."""
        with wave.open(path, "w") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(samples.tobytes())

    def play(self, name):
        """Play a sound by name (non-blocking)."""
        if not self.enabled:
            return
        if name in self.sounds:
            try:
                self.sounds[name].play()
            except Exception:
                pass

    def stop_all(self):
        """Stop all playing sounds."""
        if self.enabled:
            try:
                pygame.mixer.stop()
            except Exception:
                pass

    def cleanup(self):
        """Shutdown the mixer."""
        if self.enabled:
            try:
                pygame.mixer.quit()
            except Exception:
                pass
