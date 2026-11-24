# SPDX-License-Identifier: 0BSD (see LICENSE-CODE)

## Build the specification PDF.  Needs TeX Live and the public
## texmf-packaging tree (https://github.com/Xerdi/texmf-packaging).
PACKAGING ?= $(HOME)/src/xerdi/texmf.d/packaging

## The footer names the commit (gitinfo-lua), which runs git.  A stock TeX
## Live does not allow that under restricted shell escape; this adds git, and
## nothing else, to the commands it allows.
export shell_escape_commands := $(shell kpsewhich -var-value=shell_escape_commands),git

document-provenance-spec.pdf: document-provenance-spec.tex body.tex
	TEXMFHOME=$(PACKAGING) latexmk -lualatex -interaction=nonstopmode $<

## Validate the example against the RELAX NG schema, and check that the
## schema rejects a broken copy for every rule it claims to check.
check:
	python3 schema/test-schema.py

clean:
	latexmk -C
.PHONY: check clean
