.PHONY: build test run
build:
	docker build -t assay-transferability-lab:validated .
test: build
	docker run --rm --network none assay-transferability-lab:validated python -m pytest -q
run: build
	docker compose run --rm lab
