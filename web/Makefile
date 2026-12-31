# Webversion des Toleranzintervall-Rechners. Aufruf in web/ oder mit "make -C web <ziel>"
PYTHON ?= python3

.PHONY: hilfe web zeigen test zip
hilfe:
	@echo "make web      baut nach web/dist/"
	@echo "make zeigen   baut und zeigt die Seite unter http://localhost:8765"
	@echo "make test     alle Tests in der Python-Umgebung des Browsers (braucht Node)"
	@echo "make zip      baut web/tiauto-web-<Version>.zip zum Hochladen"

web:
	$(PYTHON) build.py
zeigen:
	$(PYTHON) build.py --serve
test:
	$(PYTHON) build.py --test
zip:
	$(PYTHON) build.py --zip
