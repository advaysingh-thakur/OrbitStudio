# Orbit Studio

Orbit Arcade is a Windows learning game for Python, Java and Verilog HDL. Explore 102 missions, drive a rover, predict digital waveforms and solve 18 graded programming challenges.

## Play on Windows x64

1. Download **OrbitStudio.zip** from [Releases](../../releases/latest). Choose the game package rather than the automatically generated source archive.
2. Extract the entire archive to a short local path.
3. Open **Play.cmd** and keep its console open. The game launches in your browser.
4. Open **Programs** to run code or **Missions** to start the lessons.

The package includes CPython 3.12 with NumPy and Pandas, OpenJDK 21 and Icarus Verilog 13. After extraction the game runs offline.

**Run only code you trust.** Programs run with your Windows permissions. The runner limits time, memory and output but does not isolate your files or network. Keep the server on localhost.

## Source and development

The interface, curriculum, test cases and grading logic live in [game.html](game.html). The [Python runner](runner.py) listens on 127.0.0.1 port 49371. To run a checkout, copy the entire tools folder from the extracted release alongside Play.cmd. Runtime binaries stay out of the Git history.

See [Readme.txt](Readme.txt) for the input format, runtime limits, save migration and third-party dependencies.

## Windows package integrity

SHA-256 for OrbitStudio.zip v1.0.0
    ac4e217d4c8fa741748f36e47d98aec3f1a26d68648896b565ef0cd40e32d736
