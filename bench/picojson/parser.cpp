#include <picojson.h>

const char *parseJson(picojson::value &doc, const char *begin, const char *end, std::string *error) {
    return picojson::parse(doc, begin, end, error);
}
