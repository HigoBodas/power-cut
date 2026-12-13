from hypecut.scoring.base import ScoredSegment
from hypecut.rhythm_matching import match_segments_to_rhythm

def test_match_segments_to_rhythm():
    # Setup dummy scored segments
    # 5 clips of lengths 1, 2, 3, 4, 5
    segments = []
    for i in range(1, 6):
        segments.append(ScoredSegment(
            source_clip=None,
            start_sec=0.0,
            end_sec=float(i),
            score=10.0,
            is_drone=False,
            sharpness_norm=1.0,
            motion_norm=1.0,
            face_norm=1.0
        ))
        
    ref_profile = {
        "avg_cut_duration": 3.0,
        "clusters_3plus": []
    }
    
    total_duration = 10.0
    matched = match_segments_to_rhythm(segments, ref_profile, total_duration)
    
    assert len(matched) > 0
    # The sum of target_sequence should be >= total_duration
    # We should have a few clips matched around avg_cut_duration (3.0)
