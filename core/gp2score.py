from music21 import stream, note, chord, meter, metadata, key, tempo, harmony, roman
from music21.articulations import UpBow, DownBow
from .constants import TICK_PER_QUARTER_NOTE, TIME_RESOLUTION, RELATIVE_NOTES, GUITAR_MIDI_INSTRUMENT, NOTES, JIANPU_BEAT_SYMBOLS
from .simple_score import SimpleScore
import guitarpro
from guitarpro.models import BeatStrokeDirection


def unit_to_quarter_length(duration_units, measure_units=TIME_RESOLUTION):
    """Convert unit duration to quarter notes"""
    return (duration_units / measure_units) * 4  # 4/4 as base

def content_to_text(all_content, all_keys, track_names=None, time_signature='4/4', output_filename=None):
    """
    Convert content to text format.
    
    Args:
        all_content: list of track contents, each track content is a list of measures
        all_keys: list of (root, mode) tuples for each measure
        track_names: optional list of track names (default None)
        time_signature: time signature string (default '4/4')
        output_filename: output filename (default None)
    """
    text_output = []
    
    # Track by track
    for track_idx, track_content in enumerate(all_content):
        # Add track header
        track_name = track_names[track_idx] if track_names and track_idx < len(track_names) else f"Track {track_idx+1}"
        text_output.append(f"\n{'='*60}")
        text_output.append(f"Track {track_idx+1}: {track_name}")
        text_output.append(f"{'='*60}")
        
        # Process each measure in this track
        for measure_idx, measure_content in enumerate(track_content):
            text_output.append(f"\nMeasure {measure_idx+1} ({time_signature}) - Key: {all_keys[measure_idx]}")
            text_output.append(f"{'Pos':>4} {'Dur':>4} {'Chord (Relative)':>20} {'Picking':>7} {'Notes':>20} {'NoteIdx'}")
            
            for content in measure_content:
                pos = content['pos']
                dur = content['duration']
                notes = content['notes']
                note_idx = content['note_idx']
                chord_name = content.get('chord_name', '')
                relative_chord_name = content.get('relative_chord_name', '')
                picking = content['picking']
                notes_str = '-'.join(notes) if notes else ''
                note_idx_str = str(note_idx) if note_idx else ''
                # Show both chord_name and relative_chord_name in text output
                chord_display = f"{chord_name}"
                if relative_chord_name:
                    chord_display += f" ({relative_chord_name})"
                text_output.append(f"{pos:4} {dur:4} {chord_display:20} {picking:7} {notes_str:20} {note_idx_str}")
        
        text_output.append("")  # empty line between tracks
    
    if output_filename:
        with open(output_filename, 'w', encoding='utf-8') as f:
            f.write('\n'.join(text_output))
        print(f"Text score exported to {output_filename}")
    else:
        return '\n'.join(text_output)

