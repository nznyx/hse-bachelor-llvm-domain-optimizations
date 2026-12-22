.PHONY: pdf pages

pdf:
	latexmk -pdf -Werror -halt-on-error -interaction=nonstopmode -file-line-error \
		-outdir=build -jobname=thesis main.tex

pages: pdf
	mkdir -p build/site
	cp index.html build/thesis.pdf build/site/
