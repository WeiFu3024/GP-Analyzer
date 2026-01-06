import sys
from core import analyze_gp

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python main.py <input_gp_file> <output_directory>")
        sys.exit(1)

    input_gp_file = sys.argv[1]
    output_directory = sys.argv[2]

    analyze_gp(input_gp_file, output_directory)