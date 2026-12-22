# Текст ВКР

[English](README.en.md) · [К работе](../README.md) · [Замеры](../results/README.md)

Я пишу ВКР «Доменно-специфичные оптимизации компилятора» на программе «Прикладная математика и информатика» в НИУ ВШЭ в Санкт-Петербурге. Защита в 2027 году. На примере парсеров я показываю, какие свойства кода использую в проходах LLVM и как проверяю, ускорился ли разбор сообщений.

[Черновик ВКР в PDF](https://nznyx.github.io/hse-bachelor-llvm-domain-optimizations/thesis.pdf) · [Результаты](parts/experiment.tex) · [Планы](parts/conclusion.tex)
В [примерах проходов](../passes/README.md#примеры-llvm-ir-и-машинного-кода) можно получить LLVM IR и ассемблер x86-64. [Эксперимент](parts/experiment.tex) начинается с [подбора параметров](parts/trials.tex). В сочетаниях я сохраняю выбранные настройки и показываю [доверительные интервалы](../results/uncertainty.py) для каждой серии.

## Сборка PDF

Если уже установлены TeX Live, `latexmk` и Biber, выполните `make -C thesis` из корня проекта. Готовый файл появится в `thesis/build/thesis.pdf`. Для сборки текста LLVM не нужен.

На Ubuntu 24.04 можно установить тот же набор пакетов, что и в CI.

```sh
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
  make latexmk biber texlive-latex-extra texlive-lang-cyrillic \
  texlive-bibtex-extra texlive-fonts-recommended cm-super texlive-plain-generic
make -C thesis
```

## Где что менять

- В [main.tex](main.tex) задаются порядок глав и данные для титульного листа. В заявке указан тип «Прикладной/Проектный». На титульном листе шаблон выводит «проектная».
- Начать чтение можно с [введения](parts/intro.tex), [разбора примера на LLVM IR](parts/background.tex) и [обзора методов](parts/related.tex). Далее идут [проходы](parts/passes.tex), [методика](parts/method.tex), [результаты](parts/experiment.tex), [подбор параметров](parts/trials.tex) и [заключение](parts/conclusion.tex).
- В приложениях есть [команды для запуска](parts/reproduction.tex), [результаты по программам](parts/per-parser.tex), [графики по каждому входу](parts/inputs.tex) и [примеры машинного кода](parts/assembly.tex). [Описание применения модели](parts/model-use.tex) оставлено для заполнения автором.
- Графики уже лежат в [figures](figures). После обновления замеров выполните из корня проекта `python3 thesis/figures.py` (нужен Matplotlib 3.6 или новее), затем пересоберите PDF. Скрипт использует [общую тему](../results/theme.py).
- Источники добавляются в [refs.bib](parts/refs.bib). Для ссылки в тексте используйте `\cite{ключ}`. Оглавление и список литературы обновятся при сборке.

Я взял [шаблон Виталия Афанасьева](https://github.com/viafanasyev/bachelor-thesis-template/tree/539c9ed271c2172b6d5fdc55b8e45bf1e829b076) и сохранил [класс Thesis](includes/Thesis.cls) и его [лицензию MIT](includes/LICENSE) без изменений. Класс сам открывает и закрывает документ, поэтому в `main.tex` я вызываю `\thesis` и `\endthesis` напрямую. Так шаблон собирается с pdfLaTeX из Ubuntu 24.04. При подсчёте страниц в аннотациях класс исключает приложения.

## Публикация на GitHub Pages

В настройках репозитория откройте **Settings / Pages** и [выберите GitHub Actions](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) в поле **Source**. Для окружения `github-pages` можно дополнительно ограничить публикацию основной веткой.

[GitHub Actions](../.github/workflows/thesis.yml) запускает сборку при изменениях в `thesis/**`. В pull request и при отправке изменений в другие ветки можно скачать результат из артефактов сборки. После успешной сборки в основной ветке GitHub Pages публикует PDF. Отдельный коммит с ним не создаётся.

Чтобы локально проверить состав сайта, выполните `make -C thesis pages`. В `thesis/build/site/` попадут `thesis.pdf` и [index.html](index.html). Корневой адрес сайта открывает PDF, прямая ссылка на файл заканчивается на `/thesis.pdf`.
