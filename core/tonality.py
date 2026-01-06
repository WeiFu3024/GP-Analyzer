# recognize tonality of a sequency of notes
from collections import defaultdict
from .constants import NOTES, KS_PROFILES, SCALE_PRIOR, TONALITIES


def identify_tonality(notes_with_duration):
    """
    notes_with_duration: list of (note_name, duration)
    returns: dict of (root_note, tonality_name) -> score
    """
    # check, if notes_with_duration is a list of (note_name, duration)
    if not all(isinstance(i, tuple) and len(i) == 2 for i in notes_with_duration):
        # no duration, set duration to 1 by default
        notes_with_duration = [(note, 1) for note in notes_with_duration]
    scores = {}

    for root_idx, root_note in enumerate(NOTES):
        pc_weight = defaultdict(float)

        # build weighted pitch-class histogram
        for note, dur in notes_with_duration:
            pc = (NOTES.index(note) - root_idx) % 12
            pc_weight[pc] += dur

        total_weight = sum(pc_weight.values()) or 1.0

        for tonality_name, scale in TONALITIES.items():
            scale_len = len(scale)

            match = sum(
                pc_weight[pc]
                for pc in scale
            )

            outside = sum(
                w for pc, w in pc_weight.items()
                if pc not in scale
            )

            base_score = (
                match / total_weight
                - 1.2 * outside / total_weight
            )

            score = SCALE_PRIOR.get(tonality_name, 1.0) * base_score
            scores.setdefault(root_note, {})[tonality_name] = score

    return scores

def identify_tonality_ks(notes_with_duration):
    """
    Krumhansl-Schmuckler key-finding algorithm.
    
    This algorithm uses pitch-class profiles to identify the most likely key.
    For each possible root note, it:
    1. Builds a weighted pitch-class histogram (rotated to that root)
    2. Normalizes the histogram
    3. Computes dot product with KS profiles for major and minor modes
    4. Applies scale prior weights
    
    Args:
        notes_with_duration: list of (note_name, duration) tuples
                            If duration is missing, defaults to 1.0
    
    Returns:
        dict[root_note][mode] -> score
        where root_note is in NOTES and mode is 'major' or 'minor'
    """
    # Handle input format: ensure it's a list of (note, duration) tuples
    if not notes_with_duration:
        return {}
    
    if not all(isinstance(i, tuple) and len(i) == 2 for i in notes_with_duration):
        # no duration, set duration to 1 by default
        notes_with_duration = [(note, 1) for note in notes_with_duration]
    
    scores = {}

    for root_idx, root_note in enumerate(NOTES):
        # Build 12-dimensional weighted pitch-class histogram
        # Rotated so that the current root is at position 0
        hist = [0.0] * 12

        for note, dur in notes_with_duration:
            # Calculate pitch class relative to current root (0-11)
            pc = (NOTES.index(note) - root_idx) % 12
            hist[pc] += dur

        total = sum(hist)
        if total == 0:
            # No notes for this root, skip
            continue

        # Normalize histogram to get probability distribution
        hist = [h / total for h in hist]

        # Compute correlation with Krumhansl-Schmuckler profiles
        for mode, profile in KS_PROFILES.items():
            # Dot product: correlation between histogram and KS profile
            score = sum(h * p for h, p in zip(hist, profile))

            # Apply scale prior (prefer major/minor)
            score *= SCALE_PRIOR.get(mode, 1.0)

            scores.setdefault(root_note, {})[mode] = score

    return scores


if __name__ == "__main__":
    # Example usage
    notes = ['C', 'E', 'G', 'B']  # C major 7 chord
    scores = identify_tonality(notes)
    max_score = float('-inf')
    overall_best = None
    for root_note, tonality_scores in scores.items():
        print(f"Root Note: {root_note}")
        # for each root note, print max scoring tonality
        best_tonality = max(tonality_scores.items(), key=lambda x: x[1])
        print(f"  Best Tonality: {best_tonality[0]}, Score: {best_tonality[1]}")
        if best_tonality[1] > max_score:
            max_score = best_tonality[1]
            overall_best = (root_note, best_tonality[0], best_tonality[1])
    
    print(f"Overall Best Tonality: Root Note: {overall_best[0]}, Tonality: {overall_best[1]}, Score: {overall_best[2]}")