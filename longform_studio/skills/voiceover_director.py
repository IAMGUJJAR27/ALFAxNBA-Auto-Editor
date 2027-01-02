import re

VOICE_PROFILE = {
    "language":"en-US",
    "voice_gender":"male",
    "voice_character":"deep, warm, natural, measured American documentary narrator",
    "target_wpm":145,
    "acceptable_wpm_range":[135,155],
    "delivery":"restrained investigative; conversational authority; no trailer-style shouting",
    "pitch_direction":"low-mid register, grounded chest resonance; avoid artificial bass exaggeration",
    "pauses":{"sentence_ms":180,"paragraph_ms":350,"pre_reveal_ms":550},
    "processing":{"highpass_hz":75,"presence_hz":3000,"compressor_ratio":"2.5:1","target_lufs":-16,"true_peak_dbfs":-1.5,"reverb":"none or imperceptible"},
    "pronunciations":{"Divac":"DEE-vots","Bibby":"BIB-ee","Stojakovic":"stoh-YAH-koh-vitch","Pedowitz":"PEH-doh-witz","Donaghy":"DON-uh-gee","Sacramento":"sak-ruh-MEN-toh","Shaquille":"shuh-KEEL"}
}

class DocumentaryVoiceoverDirector:
    def __init__(self, profile=None):
        self.profile={**VOICE_PROFILE,**(profile or {})}

    def estimate_duration_seconds(self,text,wpm=None):
        words=len(re.findall(r"\b[\w’'-]+\b",text))
        rate=float(wpm or self.profile["target_wpm"])
        return words/rate*60

    def validate_rate(self,observed_wpm):
        low,high=self.profile["acceptable_wpm_range"]
        return low<=observed_wpm<=high

    def pronunciation_notes(self):
        return [f"{name}: {say}" for name,say in self.profile["pronunciations"].items()]

    def apply_pronunciation_hints(self,text):
        return {"text":text,"pronunciation_notes":self.pronunciation_notes()}

    def espeak_test_command(self,text,output_path):
        import shlex
        return "espeak -v en-us+m3 -s 145 -p 28 -a 150 -w "+shlex.quote(str(output_path))+" "+shlex.quote(text)
