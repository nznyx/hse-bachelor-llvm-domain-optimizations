# Thesis manuscript

[Русский](README.md) · [Project](../README.en.md) · [Measurements](../results/README.en.md)

I’m writing my bachelor's thesis, *Domain-Specific Compiler Optimizations*, for the Applied Mathematics and Computer Science programme at HSE University in St Petersburg. I plan to defend it in 2027. I describe the patterns my LLVM passes look for in parser code and how I test whether they speed up message parsing.

[Draft PDF](https://nznyx.github.io/hse-bachelor-llvm-domain-optimizations/thesis.pdf) · [Results](parts/experiment.tex) · [Planned experiments](parts/conclusion.tex)

[Run the pass examples](../passes/README.en.md#llvm-ir-and-machine-code-examples) to inspect LLVM IR and x86-64 assembly. The [experiment](parts/experiment.tex) starts with [parameter selection](parts/trials.tex). I reuse the selected settings for combinations and report [confidence intervals](../results/uncertainty.py) for each run.

## Building the PDF

With TeX Live, `latexmk` and Biber installed, run `make -C thesis` from the project root. The output is `thesis/build/thesis.pdf`. Building the manuscript does not require LLVM.

On Ubuntu 24.04 you can install the same packages as the CI runner.

```sh
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
  make latexmk biber texlive-latex-extra texlive-lang-cyrillic \
  texlive-bibtex-extra texlive-fonts-recommended cm-super texlive-plain-generic
make -C thesis
```

## Editing the manuscript

- [main.tex](main.tex) sets the chapter order and supplies the title page fields. The template uses its project format for this applied project.
- The [introduction](parts/intro.tex), [LLVM IR walkthrough](parts/background.tex) and [related work](parts/related.tex) lead into the [passes](parts/passes.tex), [method](parts/method.tex), [results](parts/experiment.tex), [parameter trials](parts/trials.tex) and [conclusion](parts/conclusion.tex).
- The appendices contain [reproduction commands](parts/reproduction.tex), [per-program results](parts/per-parser.tex), [per-input plots](parts/inputs.tex) and [assembly examples](parts/assembly.tex). The [generative model disclosure](parts/model-use.tex) is reserved for the author.
- The [figures](figures) are ready to use. After updating the measurements, run `python3 thesis/figures.py` from the project root (requires Matplotlib 3.6 or later), then rebuild the PDF. The script uses the [shared theme](../results/theme.py).
- Add references to [refs.bib](parts/refs.bib) and cite them with `\cite{key}`. The build updates the table of contents and bibliography.

I used [Vitaly Afanasyev's template](https://github.com/viafanasyev/bachelor-thesis-template/tree/539c9ed271c2172b6d5fdc55b8e45bf1e829b076) and kept the [Thesis class](includes/Thesis.cls) and its [MIT license](includes/LICENSE) unchanged. The class opens and closes the document itself. Calling `\thesis` and `\endthesis` directly in `main.tex` lets it build with the version of pdfLaTeX in Ubuntu 24.04. The page count in the abstracts excludes appendices.

## Publishing on GitHub Pages

In the repository's **Settings / Pages**, [choose GitHub Actions](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) as the **Source**. You can also restrict the `github-pages` environment to the default branch.

[GitHub Actions](../.github/workflows/thesis.yml) builds changes under `thesis/**`. On pull requests and pushes to other branches, the output is available as a workflow artifact. A successful build on the default branch publishes the PDF to GitHub Pages without committing it to the repository.

Run `make -C thesis pages` to check the site locally. The output in `thesis/build/site/` consists of `thesis.pdf` and [index.html](index.html). The site root opens the PDF. The direct link ends in `/thesis.pdf`.
