"""Check that both halves of the fixture retain their physical clip counts."""
from core.errors import DomainError


def verify_clips(panel, proposed):
    per_side = panel["mounting_clips"] // 2
    if (proposed.front_clips, proposed.back_clips) != (per_side, per_side):
        raise DomainError(409, "Front and back clip counts must both match the mounting kit")