def content_to_musicxml(all_content, all_keys, track_instruments, time_signature='4/4', file_tempo=120, filename='output_strumming.xml', use_relative_chord=False, title='Generated Guitar Score by GP2Score', composer='GP2Score'):
    """
    Convert content to MusicXML format.
    
    Args:
        all_content: list of track contents, each track content is a list of measures, each measure is a list of (pos, dur, notes, chord_name, picking)
        all_keys: list of (root, mode) tuples for each measure
        track_instruments: list of track instruments
        time_signature: time signature string (default '4/4')
        file_tempo: tempo in BPM (default 120)
        filename: output filename
        use_relative_chord: if True, use relative_chord_name, else use chord_name (default False)
    """
    s = stream.Score()
    s.insert(0, metadata.Metadata())
    s.metadata.title = title
    s.metadata.composer = composer
    
    # Track whether tempo has been set (only set once in the first track's first measure)
    tempo_set = False

    # track by track
    for track_idx, (track_instrument, track_content) in enumerate(zip(track_instruments, all_content)):
        t = stream.Part()
        t.id = f"track_{track_idx}_{track_instrument}"
        previous_chord_name = ''  # Reset for each track
        
        for i, item in enumerate(track_content):
            measure_idx = i
            m = stream.Measure(number=measure_idx+1)
            m.timeSignature = meter.TimeSignature(time_signature)
            
            # Set tempo only once in the first track's first measure
            if not tempo_set and track_idx == 0 and i == 0:
                tempo_mark = tempo.MetronomeMark(number=int(file_tempo))
                m.insert(0, tempo_mark)
                tempo_set = True
            
            # set key from all_keys (only in first measure of each track, or every measure)
            # For now, set key in every measure
            key_root, key_mode = all_keys[i]
            # Create Key object from root and mode
            # Handle mode names: 'major', 'minor', 'natural_minor', etc.
            if key_mode == 'major':
                key_obj = key.Key(key_root, 'major')
            elif key_mode in ['minor', 'natural_minor']:
                key_obj = key.Key(key_root, 'minor')
            else:
                # For other modes, default to major
                key_obj = key.Key(key_root, 'major')
            m.insert(0, key_obj)

            for content in item:
                pos = content['pos']
                dur = content['duration']
                notes = content['notes']
                note_idx = content['note_idx']
                chord_name = content.get('chord_name', '')
                relative_chord_name = content.get('relative_chord_name', '')
                picking = content['picking']
                qlen = unit_to_quarter_length(dur)
                insert_pos = unit_to_quarter_length(pos)

                if len(notes) == 0:
                    continue
                elif len(notes) == 1:
                    n = note.Note(note_idx[0])
                else:
                    n = chord.Chord(note_idx, root=note_idx[0])

                n.quarterLength = qlen

                # Use harmony instead of lyric for chord annotation
                # Choose chord name based on use_relative_chord flag
                display_chord_name = relative_chord_name if use_relative_chord else chord_name
                
                # Add harmony if chord name exists and is different from previous
                if display_chord_name and display_chord_name != previous_chord_name:
                    h = None
                    try:
                        if use_relative_chord:
                            # For relative chords, use RomanNumeral
                            # Get the current key for RomanNumeral
                            key_root, key_mode = all_keys[i]
                            if key_mode == 'major':
                                key_obj_for_roman = key.Key(key_root, 'major')
                            elif key_mode in ['minor', 'natural_minor']:
                                key_obj_for_roman = key.Key(key_root, 'minor')
                            else:
                                key_obj_for_roman = key.Key(key_root, 'major')
                            
                            try:
                                # Try to create RomanNumeral from relative chord name
                                # RomanNumeral can handle formats like 'I', 'ii', 'V7', etc.
                                rn = roman.RomanNumeral(display_chord_name, key_obj_for_roman)
                                # Create ChordSymbol from RomanNumeral's figure
                                # RomanNumeral.figure gives the absolute chord name
                                h = harmony.ChordSymbol(rn.figure)
                            except Exception:
                                # If RomanNumeral parsing fails, fall back to using lyric
                                # This handles cases where the format doesn't match RomanNumeral expectations
                                n.addLyric(display_chord_name)
                                if n.lyrics:
                                    n.lyrics[0].style.fontFamily = 'Times New Roman'
                        else:
                            # For absolute chords, use ChordSymbol directly
                            h = harmony.ChordSymbol(display_chord_name)
                        
                        # Insert harmony if successfully created
                        if h is not None:
                            m.insert(insert_pos, h)
                    except Exception as e:
                        # If harmony parsing fails, use lyric as fallback
                        if display_chord_name:
                            n.addLyric(display_chord_name)
                            if n.lyrics:
                                n.lyrics[0].style.fontFamily = 'Times New Roman'
                        # Uncomment for debugging:
                        # print(f"Failed to create harmony for '{display_chord_name}': {e}")
                elif display_chord_name in RELATIVE_NOTES:
                    # add a lyric to the note
                    n.addLyric(display_chord_name)
                    if n.lyrics:
                        n.lyrics[0].style.fontFamily = 'Times New Roman'
                
                previous_chord_name = display_chord_name

                # articulations: up/down for strumming
                if picking:
                    if picking in ('↑', 'up'):
                        art = UpBow()
                    elif picking in ('↓', 'down'):
                        art = DownBow()
                    else:
                        art = None
                    if art:
                        n.articulations.append(art)

                m.insert(insert_pos, n)

            # Append measure to the Part (not Score)
            t.append(m)
        
        # Append the Part to the Score
        s.append(t)

    s.write('musicxml', fp=filename)
    print(f"MusicXML score exported to {filename}")

