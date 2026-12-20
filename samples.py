from pathlib import Path
import pymupdf as m
files=sorted((Path(__file__).parent/'datasheets').glob('*.pdf'))
