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