def duration_to_units(duration, is_dotted=False):
        base_duration = TIME_RESOLUTION // duration if duration > 0 else 1
        if is_dotted:
            return base_duration + base_duration // 2
        else:
            return base_duration

def content_to_gp(all_content, all_keys, track_instruments, gp_data, output_filename):
    """
    Add analyzed content back to gp_data and save as a new GP file.
    """

    # collect guitar tracks
    guitar_tracks = []
    for track in gp_data.tracks:
        if track.channel.instrument in range(
            GUITAR_MIDI_INSTRUMENT[0],
            GUITAR_MIDI_INSTRUMENT[1] + 1
        ):
            guitar_tracks.append(track)

    assert len(guitar_tracks) == len(all_content)

    for track_content, track in zip(all_content, guitar_tracks):
        previous_chord = None
        previous_rel = None

        for measure_idx, (measure_content, measure) in enumerate(zip(track_content, track.measures)):
            key_root, key_mode = all_keys[measure_idx]
            measure.key = key.Key(key_root, key_mode)
            
            # Set KeySignature in measureHeaders
            from guitarpro.models import KeySignature
            # Convert key_root and key_mode to KeySignature enum
            # Naming rules:
            # - C major -> CMajor, C minor -> CMinor
            # - C# major -> CMajorSharp, C# minor -> CMinorSharp
            # - D# major/minor might not exist, use enharmonic equivalents
            root_base = key_root.replace('#', '').replace('b', '')
            is_sharp = '#' in key_root
            is_flat = 'b' in key_root
            
            if key_mode == 'major':
                if is_sharp:
                    ks_name = f"{root_base}MajorSharp"
                elif is_flat:
                    ks_name = f"{root_base}MajorFlat"
                else:
                    ks_name = f"{root_base}Major"
            elif key_mode in ['minor', 'natural_minor']:
                if is_sharp:
                    ks_name = f"{root_base}MinorSharp"
                elif is_flat:
                    ks_name = f"{root_base}MinorFlat"
                else:
                    ks_name = f"{root_base}Minor"
            else:
                # Default to major
                if is_sharp:
                    ks_name = f"{root_base}MajorSharp"
                elif is_flat:
                    ks_name = f"{root_base}MajorFlat"
                else:
                    ks_name = f"{root_base}Major"
            
            # Try to get KeySignature enum value
            try:
                ks_enum = getattr(KeySignature, ks_name)
                gp_data.measureHeaders[measure_idx].keySignature = ks_enum
            except AttributeError:
                # If not found, try without sharp/flat suffix first, then fallback to CMajor
                try:
                    if is_sharp or is_flat:
                        # Try without sharp/flat
                        fallback_name = f"{root_base}Major" if key_mode == 'major' else f"{root_base}Minor"
                        ks_enum = getattr(KeySignature, fallback_name)
                        gp_data.measureHeaders[measure_idx].keySignature = ks_enum
                    else:
                        # Final fallback to CMajor
                        gp_data.measureHeaders[measure_idx].keySignature = KeySignature.CMajor
                except AttributeError:
                    # Final fallback
                    gp_data.measureHeaders[measure_idx].keySignature = KeySignature.CMajor
            
            time_signature = measure.timeSignature # numerator, denominator, isDotted, tuplet, enters
            number_of_units = time_signature.numerator * TIME_RESOLUTION // time_signature.denominator.value # number of units in a measure, e.g. 3/4 = 3 * 24 / 4 = 18 units
            ticks_per_unit = TICK_PER_QUARTER_NOTE * time_signature.numerator * 4 // time_signature.denominator.value // number_of_units

            all_beats = []
            for voice in measure.voices:
                for beat in voice.beats:     # flatten the beats list of each voice into a single list
                    all_beats.append((beat.start, beat))
            all_beats.sort(key=lambda x: x[0])

            first_beat_start = all_beats[0][0]
            
            for beat_start_tick, beat in all_beats:
                relative_pos = beat_start_tick - first_beat_start
                pos = relative_pos // ticks_per_unit if ticks_per_unit > 0 else 0
                if pos >= number_of_units:
                    continue

                # ---- TEXT ----
                for i, item in enumerate(measure_content):
                    if item['pos'] == pos:
                        idx = i
                        break
                chord_name = measure_content[idx].get('chord_name')
                rel_chord = measure_content[idx].get('relative_chord_name')
                picking = measure_content[idx].get('picking')

                texts = []
                if rel_chord and rel_chord != previous_rel:
                    texts.append(rel_chord)
                    previous_rel = rel_chord

                if chord_name and chord_name != previous_chord:
                    texts.append(f"({chord_name})")
                    previous_chord = chord_name

                if texts:
                    beat.text = "\n".join(texts)

                # ---- PICKING (beat-level) ----
                if picking:
                    if picking in ('↑', 'up'):
                        beat.effect.pickStroke = BeatStrokeDirection.up
                    elif picking in ('↓', 'down'):
                        beat.effect.pickStroke = BeatStrokeDirection.down

    guitarpro.write(gp_data, output_filename)
    print(f"Annotated GP file exported to {output_filename}")

