# GP Analyzer

<div align="center">
  <img src="figs/example_analyzed_output.png" alt="Analyzed Output Example" width="80%">
</div>

A Guitar Pro file analysis tool for parsing, analyzing, and converting Guitar Pro file formats.

## Features

- **File Parsing**: Supports parsing Guitar Pro (.gp5) file format
- **Tonality Analysis**: Automatically identifies the key and mode of musical pieces
- **Chord Analysis**: Analyzes and labels chord progressions
- **Multiple Export Formats**:
  - Text format (.txt)
  - MusicXML format (.musicxml)
  - Guitar Pro format (.gp5, with analyzed information)
  - Jianpu format (jianpu.txt)
- **Visualization**: Displays Guitar Pro files as ASCII text tablature

## Requirements

- Python 3.10

## Installation

1. Clone or download this project
```
git clone https://github.com/WeiFu3024/GP-Analyzer.git
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

Run the main program and specify a Guitar Pro file:

```bash
python main.py <gp_file> <output_directory>
```

Example:

```bash
python main.py test_files/example.gp5 test_output
```

**Input Example:**

<div align="center">
  <img src="figs/example_input.png" alt="Input Example">
</div>

The program will automatically generate the following files:
- `<filename>.txt` - Text format output
- `<filename>.musicxml` - MusicXML format output
- `<filename>_analyzed.gp5` - Guitar Pro file with analyzed information
- `<filename>_jianpu.txt` - Jianpu format output

### Visualization

Use the visualization tool to view Guitar Pro files as ASCII text tablature:

```bash
python core/visualize_gp_file.py <gp_file>
```

## Project Structure

- `main.py` - Main program entry point
- `core/gp2score.py` - Format conversion module (text, MusicXML, GP5, jianpu)
- `core/simple_score.py` - Core simplified score processing class
- `core/tonality.py` - Tonality identification module
- `core/chord_score.py` - Chord analysis module
- `core/constants.py` - Constant definitions
- `core/utils.py` - Utility functions
- `core/visualize_gp_file.py` - Visualization tool

## Dependencies

- `music21==9.9.1` - Music analysis and processing
- `pyguitarpro==0.10.1` - Guitar Pro file parsing

## Output Format Descriptions

### Text Format (.txt)

Contains detailed information for each track:
- Measure numbers and tonality
- Position, duration, chord names (absolute and relative)
- Picking direction
- Note information

<div align="center">
  <img src="figs/example_txt_output.png" alt="Text Output Example">
</div>

### MusicXML Format (.musicxml)

Standard MusicXML format that can be imported into various music software. Supports relative chord names (e.g., I, ii, V7) or absolute chord names (e.g., C, Dm, G7).

<div align="center">
  <img src="figs/example_musicxml_output.png" alt="MusicXML Output Example">
</div>

### Guitar Pro Format (_analyzed.gp5)

Preserves the original Guitar Pro file structure and adds analyzed chord and tonality information.

<div align="center">
  <img src="figs/example_analyzed_output.png" alt="Analyzed GP5 Output Example">
</div>

### Jianpu Format (jianpu.txt)

Outputs in jianpu (numbered musical notation) format, suitable for Chinese music education.

<div align="center">
  <img src="figs/example_jianpu_output.png" alt="Jianpu Output Example">
</div>

## Notes

- The program automatically identifies guitar tracks in the file for analysis
- If no guitar tracks are found in the file, the program will report an error and terminate
- Tonality analysis supports major/minor keys (using `use_ks=True` for Krumhansl-Schmuckler key-finding algorithm) or additional modes (using `use_ks=False` for plain heuristic key-finding algorithm)
<!-- 
## License

Please refer to the project license file. 
-->