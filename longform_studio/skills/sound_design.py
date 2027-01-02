class SoundDesignDirector:
    def __init__(self, voice_target=-16, peak=-1.5):
        self.voice_target = voice_target
        self.true_peak = peak

    def validate_cues(self, cues, duration):
        issues=[]
        for cue in cues:
            start=float(cue.get("start",0))
            if start<0 or start>duration:
                issues.append(f"cue outside film: {cue}")
            if cue.get("kind")=="music" and float(cue.get("gain_db",0))>-3:
                issues.append("Music cue is too hot; duck below narration.")
        return {"valid":not issues,"issues":issues}

    def build_mix_graph(self, voice_index=1, music_index=None, sfx_inputs=None, duration=None):
        sfx_inputs=sfx_inputs or []
        filters=[f"[{voice_index}:a]highpass=f=75,acompressor=threshold=-20dB:ratio=2.5:attack=15:release=180,aresample=48000[vo]"]
        labels=["[vo]"]
        if music_index is not None:
            fade_out=max(0.0,float(duration or 0)-8.0)
            fade_len=min(8.0,float(duration or 8.0))
            filters.append(f"[{music_index}:a]volume=0.20,aresample=48000,afade=t=in:st=0:d=2,afade=t=out:st={fade_out:.3f}:d={fade_len:.3f}[musicraw]")
            filters.append(f"[musicraw][{voice_index}:a]sidechaincompress=threshold=0.025:ratio=5:attack=25:release=650[musicduck]")
            labels.append("[musicduck]")
        for n,item in enumerate(sfx_inputs):
            index=int(item["input_index"])
            delay=max(0,int(float(item.get("start",0))*1000))
            gain=float(item.get("gain",0.45))
            filters.append(f"[{index}:a]volume={gain},aresample=48000,adelay={delay}|{delay}[sfx{n}]")
            labels.append(f"[sfx{n}]")
        filters.append("".join(labels)+f"amix=inputs={len(labels)}:duration=first:dropout_transition=2,loudnorm=I={self.voice_target}:TP={self.true_peak}:LRA=11,alimiter=limit=0.94[aout]")
        return filters,"[aout]"
