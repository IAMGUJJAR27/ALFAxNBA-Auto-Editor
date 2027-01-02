from dataclasses import dataclass

@dataclass
class ShotPlan:
    duration: float
    movement: str = "slow_push"
    transition: str = "cut"
    change_interval: float = 2.0

    def validate(self):
        if self.duration <= 0:
            raise ValueError("Shot duration must be positive")
        if self.movement not in {"static", "slow_push", "slow_pull", "pan_left", "pan_right", "parallax"}:
            raise ValueError("Unsupported camera movement")
        if self.transition not in {"cut", "dissolve", "match_cut", "dip_to_black"}:
            raise ValueError("Unsupported transition")
        if self.change_interval < 0.5:
            raise ValueError("Change interval is too aggressive")
        return True

class CinematicDocumentaryEditor:
    """Evidence-first shot planning; camera movement is restrained and bounded."""
    @staticmethod
    def plan(duration, movement="slow_push", transition="cut", change_interval=2.0):
        shot = ShotPlan(float(duration), movement, transition, float(change_interval))
        shot.validate()
        return shot

    @staticmethod
    def transition_duration(transition, default=0.55):
        if transition == "dissolve":
            return float(default)
        if transition == "dip_to_black":
            return min(0.45, float(default))
        return 1 / 30

    @staticmethod
    def ffmpeg_motion_filter(plan, width=1920, height=1080, fps=30):
        plan.validate()
        frames = max(1, round(plan.duration * fps))
        if plan.movement == "static":
            return f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},fps={fps},setsar=1"
        zoom = "min(zoom+0.00018,1.025)" if plan.movement in {"slow_push", "parallax"} else "max(zoom-0.00018,1.0)"
        x = "iw/2-(iw/zoom/2)"
        if plan.movement == "pan_left":
            x = "iw/2-(iw/zoom/2)+on*0.035"
        elif plan.movement == "pan_right":
            x = "iw/2-(iw/zoom/2)-on*0.035"
        return (f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                f"crop={width}:{height},zoompan=z='{zoom}':x='{x}':"
                f"y='ih/2-(ih/zoom/2)':d=1:s={width}x{height}:fps={fps},setsar=1")
