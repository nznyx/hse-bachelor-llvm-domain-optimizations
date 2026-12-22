#include <hffix.hpp>
#include <algorithm>
#include <cstdint>
#include <optional>
#include <string_view>

hffix::message_reader readFix(const char *, const char *);
unsigned char checksumFix(hffix::message_reader &);
void advanceFix(hffix::message_reader::const_iterator &);

std::optional<std::uint64_t> parse(std::string_view input) {
    // The FIX 4.1 text fixture has a trailing newline after its last SOH.
    if (input.ends_with('\n')) input.remove_suffix(1);
    std::uint64_t result = 0;
    do {
        if (input.size() < 16 || !input.starts_with("8=FIX"))
            return std::nullopt;
        auto message = readFix(input.data(), input.data() + input.size());
        if (!message.is_complete() || !message.is_valid())
            return std::nullopt;
        const auto trailer = message.check_sum()->value();
        if (trailer.size() != 3 || std::string_view(trailer.begin() - 3, 3) != "10=" ||
            !std::all_of(trailer.begin(), trailer.end(), [](char c) { return c >= '0' && c <= '9'; }) ||
            trailer.as_int<unsigned>() != checksumFix(message))
            return std::nullopt;
        for (auto it = message.begin(), end = message.end(); it != end; advanceFix(it)) {
            const auto &field = *it;
            result += field.tag() + field.value().size();
        }
        input.remove_prefix(message.message_end() - input.data());
    } while (!input.empty());
    return result;
}
