import guitarpro
import sys

def duration_to_16th_notes(duration_value, is_dotted=False):
    """
    Convert duration.value to number of 16th notes.
    duration.value: 1=whole, 2=half, 4=quarter, 8=eighth, 16=sixteenth, 32=thirty-second, etc.
    """
    base_duration = 16 // duration_value if duration_value > 0 else 1
    
    if is_dotted:
        return base_duration + base_duration // 2
    else:
        return base_duration

def visualize_gp_file(filename, debug=False):
    """
    Visualize Guitar Pro file as ASCII art tablature.
    Shows first guitar track with 6-line tab, 16th note resolution.
    Format: 1---2---3---4---| where each position is a 16th note.
    Uses '-' for silent/rest positions.
    Outputs 6 measures per line group.
    """
    try:
        song = guitarpro.parse(filename)
    except Exception as e:
        print(f"Error parsing file: {e}", file=sys.stderr)
        return
    
    # Find first guitar track
    GUITAR_MIDI_INSTRUMENT = (24, 31)  # Acoustic Guitar to Distortion Guitar range
    guitar_track = None
    
    for track in song.tracks:
        if track.channel.instrument in range(GUITAR_MIDI_INSTRUMENT[0], GUITAR_MIDI_INSTRUMENT[1] + 1):
            guitar_track = track
            break
    
    if guitar_track is None:
        print("No guitar track found!", file=sys.stderr)
        return
    
    print(f"Track: {guitar_track.name}")
    print(f"Tuning: {[string.value for string in guitar_track.strings]}")
    print()
    
    # Process all measures first, store results
    all_measures_data = []
    # In debug mode, only process first 12 bars for faster testing
    measures_to_process = guitar_track.measures[:12] if debug else guitar_track.measures
    
    for measure_idx, measure in enumerate(measures_to_process):
        # Get time signature for this measure
        numerator = measure.timeSignature.numerator
        denominator = measure.timeSignature.denominator.value
        
        # Calculate number of 16th notes in this measure
        # For 4/4: 4 beats * 4 sixteenth notes = 16 sixteenth notes
        # For 3/4: 3 beats * 4 sixteenth notes = 12 sixteenth notes
        beats_per_measure = numerator
        sixteenths_per_beat = 16 // denominator if denominator <= 16 else 1
        total_sixteenths = beats_per_measure * sixteenths_per_beat
        
        # Initialize tab lines (6 strings, from high E to low E for display)
        # String indices: 0=high E, 1=B, 2=G, 3=D, 4=A, 5=low E
        # Each position represents one 16th note
        tab_lines = [['-'] * total_sixteenths for _ in range(6)]
        
        # Collect all beats from all voices and sort by start time
        all_beats = []
        for voice in measure.voices:
            for beat in voice.beats:
                all_beats.append((beat.start, beat))
        
        # Sort by start time
        all_beats.sort(key=lambda x: x[0])
        
        # Calculate positions using relative timing
        # We'll use the first beat's start as reference (should be 0 for first measure)
        if all_beats:
            # Get measure start (first beat start should be 0 or measure start)
            first_beat_start = all_beats[0][0]
            
            # Calculate measure duration in ticks (approximate)
            # Standard is 960 ticks per quarter note
            ticks_per_quarter = 960
            measure_ticks = ticks_per_quarter * numerator * 4 // denominator
            
            # Process each beat
            for beat_start_tick, beat in all_beats:
                # Calculate position relative to measure start
                relative_pos = beat_start_tick - first_beat_start
                
                # Convert to 16th note position
                ticks_per_16th = measure_ticks // total_sixteenths
                pos = relative_pos // ticks_per_16th if ticks_per_16th > 0 else 0
                
                # Ensure position is within bounds
                if pos >= total_sixteenths:
                    continue
                
                # Get duration in 16th notes
                duration = duration_to_16th_notes(
                    beat.duration.value,
                    beat.duration.isDotted
                )
                
                if beat.notes:
                    # Place notes on the tab lines
                    for note in beat.notes:
                        string_num = note.string  # 1-6, where 1 is high E
                        fret_num = note.value
                        
                        # Convert string number to line index (1->0, 2->1, ..., 6->5)
                        line_idx = string_num - 1
                        
                        if 0 <= line_idx < 6 and pos < total_sixteenths:
                            # Place fret number at the start position
                            fret_str = str(fret_num)
                            # For multi-digit frets, use the full number if space allows
                            # Otherwise use first digit
                            if len(fret_str) == 1:
                                tab_lines[line_idx][pos] = fret_str
                            else:
                                # For multi-digit, try to fit as many digits as possible
                                # But for simplicity, use first digit for now
                                tab_lines[line_idx][pos] = fret_str[0]
                            
                            # Fill continuation with underscores (notes sustain)
                            # Use '_' to indicate continuation of notes longer than 16th note
                            for i in range(1, min(duration, total_sixteenths - pos)):
                                if pos + i < total_sixteenths:
                                    # Only overwrite if it's still '-', don't overwrite other notes
                                    if tab_lines[line_idx][pos + i] == '-':
                                        tab_lines[line_idx][pos + i] = '_'
        
        # Store this measure's data
        all_measures_data.append(tab_lines)
    
    # Output measures in groups of 6
    measures_per_group = 6
    for group_start in range(0, len(all_measures_data), measures_per_group):
        group_end = min(group_start + measures_per_group, len(all_measures_data))
        group_measures = all_measures_data[group_start:group_end]
        
        # Print measure numbers
        measure_numbers = [f"M{i+1}" for i in range(group_start, group_end)]
        print(" ".join(f"{num:20s}" for num in measure_numbers))
        
        # Print tab lines for all 6 strings
        string_names = ['E', 'B', 'G', 'D', 'A', 'E']
        for line_idx in range(6):
            string_name = string_names[line_idx]
            line_parts = []
            for measure_data in group_measures:
                line_content = ''.join(measure_data[line_idx])
                line_parts.append(f"{string_name}|{line_content}|")
            print(" ".join(line_parts))
        print()

if __name__ == "__main__":    
    gp_file = "test_files/Yorushika-Say It. _  言って。-07-31-2025.gp5"
    visualize_gp_file(gp_file, debug=True)
