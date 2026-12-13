from hypecut.scoring.base import ScoredSegment
import random


def match_segments_to_rhythm(scored_segments: list[ScoredSegment], reference_profile: dict, total_duration: float) -> list[ScoredSegment]:
    """
    Gera uma sequência de cortes que imita o perfil de ritmo da referência,
    selecionando greedyly os melhores segmentos de scored_segments.
    """
    if not scored_segments:
        return []

    avg_cut_dur = reference_profile.get("avg_cut_duration", 3.0)
    if avg_cut_dur <= 0:
        avg_cut_dur = 3.0

    clusters = reference_profile.get("clusters_3plus", [])
    has_bursts = len(clusters) > 0

    target_sequence = []
    current_time = 0.0

    # Build target sequence
    while current_time < total_duration:
        # Determine next cut duration
        if has_bursts and random.random() < 0.15:  # 15% chance of a burst
            burst_len = random.randint(3, 5)
            for _ in range(burst_len):
                if current_time >= total_duration:
                    break
                dur = random.uniform(0.1, 0.4)
                target_sequence.append(dur)
                current_time += dur
        else:
            # Normal cut around avg
            variation = avg_cut_dur * 0.3
            dur = random.uniform(avg_cut_dur - variation, avg_cut_dur + variation)
            dur = max(0.5, dur)
            target_sequence.append(dur)
            current_time += dur

    # Match segments
    matched = []
    available = list(scored_segments)
    
    # Sort available by score descending to prefer good clips
    available.sort(key=lambda s: s.score, reverse=True)

    for target_dur in target_sequence:
        if not available:
            # Reset available if we run out (reuse clips)
            available = list(scored_segments)
            available.sort(key=lambda s: s.score, reverse=True)
            
        # Find the segment with duration closest to target_dur among the top-scoring half
        search_pool = available[:max(len(available) // 2, 1)]
        best_segment = min(search_pool, key=lambda s: abs((s.end_sec - s.start_sec) - target_dur))
        
        matched.append(best_segment)
        available.remove(best_segment)
        
    return matched
