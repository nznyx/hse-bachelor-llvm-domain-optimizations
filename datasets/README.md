# Входные данные

[English](README.en.md) · [К работе](../README.md) · [Бенчмарки](../bench/README.md) · [Методика измерений](../results/method.md)

Входные данные лежат в `datasets/inputs/<набор>/`. На файле `train` я собираю профиль для PGO, а на `a` и `b` измеряю время разбора. Парсеры JSON используют общий каталог `datasets/inputs/json/`. Например, при выборе входа `a` и cJSON, и Jansson читают один и тот же документ `canada.json`.

Boost.Beast и picohttpparser читают одни и те же HTTP-запросы из `datasets/inputs/beast/`. Команда `python3 datasets/prepare.py picohttpparser` проверяет этот общий набор.

Скрипт подготовки создаёт `inputs/` локально. Этот каталог указан в [`.gitignore`](../.gitignore). [Файлы OurAirports](ourairports/) уже есть в проекте, остальные данные скрипт скачивает при первом запуске.

Команды выполняются из корня проекта. Для подготовки данных достаточно Python 3.10+ и GNU gzip. LLVM для этого не нужен.

```sh
python3 datasets/prepare.py cjson
python3 datasets/prepare.py
python3 datasets/prepare.py --check
```

Первая команда готовит `datasets/inputs/json/{train,a,b}`, вторая готовит все наборы. Для проверки одного набора укажите его имя, например `python3 datasets/prepare.py cjson --check`. Флаг `--check` сверяет готовые файлы с [SHA-256 из журнала эксперимента](SHA256SUMS) без обращения к сети. Если файл изменился, скрипт сообщит об этом и сохранит вашу версию. Чтобы получить исходный файл заново, перенесите изменённый файл в другое место и повторите подготовку набора.

Команда `./run bench` сама готовит выбранный набор. Можно передать свой файл, например `./run bench cjson ./example.json O3 inline-v2`. В этом случае PGO по-прежнему обучается на штатном `train`, если выбрать режим `PGO`.

## Что лежит в каждом файле

Имена в первом столбце совпадают с каталогами в `datasets/inputs/`. Ссылки ведут к источникам. Точные версии и правила преобразования записаны в [prepare.py](prepare.py).

| Набор | train | a | b |
|---|---|---|---|
| [beast](https://github.com/qpackers/qifs/tree/da52cd936b3e34dac7ac12aa8066fc57676af106/qifs) | Первая пятая запросов Facebook | Остальные запросы Facebook | Запросы NetBSD |
| [fix](https://github.com/jamesdbrock/hffix/tree/797ce7db0bd1c240acee88fad297b69bec428778/test/data) | `fix.5.0.set.2` | `fix.5.0.set.1` | `fix.4.1.set.1` |
| [itch](https://emi.nasdaq.com/ITCH/Nasdaq%20ITCH/) | Сообщения 1–119 934 | 119 935–239 868 | 239 869–359 802 |
| [hpack](https://github.com/http2jp/hpack-test-case/tree/8a1406e7d14bfcb6c046021f13cc15cfb162726d/nghttp2) | История 21 | История 20 | История 30 |
| [qpack](https://github.com/qpackers/qifs/tree/da52cd936b3e34dac7ac12aa8066fc57676af106/encoded/qpack-05/nghttp3) | Ответы Facebook | Запросы Facebook | Запросы NetBSD |
| [gzip](ourairports/) | `navaids.csv` в gzip | `airports.csv` в gzip | `runways.csv` в gzip |
| [libcsv](ourairports/) | `navaids.csv` | `airports.csv` | `runways.csv` |
| [libyaml](https://github.com/kubernetes-sigs/gateway-api/tree/v1.2.0/config/crd/standard) | [Конфигурация Travis CI из libyaml](https://github.com/yaml/libyaml/blob/2c891fc7a770e8ba2fec34fc6b545c672beb37e6/.travis.yml) | Kubernetes Gateway | Kubernetes HTTPRoute |
| [pugixml](https://github.com/zeux/pugixml/tree/db78afc2b7d8f043b4bc6b185635d949ea2ed2a8) | `tree.xml` | `large.xml` | `weekly-utf-16.xml` |
| [json](https://github.com/miloyip/nativejson-benchmark/tree/478d5727c2a4048e835a29c65adecc7d795360d5/data) | `citm_catalog.json` | `canada.json` | `twitter.json` |
| [cmake](https://github.com/Kitware/CMake/tree/v3.31.6) | `CMakeLists.txt` | `Tests/CMakeLists.txt` | `Modules/FindBoost.cmake` |
| [graphviz](https://gitlab.com/graphviz/graphviz/-/tree/12.2.1/graphs) | `jsort.gv` | `awilliams.gv` | `ngk10_4.gv` |
| [jq](https://github.com/jqlang/jq/tree/jq-1.8.1) | `tests/modules/c/c.jq` | `src/builtin.jq` | `tests/utf8-truncate.jq` |
| [libconfig](https://github.com/hyperrealm/libconfig/tree/v1.8.3) | `nesting.cfg` | `example.cfg` | `test.cfg` |

## Как подготовлены потоки

- **HTTP.** Из QIF я восстановил строку запроса HTTP/1.1 и заголовки. Если в записи нет `Host`, его значение берётся из `:authority`. Тела сообщений в этих данных нет.
- **ITCH.** Скрипт запрашивает первые 4 МиБ сжатой записи Nasdaq за 30 января 2019 года. Внутри потока перед каждым сообщением стоит двухбайтовая длина. Границы трёх частей проходят между сообщениями. Сервер должен поддерживать HTTP Range.
- **HPACK.** Внутри истории порядок блоков важен для динамической таблицы. Перед каждым блоком из поля `wire` скрипт записывает его длину в четырёх байтах, старший байт первым.
- **QPACK.** Это готовые записи nghttp3 с суффиксом `.out.4096.100.1`. Каждая начинается с восьмибайтового идентификатора потока и четырёхбайтовой длины. В исходном архиве `qpack-06` ссылается на `qpack-05`.
- **CSV и gzip.** В [ourairports/](ourairports/) лежат выборки из [OurAirports](https://ourairports.com/data/) по 512 записей. OurAirports передал эти данные в общественное достояние. Для zlib я сжал те же файлы командой `gzip -n -6 -c`. GNU gzip и системный gzip на macOS могут дать разные байты.
