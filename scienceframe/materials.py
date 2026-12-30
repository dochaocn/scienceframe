"""Approved softbox material palette; colors are linear RGB internally."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Material:
    color: tuple
    metallic: float=0.
    roughness: float=.4
    emission: float=0.
    def __post_init__(self):
        if len(self.color)!=3 or not all(0<=v<=1 for v in self.color):raise ValueError("RGB must be [0,1]")
        if not 0<=self.metallic<=1 or not 0<=self.roughness<=1 or self.emission<0:raise ValueError("invalid material")
def hexmat(hexcolor,metallic=0.,roughness=.4,emission=0.):
    h=hexcolor.lstrip('#')
    if len(h)!=6:raise ValueError("six-digit RGB expected")
    return Material(tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4)),metallic,roughness,emission)
STEEL=hexmat('AABAC8',.88,.37);BRASS=hexmat('E2AE53',.83,.36);COPPER=hexmat('CF8849',.82,.39)
BASE=hexmat('2D4962',.35,.45);CERAMIC=hexmat('E0E2D9',.06,.39);RUBBER=hexmat('182B38',.09,.60)
RED=hexmat('D76451',.12,.43);BLUE=hexmat('5DABE3',.20,.42,.14);GOLD=hexmat('FFCF73',.24,.42,.16)
PURPLE=hexmat('D6B7FB',.15,.35,.23);CYAN=hexmat('5BD9EE',.13,.42,.22);GREEN=hexmat('8BE3AB',.13,.43,.20);WHITE=hexmat('DAE8EB',.06,.5,.10)
STAGE=Material((.027,.051,.083),.48,.52);INLAY=Material((.045,.082,.13),.4,.55);PATH=Material((.12,.33,.46),.3,.64,.18)
ACCENT_VIOLET=Material((.49,.17,.82),.22,.34,.42);ACCENT_CYAN=Material((.055,.76,.87),.22,.38,.50);ACCENT_AMBER=Material((.98,.52,.06),.24,.38,.44);ACCENT_GREEN=Material((.13,.65,.33),.24,.43,.23)
