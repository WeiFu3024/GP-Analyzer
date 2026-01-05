GUITAR_MIDI_INSTRUMENT = (24, 31) # Acoustic Guitar (nylon) to Distortion Guitar range

# TIME SIGNATURE
TICK_PER_QUARTER_NOTE = 960
TIME_RESOLUTION = 48 # 48th note resolution (16 * 3)

# NOTES
NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'] # List of musical notes in an octave
STRING_TUNINGS = {
    'standard': ['E', 'A', 'D', 'G', 'B', 'E'],  # Standard guitar tuning from lowest to highest string
    'drop_d': ['D', 'A', 'D', 'G', 'B', 'E'],   # Drop D tuning
    'open_g': ['D', 'G', 'D', 'G', 'B', 'D'],    # Open G tuning
}
RELATIVE_NOTES = ['1', '#1', '2', 'b3', '3', '4', '#4', '5', 'b6', '6', 'b7', '7']
# CHORD FUNCTIONS
SCALE_DEGREE = {
    0: 'I',
    1: '#I',
    2: 'II',
    3: 'bIII',
    4: 'III',
    5: 'IV',
    6: '#IV',
    7: 'V',
    8: 'bVI',
    9: 'VI',
    10: 'bVII',
    11: 'VII',
}
QUALITY_RULES = {
    'maj':  dict(case='upper', suffix=''),
    'min':  dict(case='lower', suffix=''),
    'm':    dict(case='lower', suffix=''),
    'dim':  dict(case='lower', suffix='o'),
    'aug':  dict(case='upper', suffix='+'),
    'sus':  dict(case='inherit', suffix='sus'),
}

# CHORD TRANSFORMATION RULES
INVERTED_SCORE = [0, 1, 2, 3, 4, 5] # score for inverted chords, e.g. 5 for no inversion, 4 for first inversion, 3 for second inversion, etc.
CHORD_SHAPES = {
    # ===== Seventh chords =====
    "seventh": {
        (0, 4, 7, 10): ('7', 22),        # dominant 7
        (0, 4, 7, 11): ('maj7', 22),
        (0, 3, 7, 10): ('m7', 22),
        (0, 3, 6, 10): ('m7b5', 21),     # half-diminished
        (0, 3, 6, 9):  ('dim7', 21),
    },
    # ===== Triads =====
    "triad": {
        (0, 4, 7):    ('maj', 20),
        (0, 3, 7):    ('min', 20),
        (0, 3, 6):    ('dim', 18),
        (0, 4, 8):    ('aug', 18),
    },
    # ===== Suspended (no 3rd) =====
    "suspended": {
        (0, 5, 7):    ('sus4', 15),
        (0, 2, 7):    ('sus2', 15),
    },
    # ===== Sixth chords (common on guitar) =====
    "sixth": {
        (0, 4, 7, 9):  ('6', 19),
        (0, 3, 7, 9):  ('m6', 19),
    },
    # ===== Power chord (edge case but very guitar) =====
    "power": {
        (0, 7):        ('5', 10),
    }
}

# TONALITY IDENTIFICATION
TONALITIES = {
    # ===== Diatonic (strong tonal centers) =====
    'major':            [0, 2, 4, 5, 7, 9, 11],      # Ionian
    'natural_minor':    [0, 2, 3, 5, 7, 8, 10],      # Aeolian

    # ===== Harmonic / Melodic minor =====
    'harmonic_minor':   [0, 2, 3, 5, 7, 8, 11],
    'melodic_minor':    [0, 2, 3, 5, 7, 9, 11],      # ascending

    # ===== Modes (weaker tonal gravity) =====
    'dorian':           [0, 2, 3, 5, 7, 9, 10],
    'phrygian':         [0, 1, 3, 5, 7, 8, 10],
    'lydian':           [0, 2, 4, 6, 7, 9, 11],
    'mixolydian':       [0, 2, 4, 5, 7, 9, 10],
    'locrian':          [0, 1, 3, 5, 6, 8, 10],

    # ===== Pentatonic (melodic vocabularies) =====
    'major_pentatonic': [0, 2, 4, 7, 9],
    'minor_pentatonic': [0, 3, 5, 7, 10],

    # ===== Blues (color vocabularies) =====
    'blues_minor':      [0, 3, 5, 6, 7, 10],
    'blues_major':      [0, 2, 3, 4, 7, 9],

    # ===== Fallback / noise =====
    'chromatic':        list(range(12)),
}
SCALE_PRIOR = {
    'major': 1.2,
    'natural_minor': 1.2,
    'harmonic_minor': 1.1,
    'melodic_minor': 1.1,

    'dorian': 0.9,
    'phrygian': 0.8,
    'lydian': 0.9,
    'mixolydian': 0.9,
    'locrian': 0.7,

    'major_pentatonic': 0.8,
    'minor_pentatonic': 0.8,

    'blues_minor': 0.7,
    'blues_major': 0.7,

    'chromatic': 0.3,
}
# Krumhansl-Schmuckler profiles (normalized-ish)
KS_PROFILES = {
    'major': [6.35, 2.23, 3.48, 2.33, 4.38, 4.09,
              2.52, 5.19, 2.39, 3.66, 2.29, 2.88],
    'minor': [6.33, 2.68, 3.52, 5.38, 2.60, 3.53,
              2.54, 4.75, 3.98, 2.69, 3.34, 3.17],
}

# KEY TRACKING
BOOST_MAP = {
    # 半音 / 全音
    1: 0.5,  # 上半音
    -1: 0.5, # 下半音
    2: 0.4,
    -2: 0.4,
    # 五度 / 四度
    5: 0.7,
    -5: 0.7,
    # 平行大小調（mode 改變）
    'parallel': 0.6,
    # 相對大小調
    'relative': 0.6,
}

# JIANPU BEAT SYMBOLS
JIANPU_BEAT_SYMBOLS = {
    48: 'a', # whole note, convert to ' ' with - - - in note sequence later
    36: 'b', # dotted half note, convert to ' ' with - - in note sequence later
    24: 'c', # half note, convert to ' ' with - in note sequence later
    18: 'd', # dotted quarter note, convert to ' ' with . in note sequence later
    12: 'e', # quarter note
    9:  'f', # dotted eighth note, convert to '-' with . in note sequence later
    6:  '-', # eighth note
    3:  '=', # sixteenth note
    2:  't', # triplet eighth note (if there are 't t t' in the measure, convert to '[ 3 ]')
    1:  'o', # triplet sixteenth note (if there are 'o o o' in the measure, convert to '[ 6 ]')
}