def content_to_jianpu(all_content, all_keys, track_instruments, output_filename):
    '''
    Convert to Jianpu-like format.
    Example:
        Time Signature: 4/4
        Key:     | C major | | | C# major | ...
        Track 1: | 1 2 3 4 | | | ...
        Track 2: | I - - - | | | ...
        ...
    If relative_chord_name is empty, change to '0' to indicate rest
    '''
    jianpu_content = [] # list of [(key, [track1: (chord_name_seq, beat_symbol_seq, picking_seq), track2...]), ...]
    for measure_idx, key_tuple in enumerate(all_keys):
        # Format key as string: "C major" or "C# minor"
        key_root, key_mode = key_tuple
        key_str = f"{key_root} {key_mode}"
        jianpu_measure_content = (key_str, [])
        for track_content in all_content:
            measure_content = trim_multi_voice(track_content[measure_idx]) # trim the multi-voice content
            # Use relative_chord_name for jianpu format
            chord_name_seq = [beat.get('relative_chord_name', '') for beat in measure_content]
            for i, chord_name in enumerate(chord_name_seq):
                if chord_name == '':
                    chord_name_seq[i] = '0'
            beat_symbol_seq = jianpu_beat_symbol(measure_content)
            # Get picking sequence
            picking_seq = []
            for beat in measure_content:
                picking = beat.get('picking', '')
                # Convert picking to display format
                if picking in ('↑', 'up'):
                    picking_seq.append('↑')
                elif picking in ('↓', 'down'):
                    picking_seq.append('↓')
                else:
                    picking_seq.append('')
            jianpu_measure_content[1].append((chord_name_seq, beat_symbol_seq, picking_seq))
        jianpu_content.append(jianpu_measure_content)
    
    # Export to file
    export_jianpu(jianpu_content, output_filename)
    print(f"Jianpu score exported to {output_filename}")
    
    return jianpu_content

def trim_multi_voice(measure_content):
    '''
    Remove the multi-voice content from the measure, keep the voice with most notes, unique id is pos
    '''
    unique_pos = {}
    for i, beat in enumerate(measure_content):
        if beat['pos'] not in unique_pos:
            unique_pos[beat['pos']] = beat
        else: # compare the number of notes in the beat
            if len(beat['notes']) > len(unique_pos[beat['pos']]['notes']):
                unique_pos[beat['pos']] = beat
    return list(unique_pos.values())

