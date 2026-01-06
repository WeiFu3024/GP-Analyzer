from .chord_score import score_chord
from .constants import NOTES, STRING_TUNINGS

def pos_to_note(string_idx, fret, tuning='standard'):
    '''
    string_idx: int, 0-5 for 6 strings (0 is low E, 5 is high E in standard tuning)
    freq: int, fret number
    tuning: str, e.g. 'standard', 'drop_d', 'open_g'
    returns: str, note name
    '''
    strings = STRING_TUNINGS.get(tuning, STRING_TUNINGS['standard'])
    open_note = strings[string_idx]
    open_note_idx = NOTES.index(open_note) # get index of open string note
    note_idx = (open_note_idx + fret) % len(NOTES) # get index of note at given fret 
    return NOTES[note_idx]

def chord_to_notes(chord, tuning='standard', low_to_high=False):
    '''
    chord: str, e.g. '1 1 2 3 3 1'
    tuning: str, e.g. 'standard', 'drop_d', 'open_g'
    notes: list of char, e.g. ['F', 'C', 'A', 'F', 'C', 'F']
    low_to_high: bool, if True, input is from low E to high E string, default is high E to low E
    '''
    # print(chord)
    assert len(chord) == 6, "Chord must have 6 positions for 6 strings"
    if not low_to_high:
        chord = chord[::-1]  # Reverse to low to high order

    notes = []
    for string_idx, fret_char in enumerate(chord):
        if fret_char == 'x' or fret_char == 'X':
            notes.append('x')  # Indicate muted string
            continue  # Skip muted strings
        fret = int(fret_char)
        note = pos_to_note(string_idx, fret, tuning)
        notes.append(note)

    if not low_to_high:
        notes = notes[::-1]  # Reverse back to high to low order
    return notes

def notes_to_chord_name(notes, root_idx=None):
    '''
    notes: list of char, e.g. ['F', 'C', 'A', 'F', 'C', 'F']
    root_idx: int, index of root note in notes list, default is None, iterate over all notes as potential roots
    returns: str, chord name, e.g. 'F major'
    '''
    notes_to_idx = []
    for note in notes:
        if note == 'x':
            notes_to_idx.append(-1)  # Indicate muted string
        else:
            notes_to_idx.append(NOTES.index(note))
    print(notes_to_idx)

    if root_idx is not None:
        relative_intervals = [(idx - notes_to_idx[root_idx]) % 12 for idx in notes_to_idx] # calculate intervals from root
        print(relative_intervals)
        chord_name, score = score_chord(relative_intervals, root_name=notes[root_idx])
        return chord_name
    else:
        # consider all notes as potential roots
        best_score = float('-inf')
        best_chord_name = 'unknown'
        for root_idx in range(len(notes_to_idx)):
            print(f"Trying root index: {root_idx}, note: {notes[root_idx]}")
            if notes[root_idx] == 'x':
                continue
            relative_intervals = [(idx - notes_to_idx[root_idx]) % 12 for idx in notes_to_idx if idx != -1] # calculate intervals from root
            chord_name, score = score_chord(relative_intervals, root_name=notes[root_idx])
            print(f"Root: {notes[root_idx]}, Intervals: {relative_intervals}, Chord: {chord_name}, Score: {score}")
            if score > best_score:
                best_score = score
                best_chord_name = chord_name
        return best_chord_name
            
if __name__ == "__main__":
    # Example usage
    # chord = '1 1 2 3 3 1'  # F major chord in standard tuning
    chord = input("Enter chord positions (e.g. '1 1 2 3 3 1'): ")
    notes = chord_to_notes(chord.split(), tuning='standard')
    print(f"Chord: {chord} -> Notes: {notes}")  # Output: Chord: 1 1 2 3 3 1 -> Notes: FCAFCF
    chord_name = notes_to_chord_name(notes) # get chord name, considering all notes as potential roots
    print(f"Identified Chord Name: {chord_name}")  # Output: Identified Chord Name: F major

    notes = ['D#', 'F#', 'A', 'D#', 'B', 'B', 'G']
    chord_name = notes_to_chord_name(notes)
    print(f"Identified Chord Name: {chord_name}")  