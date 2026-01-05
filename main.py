import sys
from gp2score import *
import guitarpro

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python main.py <gp_file>")
        sys.exit(1)
    
    gp_file = sys.argv[1]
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
    content_to_musicxml(all_content, all_keys, track_instruments, file_tempo=simple_tab.tempo, filename=gp_file.replace('.gp5', '.musicxml'), use_relative_chord=True)
    
    # export gp file with analyzed information
    output_gp_file = gp_file.replace('.gp5', '_analyzed.gp5')
    content_to_gp(all_content, all_keys, track_instruments, gp_data, output_gp_file)

    # export jianpu
    jianpu_content = content_to_jianpu(all_content, all_keys, track_instruments, output_filename=gp_file.replace('.gp5', '_jianpu.txt'))