def jianpu_beat_symbol(measure_content):
    '''
    Derive the beat symbol from the measure content.
    '''
    total_duration = 0
    legal_durations = list(JIANPU_BEAT_SYMBOLS.keys())
    beat_symbol_seq = []
    for i, beat in enumerate(measure_content):
        duration = beat['duration']
        total_duration += duration
        if duration == 0:
            continue

        symbol = JIANPU_BEAT_SYMBOLS.get(duration, 'x')
        if symbol == 'x':
            # find first legal duration that is shorter than duration
            print(f'Unknown duration: {duration}')
            for d in legal_durations:
                if d < duration:
                    symbol = JIANPU_BEAT_SYMBOLS.get(d, 'x')
                    break
        
        beat_symbol_seq.append(symbol)
    if total_duration != TIME_RESOLUTION:
        print(f'Warning: Total duration of measure is {total_duration}, not {TIME_RESOLUTION}')

    return beat_symbol_seq

def export_jianpu(jianpu_content, output_filename, measure_per_line=4):
    '''
    export jianpu content to file
    Format (each line contains key, track 1 chord, track 1 beat, track 2 chord, track 2 beat, ...):
        Time Signature: 4/4
        
        Key:     | C major | | | C# major |
        Track 1: | Cmaj -  | | | Dmaj     |
                 | -   -   | | | -        |
        Track 2: | I   -   | | | ii       |
                 | -   -   | | | -        |
        
    Requirements:
    - track N chord and track N beat should align at each beat position
    - All measure strings (key, track 1 chord, track 1 beat, etc.) should have the same length
    - Pad shorter strings with spaces at the end
    '''
    if not jianpu_content:
        return
    
    # Get number of tracks from first measure
    num_tracks = len(jianpu_content[0][1])
    num_measures = len(jianpu_content)
    
    # Process each measure: convert and align chord names and beat symbols
    processed_measures = []
    for measure_idx, (key_str, track_contents) in enumerate(jianpu_content):
        measure_data = {
            'key': key_str,
            'tracks': []
        }
        
        for track_idx, track_data_tuple in enumerate(track_contents):
            # Unpack: (chord_name_seq, beat_symbol_seq, picking_seq)
            if len(track_data_tuple) == 3:
                chord_name_seq, beat_symbol_seq, picking_seq = track_data_tuple
            else:
                # Backward compatibility: if no picking_seq, use empty list
                chord_name_seq, beat_symbol_seq = track_data_tuple
                picking_seq = [''] * len(chord_name_seq)
            
            # Convert and align chord names and beat symbols
            chord_name_seq_copy = list(chord_name_seq)
            beat_symbol_seq_copy = list(beat_symbol_seq)
            picking_seq_copy = list(picking_seq)
            
            # Apply conversion based on beat symbols
            chord_name_seq_copy, beat_symbol_seq_copy = convert_chord_name_by_beat_symbol(
                chord_name_seq_copy, beat_symbol_seq_copy
            )
            
            # Align chord names and beat symbols (align at each beat position)
            chord_name_seq_copy, beat_symbol_seq_copy = align_chord_name_and_beat_symbol(
                chord_name_seq_copy, beat_symbol_seq_copy
            )
            
            # Align picking sequence with chord/beat sequences
            # picking should align with each beat position, matching the length of chord/beat
            aligned_picking_seq = []
            for i, (chord, beat) in enumerate(zip(chord_name_seq_copy, beat_symbol_seq_copy)):
                # Get picking for this position
                if i < len(picking_seq_copy):
                    picking = picking_seq_copy[i]
                else:
                    picking = ''
                
                # Align picking symbol to match the max length of chord and beat at this position
                # This ensures picking aligns with chord/beat at each beat position
                max_pos_len = max(len(chord), len(beat))
                if picking:
                    picking_aligned = picking.ljust(max_pos_len)
                else:
                    picking_aligned = ' ' * max_pos_len
                aligned_picking_seq.append(picking_aligned)
            
            measure_data['tracks'].append({
                'chord': chord_name_seq_copy,
                'beat': beat_symbol_seq_copy,
                'picking': aligned_picking_seq
            })
        
        processed_measures.append(measure_data)
    
    # Build measure strings for each measure (without | | wrapper yet)
    measure_strings = []  # List of dicts: {'key': str, 'tracks': [{'chord': str, 'beat': str}, ...]}
    
    for measure_data in processed_measures:
        # Build key content string: "C major"
        key_content_str = measure_data['key']
        
        # Build track content strings
        track_measure_strs = []
        for track_data in measure_data['tracks']:
            # Join chord names: "Cmaj -"
            chord_str = ' '.join(track_data['chord'])
            # Join beat symbols: "-   -"
            beat_str = ' '.join(track_data['beat'])
            # Join picking symbols: "↑   ↓"
            picking_str = ' '.join(track_data.get('picking', [''] * len(track_data['chord'])))
            track_measure_strs.append({
                'chord': chord_str,
                'beat': beat_str,
                'picking': picking_str
            })
        
        measure_strings.append({
            'key': key_content_str,
            'tracks': track_measure_strs
        })
    
    # Pad each measure's content internally (key, track chords, track beats, track pickings should align within each measure)
    padded_measures = []
    for measure in measure_strings:
        # Find max length within this measure (key, all track chords, all track beats, all track pickings)
        all_lens = [len(measure['key'])]
        for track_idx in range(num_tracks):
            all_lens.append(len(measure['tracks'][track_idx]['chord']))
            all_lens.append(len(measure['tracks'][track_idx]['beat']))
            all_lens.append(len(measure['tracks'][track_idx].get('picking', '')))
        max_len = max(all_lens)
        
        # Pad all content in this measure to max_len
        padded_key = measure['key'].ljust(max_len)
        padded_tracks = []
        for track_idx in range(num_tracks):
            padded_tracks.append({
                'chord': measure['tracks'][track_idx]['chord'].ljust(max_len),
                'beat': measure['tracks'][track_idx]['beat'].ljust(max_len),
                'picking': measure['tracks'][track_idx].get('picking', '').ljust(max_len)
            })
        padded_measures.append({
            'key': padded_key,
            'tracks': padded_tracks
        })
    
    # Write to file
    with open(output_filename, 'w', encoding='utf-8') as f:
        # Write time signature header
        f.write(output_filename.replace('.txt', '') + '\n')
        f.write('Time Signature: 4/4\n')
        f.write('\n')

        # Write measures in groups of measure_per_line
        for group_start in range(0, num_measures, measure_per_line):
            f.write(f"Measure: {group_start+1} - {group_start+measure_per_line}\n")
            group_end = min(group_start + measure_per_line, num_measures)
            group_measures = padded_measures[group_start:group_end]
            
            # Write key line: "Key:     | C major | C major | ..."
            # Format: | content1 | content2 | content3 |
            f.write('Key:     ')
            key_contents = [m['key'] for m in group_measures]
            f.write('| ' + ' | '.join(key_contents) + ' |')
            f.write('\n')
            
            # Write each track (chord, beat, and picking on separate lines)
            for track_idx in range(num_tracks):
                # Track chord line: "Track 1: | Cmaj - | Dmaj | ..."
                f.write(f'Track {track_idx+1}: ')
                chord_contents = [m['tracks'][track_idx]['chord'] for m in group_measures]
                f.write('| ' + ' | '.join(chord_contents) + ' |')
                f.write('\n')
                
                # Track beat line (aligned with chord line): "         | -   - | - | ..."
                f.write('         ')  # Same indent as "Track N: "
                beat_contents = [m['tracks'][track_idx]['beat'] for m in group_measures]
                f.write('| ' + ' | '.join(beat_contents) + ' |')
                f.write('\n')
                
                # Track picking line (aligned with chord/beat line): "         | ↑   ↓ | ↑ | ..."
                f.write('         ')  # Same indent as "Track N: "
                picking_contents = [m['tracks'][track_idx].get('picking', '') for m in group_measures]
                f.write('| ' + ' | '.join(picking_contents) + ' |')
                f.write('\n')
            
            # Empty line between measure groups
            if group_end < num_measures:
                f.write('\n')

