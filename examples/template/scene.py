"""Replace this scaffold with topic-specific objects, motion and numeric checks."""
from scienceframe.renderer import Scene,Camera,ball
from scienceframe import components as c, materials as m
class Episode(Scene):
    def static(self,studio,cue):
        studio.camera(Camera());studio.draw_all(c.platform())
    def dynamic(self,studio,cue,progress,local_frame,cue_frames):
        studio.camera(Camera());studio.draw(ball((-2+4*progress,0,.75),.23,m.ELECTRON))
    def validate(self,timeline):
        # Intentionally block a formal build until scientific tests are authored.
        return [{"name":"replace template with topic-specific science and collision tests","pass":False}]
