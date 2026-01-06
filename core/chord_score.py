# score function of a predicted chord
from .constants import CHORD_SHAPES

interval_scores = {
  0: (2, 'unison', '0'),
  1: (0, 'b2', 'b2'),
  2: (1, '2/9', '2'),
  3: (3, 'm3', 'b3'),
  4: (3, 'M3', '3'),
  5: (1, '4/11', '4'),
  6: (-1, 'tritone', 'b5'),
  7: (3, 'P5', '5'),
  8: (-1, '#5', '#5'),
  9: (1, '6/13', '6'),
  10: (2, 'm7', 'b7'),
  11: (2, 'M7', '7'),
}


def score_chord(predicted_intervals, root_name=''):
    '''
    predicted_intervals: list of int, relative pitch semitones relative to root note
    returns: tuple of (str, int), chord name and score
    '''
    if len(predicted_intervals) == 1:
        return root_name, 0
    if len(predicted_intervals) == 2: # return interval score
        interval = (predicted_intervals[1] - predicted_intervals[0]) % 12
        score, name, symbol = interval_scores.get(interval, (0, 'unknown', ''))
        return root_name + ' ' + name, score

    pitch_classes = set(i % 12 for i in predicted_intervals)
    # print(pitch_classes)

    matched_shapes = []
    for tier, shapes in CHORD_SHAPES.items():
        for shape_intervals, (name, shape_score) in shapes.items():
            if set(shape_intervals).issubset(pitch_classes):
                matched_shapes.append((tier, shape_intervals, name, shape_score))
        if matched_shapes:
            break  # tier lock
    
    if not matched_shapes:
        best_shape = (None, (), '_unknown_', 0)
        shape_set = set()
    else:
        best_shape = max(matched_shapes, key=lambda x: x[3])
        shape_set = set(best_shape[1])

    interval_bonus = 0
    for pc in pitch_classes - shape_set:
        interval_bonus += interval_scores.get(pc, (0,))[0]

    # cap interval bonus
    interval_bonus = min(interval_bonus, best_shape[3] * 0.3)

    shape_set = set(best_shape[1])

    extensions = []
    for pc in pitch_classes - shape_set:
        ext_name = interval_scores[pc][2]
        extensions.append(ext_name)

    chord_name = f"{root_name}{best_shape[2]}"
    score = best_shape[3] + interval_bonus
    if extensions:
        chord_name += f" add({','.join(sorted(extensions))})"
    
    return chord_name, score

if __name__ == "__main__":
    # Example usage
    predicted_intervals = [4, 2, 7, 0, 10]  # Example intervals for a dominant 7 (add 2) chord, invar of order
    root_name = 'C'
    chord_name, score = score_chord(predicted_intervals, root_name)
    print(f"Chord: {chord_name}, Score: {score}")