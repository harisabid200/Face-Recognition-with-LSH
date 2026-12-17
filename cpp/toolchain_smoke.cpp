#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <limits>
#include <new>
#include <sstream>
#include <string>
#include <utility>

int main() {
    static_assert(__cplusplus == 201402L, "The project smoke test requires C++14");

    const std::uint32_t dimension = 128;
    std::stringstream stream;
    stream << "C++14 " << dimension;
    std::string message = std::move(stream.str());
    std::uint32_t* value = new std::uint32_t(dimension);
    const bool valid = message == "C++14 128" && *value == dimension &&
                       std::isfinite(1.0) &&
                       std::numeric_limits<double>::max() > 1.0 &&
                       sizeof(std::size_t) >= sizeof(std::uint32_t);
    delete value;

    if (!valid) {
        std::cerr << "C++14 toolchain smoke failed\n";
        return 1;
    }
    std::cout << "C++14 toolchain smoke passed\n";
    return 0;
}
