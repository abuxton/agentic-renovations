# Build and install `reno` as one stand-alone executable, so you can run `reno` instead of `uv run reno`.
# The binary bundles Python, the dependencies, schemas/, templates/project/ and data/.
# Rebuild after changing any of them. Run `make help` for the targets.

PREFIX ?= $(HOME)/.local
BINDIR ?= $(PREFIX)/bin
PYINSTALLER ?= pyinstaller>=6.10

BIN     := dist/reno
SOURCES := $(wildcard src/reno/*.py) $(shell find schemas templates/project data -type f) pyproject.toml uv.lock

.DEFAULT_GOAL := help
.PHONY: help sync test build install uninstall clean

help: ## list the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'
	@echo "  install goes to BINDIR=$(BINDIR); override with: make install BINDIR=/usr/local/bin"

sync: ## install the development environment
	uv sync

test: ## run the test suite
	uv run python -m pytest -q

build: $(BIN) ## compile dist/reno for this machine

$(BIN): $(SOURCES)
	uv run --with '$(PYINSTALLER)' pyinstaller --onefile --name reno --noconfirm --clean --log-level WARN \
		--distpath dist --workpath build --specpath build --paths "$(CURDIR)/src" \
		--add-data "$(CURDIR)/schemas:schemas" \
		--add-data "$(CURDIR)/templates/project:templates/project" \
		--add-data "$(CURDIR)/data:data" \
		"$(CURDIR)/src/reno/__main__.py"
	@./$(BIN) --help >/dev/null && echo "✓ built $(BIN)"

install: $(BIN) ## copy reno to BINDIR (default ~/.local/bin)
	install -d "$(BINDIR)"
	install -m 0755 $(BIN) "$(BINDIR)/reno"
	@echo "✓ installed $(BINDIR)/reno"
	@case ":$$PATH:" in *":$(BINDIR):"*) ;; *) echo "⚠ $(BINDIR) is not on your PATH" >&2 ;; esac

uninstall: ## remove reno from BINDIR
	rm -f "$(BINDIR)/reno"
	@echo "✓ removed $(BINDIR)/reno (if it was there)"

clean: ## remove build output
	rm -rf build dist
