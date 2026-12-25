PY = uv run -q --with numpy python

all: test
build/replay: tools/replay.cpp src/hammerfall.h
	mkdir -p build && $(CXX) -std=c++17 -O2 -Wall -Wextra -o $@ $<
test: build/replay
	$(CXX) -std=c++17 -O2 -Wall -Wextra -o build/settings tests/settings.cpp && build/settings
	$(PY) tests/test_detector.py
experiments: build/replay
	$(PY) analysis/experiments.py
	$(PY) analysis/learn_axis.py
	$(PY) analysis/variations.py
	$(PY) analysis/waveforms.py
clean:
	rm -rf build
.PHONY: all test experiments clean
