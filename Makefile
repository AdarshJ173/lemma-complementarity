CXXFLAGS = -O3 -std=c++17 -Wall -Wextra -pedantic -Isrc
.PHONY: test
test: build/test
	./build/test
build/test: tests/test.cpp src/rewrite.hpp src/search.hpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@

IDS = 0038 1461 0218 0600 1109 1146 0584
build/%: src/%.cpp src/search.hpp src/rewrite.hpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@
.PHONY: census
census: $(IDS:%=results/%/census.csv)
results/%/census.csv: build/census theories.txt
	./build/census $*
.SECONDARY:

build/prepare: src/instances.hpp
build/instances-test: tests/instances.cpp src/instances.hpp src/search.hpp src/rewrite.hpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@
.PHONY: test-instances
test-instances: build/instances-test
	./build/instances-test
test: test-instances

.PHONY: manifests
manifests: build/prepare
	python3 src/manifests.py

.PHONY: preflight
preflight: test
	python3 src/preflight.py

build/measure: src/measure.hpp src/instances.hpp
build/measure-test: tests/measure.cpp src/measure.hpp src/instances.hpp src/search.hpp src/rewrite.hpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@
.PHONY: test-measure
test-measure: build/measure-test
	./build/measure-test
test: test-measure

.PHONY: test-protocol
test-protocol:
	PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_*.py'
test: test-protocol
