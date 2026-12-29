# Papilio Dev Tools

Development infrastructure, testing frameworks, simulation skills, and debugging tools for Papilio library development.

## Purpose

This library provides:
- **AI Skills**: Development knowledge for AI coding assistants in `AI_SKILL.md`
- **Testing Framework**: Templates and patterns for simulation and hardware tests
- **Reusable Scripts**: Tools for VCD analysis, simulation, and test automation
- **Documentation**: Comprehensive guides for FPGA simulation, testing, and debugging

## For AI Assistants

**Start here:** Read [`AI_SKILL.md`](AI_SKILL.md) for:
- FPGA simulation workflows
- VCD analysis techniques
- Hardware debugging strategies
- Test integration patterns

## For Developers

### Install

The scripts need Python 3.8 or newer and Icarus Verilog (`iverilog` and `vvp`). Hardware tests also need
PlatformIO. GTKWave is optional, for looking at waveforms.

**Windows**
1. Install Python from python.org (tick "Add python.exe to PATH").
2. Download the OSS CAD Suite from <https://github.com/YosysHQ/oss-cad-suite-build/releases> (the Windows x64 `.exe`
   self-extracting archive) and extract it to `C:\oss-cad-suite`. `run_sim.py` finds that folder by itself; in your
   own shell, run `C:\oss-cad-suite\environment.bat` first (or add its `bin` and `lib` folders to `PATH`).
3. For hardware tests, in a virtual environment: `py -m venv .venv`, `.venv\Scripts\activate`, `pip install platformio`.

**macOS**
```bash
brew install python icarus-verilog gtkwave      # gtkwave is optional
# Only for hardware tests. Use a virtual environment: Homebrew Python refuses global pip installs.
python3 -m venv .venv && source .venv/bin/activate
pip install platformio
```

**Linux (Debian/Ubuntu)**
```bash
sudo apt install python3 python3-venv iverilog gtkwave   # gtkwave is optional
# Only for hardware tests. Use a virtual environment: Debian 12+ and Ubuntu 24.04+ refuse global pip installs.
python3 -m venv .venv && source .venv/bin/activate
pip install platformio
```

Check it works: `iverilog -V` and `python tests/sim/run_all_sims.py`.

### Quick Start

1. **Simulation Testing**
   ```bash
   # Run this library's own simulations (automatically handles environment setup)
   python tests/sim/run_all_sims.py

   # Run the testbenches of the five Phase 1 libraries cloned next to this one
   # (or pass library names and --root; sources are found automatically)
   python tests/sim/run_all_sims.py --libraries
   
   # Analyze VCD output
   python scripts/parse_vcd.py output.vcd
   
   # Create filtered VCD for GTKWave
   python scripts/parse_vcd.py output.vcd --signals clk,state,data --output filtered.vcd
   ```

2. **Hardware Testing**
   ```bash
   # Run hardware tests
   python tests/hw/run_hw_tests.py
   ```

3. **Full Regression**
   ```bash
   # Run all tests (sim + hardware)
   python run_all_tests.py
   ```

### Documentation

- [`docs/SIMULATION_GUIDE.md`](docs/SIMULATION_GUIDE.md) - Comprehensive simulation guide
- [`docs/VCD_ANALYSIS_GUIDE.md`](docs/VCD_ANALYSIS_GUIDE.md) - VCD file analysis guide
- [`docs/TESTING_GUIDE.md`](docs/TESTING_GUIDE.md) - Testing best practices
- [`docs/INTEGRATION_PATTERNS.md`](docs/INTEGRATION_PATTERNS.md) - Test integration patterns

### Tools

- **parse_vcd.py** - VCD file parser and analyzer
  - Text/JSON output for AI agent analysis
  - Filtered VCD generation for clean GTKWave viewing
  - Signal extraction and timing analysis
  
- **run_sim.py** - Cross-platform simulation runner
  - Automatic environment setup (OSS CAD Suite)
  - Handles iverilog paths and configuration
  - A run fails when the testbench prints ERROR, FAIL, FAILED, TIMEOUT or MISMATCH (vvp itself always exits 0), and with `--require-pass` also when it prints no PASS line

- **run_regression_tests.py** - Test automation template
  - Run simulation and hardware tests
  - Test result aggregation
  - Report generation

- **generate_test_report.py** - Test report generator
  - Markdown and JSON output
  - Pass/fail summaries
  - Timing statistics

## Directory Structure

```
papilio_dev_tools/
├── library.json                    # PlatformIO library metadata
├── README.md                       # This file
├── AI_SKILL.md                     # AI assistant skills and workflows
├── docs/                           # Detailed guides
│   ├── SIMULATION_GUIDE.md
│   ├── VCD_ANALYSIS_GUIDE.md
│   ├── TESTING_GUIDE.md
│   └── INTEGRATION_PATTERNS.md
├── scripts/                        # Reusable tools
│   ├── parse_vcd.py
│   ├── run_sim.py
│   ├── run_regression_tests.py
│   └── generate_test_report.py
├── run_all_tests.py                # Top-level test runner
└── tests/                          # Test templates
    ├── sim/                        # Simulation test examples
    └── hw/                         # Hardware test examples
```

## Using in Your Library

### Option A: Reference the Skills

Add to your library's AI_SKILL.md:
```markdown
## Development Skills
See [papilio_dev_tools/AI_SKILL.md](../papilio_dev_tools/AI_SKILL.md) for:
- FPGA simulation workflows
- VCD analysis techniques
- Hardware debugging strategies
```

### Option B: Integrate Test Structure

1. Copy `tests/` structure to your library
2. Adapt testbenches and hardware tests
3. Use `scripts/parse_vcd.py` for VCD analysis
4. Reference integration patterns in docs

## Requirements

- **Python 3.7+** for scripts
- **Icarus Verilog** for simulation (via OSS CAD Suite)
- **GTKWave** (optional) for waveform viewing
- **PlatformIO** for hardware tests

## License

MIT License - See project root for details
