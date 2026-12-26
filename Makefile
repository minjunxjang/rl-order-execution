CC ?= gcc
FAST = -O3 -march=native -ffast-math -fno-finite-math-only -shared -fPIC

all: src/simulator.so src/simulator_level2.so src/rebuild.so

src/simulator.so: src/simulator.c
	$(CC) $(FAST) -o $@ $< -lm

src/simulator_level2.so: src/simulator_level2.c
	$(CC) $(FAST) -o $@ $< -lm

src/rebuild.so: src/rebuild.c
	$(CC) -O3 -march=native -shared -fPIC -o $@ $< -lm

check:
	python3 check_results.py

.PHONY: all check
