"""Native Blender scene template. Implement scientific checks and full story first."""
from scienceframe.renderer import Camera
from scienceframe import blender_components as bc, materials as m

class Episode:
    def blender_setup(self,studio):
        self.base=bc.rounded_box(studio,(0,0,0),(5,3,.3),.10,m.STAGE,"stage")
        self.sphere=bc.sphere(studio,(-2,0,.75),.23,m.ACCENT_VIOLET)
    def blender_frame(self,studio,cue,progress,local_frame,cue_frames):
        studio.camera(Camera())
        self.sphere.location=(-2+4*progress,0,.75)
    def validate(self,timeline):
        # Intentionally prevent production until the episode has scientific and geometric checks.
        return [{"name":"replace placeholder with measured scientific and geometry tests","pass":False}]
