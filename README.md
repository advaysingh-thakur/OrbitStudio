# Orbit Studio

Orbit Arcade is a Windows learning game for Python, Java and Verilog HDL. Explore 102 missions, drive a rover, predict digital waveforms and solve 18 graded programming challenges.

## Play on Windows x64

1. Choose **Code → Download ZIP** on the [main branch](https://github.com/advaysingh-thakur/OrbitStudio/tree/main) or download the [complete Windows package](https://github.com/advaysingh-thakur/OrbitStudio/releases/download/v1.0.0/OrbitStudio.zip) for an offline first launch.
2. Right-click the ZIP, choose **Extract All** and use a short, writable folder path.
3. Double-click **Play.cmd** in the extracted folder and keep its console open. The game launches in your browser.
4. Open **Programs** to run code or **Missions** to start the lessons.

On a fresh main-branch checkout, the first launch downloads the 248 MB v1.0.0 Windows package from GitHub, verifies its SHA-256 and extracts only the tools. Setup needs Windows PowerShell and Windows tar.exe. Later launches use the local tools. If a required tool is missing, setup keeps the previous folder as `tools.backup-...`.

If automatic download fails, put the original **OrbitStudio.zip** beside **Play.cmd** and run it again. Alternatively, extract the full Windows package separately. Older source archives, including the v1.0.0 tag, use the original launcher.

The package includes CPython 3.12 with NumPy and Pandas, OpenJDK 21 and Icarus Verilog 13. After extraction the game runs offline.

**Run only code you trust.** Programs run with your Windows permissions. The runner limits time, memory and output but does not isolate your files or network. Keep the server on localhost.

## Source and development

The interface, curriculum, test cases and grading logic live in [game.html](game.html). The [Python runner](runner.py) listens on 127.0.0.1 port 49371. Runtime binaries stay out of the Git history.

See [Readme.txt](Readme.txt) for the input format, runtime limits, save migration and third-party dependencies.

## Windows package integrity

SHA-256 for OrbitStudio.zip v1.0.0

    ac4e217d4c8fa741748f36e47d98aec3f1a26d68648896b565ef0cd40e32d736
