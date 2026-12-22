#include <picohttpparser.h>
#include <array>
#include <cstdint>
#include <optional>
#include <string_view>

std::optional<std::uint64_t> parse(std::string_view input) {
    std::uint64_t result = 0;
    std::array<phr_header, 128> headers;
    while (!input.empty()) {
        const char *method, *path;
        std::size_t method_size, path_size, count = headers.size();
        int minor;
        int consumed = phr_parse_request(input.data(), input.size(), &method, &method_size,
                                         &path, &path_size, &minor, headers.data(), &count, 0);
        if (consumed <= 0)
            return std::nullopt;
        // Match the Boost.Beast consumer on the same header-only requests.
        result += path_size + 10 + minor;
        for (std::size_t i = 0; i < count; ++i)
            result += headers[i].name_len + headers[i].value_len;
        input.remove_prefix(consumed);
    }
    return result;
}
