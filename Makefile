CXXFLAGS = -O3 -std=c++17 -Wall -Wextra -pedantic -Isrc
.PHONY: test
test: build/test
	./build/test
build/test: tests/test.cpp src/rewrite.hpp src/search.hpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@
