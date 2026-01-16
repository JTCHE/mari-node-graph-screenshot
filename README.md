# Mari Node Graph Screenshot

High-resolution screenshot tool for Foundry Mari's Node Graph. Captures large node networks by tiling the viewport and stitching images together.

## Features

- **Tiled Capture**: Automatically breaks large node graphs into tiles and stitches them seamlessly
- **Live Preview**: Shows output dimensions and tile count as you adjust settings
- **Navigator Auto-Crop**: Automatically detects and removes the navigator map from captures
- **Persistent Settings**: Remembers your preferences across sessions

## Installation

1. Navigate to your Mari Scripts folder:
   - **Windows**: `C:\Users\<YourUsername>\Documents\Mari\Scripts\`
   - **macOS/Linux**: `~/Documents/Mari/Scripts/`
   - Create the folder if it doesn't exist
2. Drag and drop `mari_nodegraph_capture.py` into this folder
3. Restart Mari
4. The tool appears as **Scripts → Screenshot** in the menu bar

## Usage

1. Open a Mari project with nodes in the Node Graph
2. Whilst not having anything selected, press F to fit all the Node Graph
3. Click **Scripts → Screenshot**
4. Configure settings:
   - **File**: Output PNG path
   - **Zoom**: Output zoom level (1.0 = 100%)
   - **Margins**: Extra pixels around edges
   - **Crop Right**: Auto-detect (-1) removes navigator map
   - **Tile Delay**: Time between captures for viewport refresh
   - **Tile Overlap**: Prevents grid lines (2px recommended)
5. Click OK to capture

## Requirements

- Foundry Mari 7.5+
- PySide2 (bundled with Mari)

## License

MIT License

Copyright (c) John Chedeville 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## Credits

Adapted from my fork of [Nuke's DAG Capture](https://github.com/JTCHE/nuke_dag_capture) implementation. Uses Mari's Qt API and NodeGraphView for viewport control.