def convert_chord_name_by_beat_symbol(chord_name_seq, beat_symbol_seq):
    for i, (chord_name, beat_symbol) in enumerate(zip(chord_name_seq, beat_symbol_seq)):
        if beat_symbol == 'a':
            chord_name_seq[i] = chord_name + ' - - -'
            beat_symbol_seq[i] = ' '
        if beat_symbol == 'b':
            chord_name_seq[i] = chord_name + ' - -'
            beat_symbol_seq[i] = ' '
        if beat_symbol == 'c':
            chord_name_seq[i] = chord_name + ' -'
            beat_symbol_seq[i] = ' '
        if beat_symbol == 'd':
            chord_name_seq[i] = chord_name + '.'
            beat_symbol_seq[i] = ' '
        if beat_symbol == 'e':
            beat_symbol_seq[i] = ' '
        if beat_symbol == 'f':
            chord_name_seq[i] = chord_name + '.'
            beat_symbol_seq[i] = '-'
        if beat_symbol == 't':
            if beat_symbol_seq[i-2] == beat_symbol_seq[i-1] == beat_symbol_seq[i]:
                beat_symbol_seq[i] = ']'
                beat_symbol_seq[i-1] = '3'
                beat_symbol_seq[i-2] = '['
        if beat_symbol == 'o':
            if beat_symbol_seq[i-2] == beat_symbol_seq[i-1] == beat_symbol_seq[i]:
                beat_symbol_seq[i] = ']'
                beat_symbol_seq[i-1] = '6'
                beat_symbol_seq[i-2] = '['

    return chord_name_seq, beat_symbol_seq

