## Main Algorithm Overview

This system performs **symbolic guitar analysis** from Guitar Pro data, focusing on two core tasks:

1. **Chord recognition** from polyphonic fretboard content  
2. **Tonality (key) identification** across measures, including modulation awareness  

The design emphasizes **relative musical function** rather than absolute pitch, in order to better reflect how guitarists perceive harmony on the fretboard.

---

## 1. Chord Recognition

### 1.1 Input Representation

Each beat is represented as a set of sounded notes derived from:

- string + fret → absolute pitch
- applied performance effects (e.g. bends, slides, harmonics when applicable)

Multiple voices within a measure are first **collapsed into a single representative voice**, chosen by:
- identical beat position (`pos`)
- maximum note count (to preserve harmonic information)

This yields a time-ordered sequence of pitch sets per measure.

---

### 1.2 Pitch-Class Normalization

For each beat:

- Absolute pitches are reduced to **pitch classes (mod 12)**
- Octave information is discarded
- Duplicate pitch classes are removed

This produces a compact harmonic fingerprint that is invariant to register and voicing.

---

### 1.3 Chord Matching via Template Scoring

Chord recognition is performed by matching the pitch-class set against a predefined **chord template library**, including:

- triads (major, minor, diminished, augmented)
- seventh chords
- suspended and added-tone chords (sus2, sus4, add9, etc.)

For each candidate chord:

- the chord root is assumed
- expected intervals are compared against observed pitch classes
- a **coverage-based score** is computed

Penalties are applied for:
- missing essential chord tones
- extra non-chord tones

The highest-scoring candidate is selected as the recognized chord for that beat.

If no candidate exceeds a minimum confidence threshold, the beat is treated as:
- a single-note event, or
- a non-harmonic/rest event

---

## 2. Tonality (Key) Identification

### 2.1 Chord-to-Key Compatibility Scoring

Tonality is estimated **per measure**, based on the sequence of recognized chords.

For each candidate key (12 roots × modes):

- each chord is mapped to its **diatonic function** under that key
- a compatibility score is accumulated based on:
  - diatonic membership
  - functional strength (e.g. V, I weighted higher)
  - secondary dominants and common modulations (optionally boosted)

This allows musically close keys (e.g. C → G, C → A minor) to remain competitive.

---

### 2.2 Temporal Smoothing and Modulation

To avoid unstable key flipping:

- scores are smoothed across adjacent measures
- key changes are only emitted when:
  - the new key exceeds the previous by a confidence margin
  - or a strong functional pivot is detected

As a result:
- brief tonicizations do not force modulation
- sustained harmonic shifts are correctly identified as key changes

---

## 3. Relative Harmonic Representation

Once tonality is determined, chords may be rewritten as **relative harmonic symbols**:

- Roman numerals (I, ii, V⁷, ♭VII, etc.)
- or numeric Jianpu-style degrees (1, ♭3, 5, etc.)

This representation decouples:
- harmonic function
- absolute pitch
- instrument tuning

and enables:
- transposition-invariant analysis
- clearer harmonic comparison across pieces

---

## Design Philosophy

Rather than optimizing for exact theoretical correctness, the algorithm prioritizes:

- guitarist intuition
- harmonic proximity over strict legality
- robustness to performance artifacts

This makes the system suitable for:
- educational tools
- symbolic music preprocessing
- guitar-oriented MIR tasks
