#include <hffix.hpp>

hffix::message_reader readFix(const char *begin, const char *end) {
    return hffix::message_reader(begin, end);
}

unsigned char checksumFix(hffix::message_reader &message) {
    return message.calculate_check_sum();
}

void advanceFix(hffix::message_reader::const_iterator &it) {
    ++it;
}
