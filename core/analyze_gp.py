import shutil
import os
from .gp2score import *
import guitarpro
from pathlib import Path

def analyze_gp(input_gp, output_dir, progress_callback=None):
    """
    Analyze Guitar Pro file and export to multiple formats.
    
    Args:
        input_gp: Path to input .gp5 file
        output_dir: Directory to save output files
        progress_callback: Optional callback function(message: str) to send progress updates
    """
    def log(message):
        if progress_callback:
            progress_callback(message)
        else:
            print(message)
    
    os.makedirs(output_dir, exist_ok=True)
    filename = os.path.basename(input_gp)
    gp_file = os.path.join(output_dir, filename)
    stem = Path(gp_file).stem
    text_file = os.path.join(output_dir, stem + '.txt')
    musicxml_file = os.path.join(output_dir, stem + '.musicxml')
    analyzed_gp_file = os.path.join(output_dir, stem + '_analyzed.gp5')
    jianpu_file = os.path.join(output_dir, stem + '_jianpu.txt')

    try:
        shutil.copy(input_gp, gp_file)
        # Don't log file copy messages with paths
    except shutil.SameFileError:
        # Don't log same file error messages with paths
        pass
    
    log(f"Parsing file...")
    gp_data = guitarpro.parse(gp_file)
    simple_tab = SimpleScore(gp_data, debug=False, use_ks=True, progress_callback=progress_callback)

    log(f"Generating simple score...")
    all_content, all_keys = simple_tab.generate_simple_score()
    track_instruments = [track.channel.instrument for track in simple_tab.guitar_tracks]
    track_names = [track.name for track in simple_tab.guitar_tracks]

    # export text
    text_score = content_to_text(all_content, all_keys, track_names=track_names, output_filename=text_file)
    log("Text score completed.")

    # export musicxml
    # Set use_relative_chord=True to use relative chord names (e.g., I, ii, V7)
    # Set use_relative_chord=False to use absolute chord names (e.g., C, Dm, G7)
    content_to_musicxml(all_content, all_keys, track_instruments, file_tempo=simple_tab.tempo, filename=musicxml_file, use_relative_chord=True, title=simple_tab.title, composer=simple_tab.artist)
    log("MusicXML completed.")
    
    # export gp file with analyzed information
    content_to_gp(all_content, all_keys, track_instruments, gp_data, analyzed_gp_file)
    log("Annotated GP file completed.")
    
    # export jianpu
    jianpu = content_to_jianpu(all_content, all_keys, track_instruments, output_filename=jianpu_file)
    log("Jianpu score completed.")

    return {
        "txt": text_file,
        "xml": musicxml_file,
        "gp5": analyzed_gp_file,
        "jianpu": jianpu_file
    }