def align_chord_name_and_beat_symbol(chord_name_seq, beat_symbol_seq):
    new_chord_name_seq = []
    new_beat_symbol_seq = []

    for i, (chord_name, beat_symbol) in enumerate(zip(chord_name_seq, beat_symbol_seq)):
        chord_name_len = len(chord_name)
        beat_symbol_len = len(beat_symbol)
        if chord_name_len > beat_symbol_len:
            new_chord_name_seq.append(chord_name)
            new_beat_symbol_seq.append(beat_symbol + ' ' * (chord_name_len - beat_symbol_len))
        elif chord_name_len < beat_symbol_len:
            new_chord_name_seq.append(chord_name + ' ' * (beat_symbol_len - chord_name_len))
            new_beat_symbol_seq.append(beat_symbol)
        else:
            new_chord_name_seq.append(chord_name)
            new_beat_symbol_seq.append(beat_symbol)
    
    return new_chord_name_seq, new_beat_symbol_seq

# -----------------------------
# EXAMPLE USAGE
# -----------------------------
# all_content = [
#   [(0,12,['C4'],'Cmaj','↑'), (12,12,['E4'],'','↓'), ...],
#   ...
# ]
# all_keys = [('C','major'), ('C','major'), ...]
if __name__ == "__main__":
    gp_file = "test_files/Yorushika-Say It. _  言って。-07-31-2025.gp5"
    # gp_file = "test_files/siinamota-少女A _ Young Girl A-03-23-2025.gp5"
    # gp_file = "test_files/Bobby Helms-Jingle Bell Rock-12-19-2025.gp5"
    print(f"Parsing {gp_file}...")
    gp_data = guitarpro.parse(gp_file)
    simple_tab = SimpleScore(gp_data, debug=False, use_ks=True)

    print(f"Generating simple score...")
    all_content, all_keys = simple_tab.generate_simple_score()
    track_instruments = [track.channel.instrument for track in simple_tab.guitar_tracks]
    track_names = [track.name for track in simple_tab.guitar_tracks]

    # export text
    text_score = content_to_text(all_content, all_keys, track_names=track_names, output_filename=gp_file.replace('.gp5', '.txt'))
    
    # export musicxml
    # Set use_relative_chord=True to use relative chord names (e.g., I, ii, V7)
    # Set use_relative_chord=False to use absolute chord names (e.g., C, Dm, G7)
    content_to_musicxml(all_content, all_keys, track_instruments, file_tempo=simple_tab.tempo, filename=gp_file.replace('.gp5', '.musicxml'), use_relative_chord=True, title=simple_tab.title, composer=simple_tab.artist)
    
    # export gp file with analyzed information
    output_gp_file = gp_file.replace('.gp5', '_analyzed.gp5')
    content_to_gp(all_content, all_keys, track_instruments, gp_data, output_gp_file)

    # export jianpu
    jianpu_content = content_to_jianpu(all_content, all_keys, track_instruments, output_filename=gp_file.replace('.gp5', '_jianpu.txt'))
