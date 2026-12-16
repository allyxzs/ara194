.PHONY: test demo grafico serve assets check clean

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara194 demo

grafico:
	./bin/ara194 grafico assets/grafico.svg

serve:
	./bin/ara194 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara194 grafico /tmp/ara194-grafico-check.svg
	diff assets/grafico.svg /tmp/ara194-grafico-check.svg
	./bin/ara194 demo > /dev/null
	./bin/ara194 simular exemplo/robo.json > /dev/null

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
