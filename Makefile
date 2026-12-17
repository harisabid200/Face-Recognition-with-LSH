CXX := g++
CXXFLAGS := -std=c++14 -Wall -Wextra -pedantic
SMOKE_EXE := toolchain_smoke.exe

.PHONY: smoke
smoke: $(SMOKE_EXE)
	.\$(SMOKE_EXE)

$(SMOKE_EXE): cpp/toolchain_smoke.cpp
	$(CXX) $(CXXFLAGS) $< -o $@
